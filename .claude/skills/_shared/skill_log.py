"""Record one workspace skill run without redirecting the producer's output."""

import argparse
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[3]
RUNS = ROOT / ".claude" / "runs"
KST = ZoneInfo("Asia/Seoul")
# These skills own work that outlives one command. `logs/events.jsonl` records their state.
WORKFLOWS = ("analyze-cycle", "build-review", "review2code")
STANDALONE = ("run-experiment", "setup", "reset")
WAITING = ("awaiting_user", "blocked", "paused")
TERMINAL = {"completed": 0, "failed": 1}
STATES = ("running", *WAITING, *TERMINAL)


def now():
    return datetime.now(KST)


def qualifier(value):
    slug = re.sub(r"[\W_]+", "-", value.lower()).strip("-")
    if not slug:
        raise ValueError(f"invalid run qualifier: {value!r}")
    return slug


def timestamp(value):
    return value.isoformat(timespec="seconds")


def _reject_symlinks(path):
    """Reject aliases and lexical traversal, including in parent components."""
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError(f"expected an absolute path without traversal: {path}")
    cursor = Path(path.anchor)
    for part in path.parts[1:]:
        cursor /= part
        if cursor.is_symlink():
            raise ValueError(f"symlink is not allowed in skill run path: {cursor}")


def _folder(folder):
    folder = Path(folder)
    _reject_symlinks(folder)
    _reject_symlinks(RUNS)
    if folder.parent != RUNS or not folder.is_dir():
        raise ValueError(f"expected a direct skill run folder under {RUNS}")
    return folder


def _read_json(path):
    _reject_symlinks(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"invalid skill run manifest: {path}")
    return value


def read_summary(folder):
    """Read one direct skill run; its manifest, not its folder name, states the skill."""
    folder = _folder(folder)
    summary = _read_json(folder / "run.json")
    if (not isinstance(summary.get("skill"), str)
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", summary["skill"])
            or not isinstance(summary.get("started_at"), str)
            or "finished_at" not in summary or "exit_code" not in summary):
        raise ValueError(f"invalid skill run manifest: {folder}")
    if summary.get("run_name") != folder.name:
        raise ValueError(f"skill run identity does not match its folder: {folder}")
    return summary


def write_json(path, value):
    _reject_symlinks(path)
    fd, filename = tempfile.mkstemp(dir=path.parent)
    temporary = Path(filename)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_summary(folder, summary):
    write_json(folder / "run.json", summary)


def start(skill, mode=None, *, arm=None, binding=None, revision=None):
    """Allocate one run and open its first attempt if it owns a review workflow."""
    if skill not in (*WORKFLOWS, *STANDALONE):
        raise ValueError(f"invalid skill name: {skill!r}")
    if skill in WORKFLOWS and binding is None:
        raise ValueError(f"{skill} starts from its review; use review_store.py")
    prefix = "-".join([skill, *(qualifier(value) for value in (mode, arm) if value is not None)])
    started = now()
    stamp = started.strftime("%Y-%m-%d_%H-%M-%S")
    _reject_symlinks(RUNS)
    RUNS.mkdir(mode=0o700, parents=True, exist_ok=True)
    _reject_symlinks(RUNS)
    name = f"{stamp}_{prefix}"
    folder = RUNS / name
    repeat = 1
    while True:
        try:
            folder.mkdir(mode=0o700)
            break
        except FileExistsError:
            if folder.is_symlink():
                raise ValueError(f"symlink is not allowed in skill run path: {folder}") from None
            repeat += 1
            folder = RUNS / f"{name}_{repeat}"
    summary = {"run_name": folder.name, "skill": skill,
               "started_at": timestamp(started), "finished_at": None, "exit_code": None,
               **(binding or {})}
    if mode is not None:
        summary["mode"] = mode
    if arm is not None:
        summary["arm"] = arm
    write_summary(folder, summary)
    logs = folder / "logs"
    logs.mkdir(mode=0o700)
    (logs / "console.log").write_text(f"{timestamp(started)} START {skill}\n", encoding="utf-8")
    if skill in WORKFLOWS:
        transition(folder, "running", revision=revision)
    return folder


@contextmanager
def _console(folder):
    path = _folder(folder) / "logs" / "console.log"
    _reject_symlinks(path)
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    with os.fdopen(fd, "r+", encoding="utf-8") as console:
        fcntl.flock(console, fcntl.LOCK_EX)
        yield console


