"""Own the local review folders that one analysis, its approval and its implementation share."""

import argparse
import difflib
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4


_spec = importlib.util.spec_from_file_location("review_skill_log", Path(__file__).with_name("skill_log.py"))
logger = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(logger)
REVIEWS = logger.ROOT / ".claude" / "reviews"
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
COMMON = ("README.md", "SCOPE.md", "ANALYSIS.md", "FINDINGS.md", "SOURCES.md", "PROGRESS.md")
APPROVED = ("SCOPE.md", "DESIGN.md", "DECISIONS.md", "SPEC.md", "PLAN.md", "VALIDATION.md")
DOCUMENTS = tuple(dict.fromkeys((*COMMON, *APPROVED)))
PROJECTS = ("iwm", "collector")
CYCLE_OUTCOMES = ("finished", "partial")


def review_path(value):
    """Resolve one direct review folder from its repository-relative or absolute path."""
    path = REVIEWS.parents[1] / value
    logger._reject_symlinks(path)
    if path.parent != REVIEWS or not re.fullmatch(rf"\d{{4}}-\d\d-\d\d_\d\d-\d\d-\d\d_{SLUG}", path.name):
        raise ValueError(f"invalid review path: {path}")
    return path


def reserve(name, *, when=None):
    """Create one new review folder; an existing one is never reused."""
    if not re.fullmatch(SLUG, name):
        raise ValueError(f"review name must be a lowercase ASCII slug: {name!r}")
    logger._reject_symlinks(REVIEWS)
    REVIEWS.mkdir(parents=True, exist_ok=True)
    path = REVIEWS / f"{(when or logger.now()).strftime('%Y-%m-%d_%H-%M-%S')}_{name}"
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError(f"review name collision; reserve again at the actual new time: {path}") from None
    return path


def _reference(path):
    return path.relative_to(REVIEWS.parents[1]).as_posix()


