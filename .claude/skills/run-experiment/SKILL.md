---
name: run-experiment
description: Implicit-World-Modeling의 Stage 1·2 실험이나 Monkey-Collector의 수집·export를 사전 점검하고 실행한다. 네이티브 로그와 산출물로 진행·종료·재개 상태를 확인하며 analyze-cycle에서도 사용한다.
---

# Run Experiment

대상 프로젝트의 `AGENTS.md`, `README.md`, `ARCHITECTURE.md`에서 실행·입력·출력 계약을 확인한다. 슬래시 인자로 프로젝트와 실행 단계를 정하고, 실행 인자는 각 프로젝트의 기존 진입점에 전달한다.

| 호출 범위 | 실제 진입점 |
|---|---|
| `--mode iwm --arm train\|merge\|eval` | Stage와 실험군에 맞는 [학습·평가 스크립트](references/iwm.md) |
| `--mode collector --arm run\|export` | [`monkey_collector.cli run\|export`](references/collector.md) |
| `--check` | 요청 범위, 실제 명령, 환경, 입력, 예상 출력과 기존 결과 확인. 실행기가 지원하는 경우에만 dry-run을 사용한다 |
| `status RUN` | 지정한 Skill Run과 그 실행의 네이티브 로그·산출물 조회 |
| `--resume-run RUN` | 기록한 명령·코드·입력·출력 경로를 대조하고 네이티브 재개 기준으로 이어서 실행 |

모델·실험군·stage·variant·epoch, 또는 대상 기기·앱·예산이 명확한 경우 해당 값을 사용한다. 수집이나 학습이 요청에 들어 있으면 실행하고, 점검만 요청받으면 점검 결과를 보고한다. 환경을 준비해야 하면 [Setup](../setup/SKILL.md)에서 해당 단계만 사용한다.

## 실행 기록

단독 호출은 [Skill Run](../_shared/logging.md)을 연다. `analyze-cycle`에서 인계받으면 해당 사이클의 `SKILL_RUN`을 그대로 사용하고 종료 코드를 사이클에 넘긴다.

```bash
LOGGER="$(git rev-parse --show-toplevel)/.claude/skills/_shared/skill_log.py"
SKILL_RUN=$(python3 -I -B "$LOGGER" start run-experiment --mode "$PROJECT" --arm "$ARM")
```

실행 전 `$SKILL_RUN/plan.md`에 작업 디렉터리, 커밋, 로컬 변경, 실제 명령, 설정 출처, 입력과 예상 출력 위치를 기록한다. 비밀값과 원본 코퍼스는 복사하지 않는다. 프로젝트 디렉터리에서 `skill_log.py call "$SKILL_RUN" "$ARM" -- …`으로 실제 명령과 인자를 배열 그대로 전달한다. 장기 실행은 PID, stdout 위치, 네이티브 로그 또는 원격 job ID를 같은 Run에 남긴다.

## 진행과 종료

- `status`는 `skill_log.py show`와 실행 계획에서 명령·경로를 찾고, 네이티브 결과에서 앱 또는 모델·variant·epoch·eval split별 상태를 표로 보고한다. 진행 중인 작업을 중복 실행하지 않는다.
- 프로세스 종료 코드와 출력 계약을 대조한다. 기존 결과 때문에 건너뛴 단위, 이번에 완료된 단위, 실패·중단·미실행 단위를 구분한다. 단독 Run은 `finish "$SKILL_RUN" "$EXIT_CODE"`로 마감한다. 명령은 성공했어도 요청한 출력이 빠졌으면 누락 이유와 범위를 보고한다.
- 재개 전에 프로세스나 원격 job의 종료 여부, 원본 Run의 계획과 완료 단위를 확인한다. 실행이 이미 마감됐다면 새 Run을 열고 원본 경로를 계획에 연결한다. producer의 resume/skip 조건을 따르고 정본 결과의 삭제와 덮어쓰기는 요청받은 범위에 한정한다.