def read_events(folder):
    """Return the ordered state history, dropping a torn last line and refusing any other damage."""
    folder = _folder(folder)
    path = folder / "logs" / "events.jsonl"
    _reject_symlinks(path)
    if not path.exists():
        return []
    events, state = [], None
    for line in path.read_text(encoding="utf-8").split("\n")[:-1]:
        try:
            event = json.loads(line)
            valid = (event["event_id"] == f"{folder.name}#{len(events) + 1}" and event["from"] == state
                     and event["to"] in STATES)
        except (ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            raise ValueError(f"skill run event history is damaged at line {len(events) + 1}: {path}")
        events.append(event)
        state = event["to"]
    return events


def children(folder):
    """Return the direct child owners, found from their own manifests."""
    parent = f".claude/runs/{_folder(folder).name}"
    found = []
    for child in sorted(RUNS.iterdir()):
        if (child / "run.json").is_file() and _read_json(child / "run.json").get("parent_skill_run") == parent:
            found.append(child)
    return found


def child_counts(folder):
    counts = dict.fromkeys(STATES, 0)
    for child in children(folder):
        events = read_events(child)
        counts[events[-1]["to"] if events else "running"] += 1
    return counts


def transition(folder, state, *, actor="main-session", note=None, revision=None, evidence=()):
    """Append one state change. Entering `running` opens the next attempt and leaving it ends that attempt."""
    folder = _folder(folder)
    if state not in STATES:
        raise ValueError(f"unknown workflow state: {state!r}")
    with _console(folder) as console:
        summary = read_summary(folder)
        if summary["skill"] not in WORKFLOWS:
            raise ValueError(f"{summary['skill']} is not a workflow owner")
        events = read_events(folder)
        previous = events[-1] if events else {"to": None, "attempt": 0}
        recorded = timestamp(now())
        # A crash between the last event and the manifest leaves only the manifest to complete.
        replay = previous["to"] == state and state in TERMINAL and summary["finished_at"] is None
        if not replay:
            if previous["to"] in TERMINAL or previous["to"] == state:
                raise ValueError(f"workflow owner is already {previous['to']}: {folder}")
            if state in TERMINAL:
                counts = child_counts(folder)
                if any(counts[name] for name in STATES if name not in TERMINAL):
                    raise ValueError(f"workflow owner still has open children: {folder}")
            event = {"event_id": f"{folder.name}#{len(events) + 1}", "at": recorded, "actor": actor,
                     "from": previous["to"], "to": state,
                     "attempt": previous["attempt"] + (state == "running"),
                     "review_revision": revision, "evidence": list(evidence), "note": note}
            path = folder / "logs" / "events.jsonl"
            with open(os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+b") as stream:
                stream.seek(stream.read().rfind(b"\n") + 1)
                stream.truncate()
                stream.write(json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n")
                stream.flush()
                os.fsync(stream.fileno())
            console.seek(0, os.SEEK_END)
            console.write(f"{recorded} STATE {previous['to']} -> {state}{f': {note}' if note else ''}\n")
        if state in TERMINAL:
            summary.update(finished_at=recorded, exit_code=TERMINAL[state])
            write_summary(folder, summary)


def describe(folder):
    """Return the manifest; a workflow owner adds its state, attempts and child counts."""
    summary = read_summary(folder)
    events = read_events(folder)
    if events:
        summary.update(state=events[-1]["to"], attempts=events[-1]["attempt"], children=child_counts(folder))
    return summary


def record(folder, message, *, exit_code=None):
    folder = _folder(folder)
    with _console(folder) as console:
        summary = read_summary(folder)
        if summary["finished_at"] is not None:
            raise ValueError(f"skill execution already finished: {folder}")
        recorded = timestamp(now())
        if exit_code is not None:
            if summary["skill"] not in STANDALONE:
                raise ValueError("close a review workflow with state, not finish")
            summary.update(finished_at=recorded, exit_code=exit_code)
            write_summary(folder, summary)
        console.seek(0, os.SEEK_END)
        for line in message.splitlines():
            console.write(f"{recorded} {line}\n")


def call(folder, stage, command):
    record(folder, f"CALL {stage}")
    code = 130
    try:
        with subprocess.Popen(command) as child:
            previous_handler = signal.signal(signal.SIGTERM, lambda signum, _: child.send_signal(signum))
            try:
                code = child.wait()
            finally:
                signal.signal(signal.SIGTERM, previous_handler)
    except KeyboardInterrupt:
        pass
    except OSError as error:
        print(error, file=sys.stderr)
        code = 127 if isinstance(error, FileNotFoundError) else 126
    if code < 0:
        code = 128 - code
    record(folder, f"RETURN {stage} exit_code={code}")
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    begin = commands.add_parser("start")
    begin.add_argument("skill", choices=STANDALONE)
    begin.add_argument("--mode")
    begin.add_argument("--arm")
    note = commands.add_parser("note")
    note.add_argument("folder", type=Path)
    note.add_argument("message")
    finish = commands.add_parser("finish")
    finish.add_argument("folder", type=Path)
    finish.add_argument("exit_code", type=int, choices=range(256), metavar="EXIT_CODE")
    state = commands.add_parser("state")
    state.add_argument("folder", type=Path)
    state.add_argument("state", choices=STATES)
    state.add_argument("--note")
    state.add_argument("--actor", default="main-session")
    state.add_argument("--revision", type=int)
    state.add_argument("--evidence", action="append", default=[])
    show = commands.add_parser("show")
    show.add_argument("folder", type=Path)
    invoke = commands.add_parser("call")
    invoke.add_argument("folder", type=Path)
    invoke.add_argument("stage")
    invoke.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    try:
        if args.action == "start":
            print(start(args.skill, args.mode, arm=args.arm))
        elif args.action == "finish":
            record(args.folder, f"FINISH exit_code={args.exit_code}", exit_code=args.exit_code)
        elif args.action == "note":
            record(args.folder, args.message)
        elif args.action == "state":
            transition(args.folder, args.state, actor=args.actor, note=args.note, revision=args.revision,
                       evidence=args.evidence)
        elif args.action == "show":
            print(json.dumps(describe(args.folder), ensure_ascii=False, indent=2))
        else:
            command = args.command
            if command and command[0] == "--":
                command = command[1:]
            if not command:
                parser.error("call requires a command")
            return call(args.folder, args.stage, command)
    except (OSError, ValueError) as error:
        parser.exit(1, f"skill_log: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
