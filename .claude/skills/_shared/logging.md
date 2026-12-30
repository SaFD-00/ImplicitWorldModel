# Skill Run

단독 `run-experiment`, `setup`, `reset` 호출은 `start <skill> [--mode MODE] [--arm ARM]`으로 열고, 반환된 절대 경로를 `SKILL_RUN`으로 사용한다. 명령 결과와 단계별 점검을 기록한 뒤 `finish "$SKILL_RUN" "$EXIT_CODE"`로 닫는다. 다른 스킬이 위임한 단계는 부모 Run의 `call`과 `note`에 기록한다.

리뷰 워크플로는 `review_store.py create` 또는 `attach`가 반환한 절대 경로를 사용한다. `.claude/runs/` 아래 Run은 `run.json`에 리뷰와 부모 경로를, `logs/events.jsonl`에 상태 전환과 시도 번호를 기록한다. 다음 세션에서도 동일한 리뷰와 Run으로 이어간다.

```bash
LOGGER=.claude/skills/_shared/skill_log.py
python3 -I -B "$LOGGER" show "$SKILL_RUN"
python3 -I -B "$LOGGER" state "$SKILL_RUN" awaiting_user --note "최종안 승인 대기"
python3 -I -B "$LOGGER" note "$SKILL_RUN" "확인한 진행 또는 장애 요약"
```

`call "$SKILL_RUN" "$STEP" -- 명령 인자...`는 시작과 실제 종료 코드를 `logs/console.log`에 남긴다. 명령을 프로젝트 디렉터리에서 실행할 때는 `LOGGER`도 절대 경로로 넘긴다. 장기 실행은 Run 계획에 프로세스 식별자와 출력 위치를 함께 기록한다. producer 원본 로그는 실제 출력 경로에서 읽는다.

| 상태 | 쓰는 시점 |
|---|---|
| `running` | 단계 실행 중. 대기 상태에서 돌아올 때 새 시도를 연다 |
| `awaiting_user` | 결정이나 승인 대기 |
| `blocked` | 실행 또는 검증이 막혀 복구 대기 |
| `paused` | 자식 단계로 인계하거나 세션을 중단함 |
| `completed` | 연결된 작업이 모두 끝남 |
| `failed` | 추가 진행 없이 실패로 닫음 |

자식 Run을 먼저 닫는다. `show`는 열린 자식 수와 시도 번호를 반환한다. `run.json`과 이벤트는 도구로 갱신하고, 실제 명령·근거·커밋·남은 작업은 리뷰 `PROGRESS.md`에 남긴다.