@contextmanager
def _locked(review):
    handle = os.open(review, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def _read_document(path):
    logger._reject_symlinks(path)
    return path.read_bytes()


def approve(review, *, evidence, decisions=()):
    """Pin the approved wording as the next immutable revision."""
    review = review_path(review)
    with _locked(review):
        state = logger._read_json(review / "state.json")
        if state.get("mode") != "solution":
            raise ValueError("only a solution review can be approved")
        if state.get("cycle_id"):
            _cycle_parent(state, _reference(review))
        if not evidence.strip():
            raise ValueError("approval evidence is required")
        documents = {name: _read_document(review / name) for name in (*DOCUMENTS, "report.html")
                     if (review / name).is_file()}
        missing = [name for name in (*DOCUMENTS, "report.html") if not documents.get(name, b"").strip()]
        if missing:
            raise ValueError(f"review documents are missing or empty: {', '.join(missing)}")
        approvals = review / "evidence" / "approvals"
        logger._reject_symlinks(approvals)
        approvals.mkdir(mode=0o700, parents=True, exist_ok=True)
        revision = max((int(path.name[1:]) for path in approvals.glob("R*")), default=0) + 1
        folder = approvals / f"R{revision}"
        folder.mkdir(mode=0o700)
        for name in APPROVED:
            (folder / name).write_bytes(documents[name])
        approval = {"revision": revision, "approved_at": logger.timestamp(logger.now()), "basis": "user",
                    "evidence": evidence, "decisions": list(decisions),
                    "documents": {name: hashlib.sha256(documents[name]).hexdigest() for name in APPROVED}}
        logger.write_json(folder / "approval.json", approval)  # Written last: a revision without it never counts.
        return approval


def verify(review):
    """Compare the review with its latest approval; `changed` holds one diff per reworded document."""
    review = review_path(review)
    folders = [path.parent for path in (review / "evidence" / "approvals").glob("R*/approval.json")]
    if not folders:
        raise ValueError(f"review has no approval: {review}")
    folder = max(folders, key=lambda path: int(path.name[1:]))
    approval = logger._read_json(folder / "approval.json")
    changed = {}
    for name in APPROVED:
        before = _read_document(folder / name)
        if approval["documents"].get(name) != hashlib.sha256(before).hexdigest():
            raise ValueError(f"approved copy was modified: {folder / name}")
        after = _read_document(review / name) if (review / name).is_file() else b""
        if before != after:
            diff = "\n".join(difflib.unified_diff(
                before.decode("utf-8").splitlines(), after.decode("utf-8").splitlines(),
                f"R{approval['revision']}/{name}", name, lineterm=""))
            changed[name] = diff or f"{name}: line endings or final newline changed"
    return {**approval, "changed": changed}


def _cycle_parent(state, reference):
    parent = logger.ROOT / state["skill_run"]
    summary = logger.read_summary(parent)
    if (summary["skill"] != "analyze-cycle" or summary["finished_at"] is not None
            or summary.get("cycle_id") != state["cycle_id"] or summary.get("review_path") != reference):
        raise ValueError("review does not belong to this open analyze-cycle owner")
    if state.get("evidence_status") not in CYCLE_OUTCOMES:
        raise ValueError("record the cycle outcome with close-evidence before continuing")
    return f".claude/runs/{parent.name}"


def attach(skill, review, *, interrupted=False, new=False):
    """Resume the review's one open owner, or start it when none exists."""
    if skill not in ("build-review", "review2code"):
        raise ValueError(f"{skill} does not own a review")
    review = review_path(review)
    reference = _reference(review)
    with _locked(review):
        state = logger._read_json(review / "state.json")
        revision = None
        if skill == "review2code":
            approval = verify(review)
            if approval["changed"]:
                raise ValueError(f"approved documents changed and need approval again: {', '.join(approval['changed'])}")
            revision = approval["revision"]
        owners = {name: [] for name in ("build-review", "review2code")}
        for run in sorted(logger.RUNS.iterdir()) if logger.RUNS.exists() else ():
            if (run / "run.json").is_file():
                summary = logger._read_json(run / "run.json")
                if summary.get("skill") in owners and summary.get("review_path") == reference:
                    owners[summary["skill"]].append((run, summary["finished_at"] is None))
        opened = {name: [run for run, is_open in rows if is_open] for name, rows in owners.items()}
        if len(opened[skill]) > 1:
            raise ValueError(f"several open owners; close all but one: {', '.join(r.name for r in opened[skill])}")
        if opened[skill]:
            run = opened[skill][0]
            if logger.describe(run).get("state") == "running":
                if not interrupted:
                    raise ValueError(f"owner is still running; pass --interrupted only if its session has ended: {run}")
                logger.transition(run, "paused", note="interrupted session")
            logger.transition(run, "running", revision=revision)
            return run
        if owners[skill] and not new:
            raise ValueError(f"owner already finished; pass --new to start another: {owners[skill][-1][0]}")
        if state.get("cycle_id"):
            parent = _cycle_parent(state, reference)
        elif skill == "review2code" and len(opened["build-review"]) == 1:
            parent = f".claude/runs/{opened['build-review'][0].name}"
        else:
            parent = None
        return logger.start(skill, state["mode"] if skill == "build-review" else None, binding={
            "parent_skill_run": parent, "cycle_id": state.get("cycle_id"), "review_path": reference},
            revision=revision)


def create(name, *, mode, commit, project=None):
    """Start a standalone review or reserve one for an analysis cycle."""
    review = reserve(name)
    state = {"mode": mode, "base_head": commit, "cycle_id": None}
    if project is not None:
        cycle_id = str(uuid4())
        run = logger.start("analyze-cycle", project, binding={
            "parent_skill_run": None, "cycle_id": cycle_id, "review_path": _reference(review)})
        state.update(project=project, cycle_id=cycle_id, skill_run=_reference(run), evidence_status="open")
        logger.write_json(review / "state.json", state)
    else:
        logger.write_json(review / "state.json", state)
        run = attach("build-review", review)
    return {"review": str(review), "skill_run": str(run)}


def close_evidence(review, outcome):
    """Record that the cycle owner has stopped collecting evidence."""
    review = review_path(review)
    with _locked(review):
        state = logger._read_json(review / "state.json")
        if not state.get("cycle_id"):
            raise ValueError("expected a cycle review")
        if state["evidence_status"] not in ("open", outcome):
            raise ValueError(f"cycle evidence already closed as {state['evidence_status']}")
        if not _read_document(review / "evidence" / "RUN.md").strip():
            raise ValueError("document the run outcome in evidence/RUN.md")
        state["evidence_status"] = outcome
        _cycle_parent(state, _reference(review))
        logger.write_json(review / "state.json", state)
    return {"review": str(review), "evidence_status": outcome}


def import_review(source, name, *, commit):
    """Copy standard Markdown documents; keep other evidence at its source."""
    source = Path(source).absolute()
    logger._reject_symlinks(source)
    if not source.is_dir() or source == REVIEWS or REVIEWS in source.parents:
        raise ValueError(f"expected a review folder outside {REVIEWS}: {source}")
    files = {name: _read_document(source / name) for name in DOCUMENTS if (source / name).is_file()}
    if not files:
        raise ValueError(f"review source has no standard Markdown documents: {source}")
    review = reserve(name)
    kept = review / "evidence" / "imported-source"
    manifest = []
    for name, content in files.items():
        copy = kept / "original-files" / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(content)
        manifest.append({"path": name, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()})
        shutil.copyfile(copy, review / name)
    logger.write_json(kept / "source-manifest.json", {"source": str(source), "files": manifest})
    logger.write_json(review / "state.json", {"mode": "solution", "base_head": commit, "cycle_id": None})
    return {"review": str(review), "files": len(manifest),
            "missing": [name for name in DOCUMENTS if name not in files]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    begin = commands.add_parser("create", help="start a review or reserve one for an analysis cycle")
    begin.add_argument("--name", required=True)
    begin.add_argument("--mode", choices=("analysis", "solution"), required=True)
    begin.add_argument("--commit", required=True)
    begin.add_argument("--cycle", choices=PROJECTS, metavar="PROJECT")
    close = commands.add_parser("close-evidence", help="record the verified or partial cycle outcome")
    close.add_argument("--outcome", choices=CYCLE_OUTCOMES, required=True)
    bring = commands.add_parser("import", help="copy an outside review folder into this workspace")
    bring.add_argument("--source", required=True)
    bring.add_argument("--name", required=True)
    bring.add_argument("--commit", required=True)
    join = commands.add_parser("attach", help="resume or start the owner of one review")
    join.add_argument("skill", choices=("build-review", "review2code"))
    join.add_argument("--interrupted", action="store_true")
    join.add_argument("--new", action="store_true")
    pin = commands.add_parser("approve", help="pin the approved documents")
    pin.add_argument("--evidence", required=True)
    pin.add_argument("--decision", action="append", default=[])
    check = commands.add_parser("verify", help="compare the documents with their approval")
    for command in (close, join, pin, check):
        command.add_argument("--review", required=True)
    args = parser.parse_args()
    if args.command == "create" and args.cycle and args.mode != "solution":
        parser.error("--cycle requires --mode solution")
    try:
        if args.command == "create":
            result = create(args.name, mode=args.mode, commit=args.commit, project=args.cycle)
        elif args.command == "close-evidence":
            result = close_evidence(args.review, args.outcome)
        elif args.command == "import":
            result = import_review(args.source, args.name, commit=args.commit)
        elif args.command == "attach":
            print(attach(args.skill, args.review, interrupted=args.interrupted, new=args.new))
            return 0
        elif args.command == "approve":
            result = approve(args.review, evidence=args.evidence, decisions=args.decision)
        else:
            result = verify(args.review)
            if result["changed"]:
                print("\n\n".join(result["changed"].values()))
                return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"review_store: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
