---
name: analyze-cycle
description: Implicit-World-Modeling 실험이나 Monkey-Collector 수집·export를 실행하거나 기존 결과를 분석하고, 근거를 바탕으로 build-review와 review2code까지 진행한다. 사용자가 /analyze-cycle로 호출할 때 쓴다.
disable-model-invocation: true
---

# Analyze Cycle

한 사이클에서 실행 근거, 리뷰, 구현 결과를 같은 로컬 리뷰 폴더에 연결한다. 대상 프로젝트의 `AGENTS.md`, `README.md`, `ARCHITECTURE.md`를 먼저 읽고 명령·출력 계약을 현재 코드에서 확인한다.

- `--project iwm|collector`는 요청에서 확실하면 추론한다. 두 프로젝트에 걸치면 실행을 소유한 쪽을 고르고 계약을 소비하는 쪽도 검토한다.
- `--input PATH`는 기존 run, collection root, eval leaf 또는 로그를 분석할 때 쓴다. 실행 요청이면 대상, 범위, 예산을 요청에서 확정하고 해당 프로젝트의 CLI로 넘긴다.
- `--review-name SLUG`는 주제에서 짓는다. `--review PATH`는 그 사이클을 재개한다. 재개할 때는 새 실행을 시작하기 전에 기존 프로세스, 로그, 종료 기록과 리뷰 상태를 맞춘다.

## 1. 실행 준비

루트에서 브랜치, HEAD, 작업 트리 상태와 실행 호스트를 기록한다. 미커밋 변경이 실행에 영향을 주면 관련 diff를 식별해 근거에 남기거나 해당 커밋의 격리된 작업 트리를 쓴다. 과거 산출물은 생성 시점의 코드 버전과 현재 HEAD를 각각 확인한다.

```bash
STORE="$PWD/.claude/skills/_shared/review_store.py"
LOGGER="$PWD/.claude/skills/_shared/skill_log.py"
python3 -I -B "$STORE" create --name "$REVIEW_NAME" --mode solution \
  --commit "$(git rev-parse HEAD)" --cycle "$PROJECT"
```

반환된 `review`와 `skill_run`의 절대 경로를 `REVIEW`, `SKILL_RUN`으로 쓴다. 재개 및 실행 로그는 [Skill Run](../_shared/logging.md)을 따른다.

새 작업은 [Run Experiment](../run-experiment/SKILL.md)에 같은 `SKILL_RUN`을 넘겨 실행한다. 시작 전에 `evidence/RUN.md`에 실행 계획을 연결한다. 기존 기록을 분석하는 경우 원본 경로와 확인하려는 범위를 적는다.

## 2. 결과와 원인 확인

1. 실행 중에는 해당 프로세스와 producer 로그·상태를 조회하고, 진행한 단위와 실패·대기 상태를 표로 보고한다. 실패·중단 후에는 산출물과 실행 상태를 확인한 뒤 복구 범위를 정한다.
2. 생산 작업이 끝나면 `evidence/RUN.md`에 명령·작업 디렉터리·코드 버전, 입력과 출력 경로, 종료 코드, 완료·부분 완료 근거와 비교 조건을 기록한다. 정본 `data/`·`outputs/`와 수집 코퍼스는 원래 위치에서 읽고 경로·요약만 기록한다. 재현에 필요한 작은 로그 발췌는 민감 정보를 가린다.
3. 사건마다 첫 오류가 발생하는 진입점과 호출자·소비자를 좁힌다. 실행 로그·샘플·재실행으로 확인한 내용과 코드에서 추정한 내용을 근거와 함께 기록한다. 원래 실행의 코드가 필요하면 기록된 SHA에서 관련 파일이나 테스트를 읽는다.
4. `finished`는 실행 또는 기존 결과 검토가 끝나고 산출물 범위가 확인됐을 때 쓴다. 실패·중단·출처 확인 실패로 증거가 부족하면 `partial`로 닫고 확인 가능한 범위를 적는다.

```bash
python3 -I -B "$STORE" close-evidence --review "$REVIEW" --outcome "$OUTCOME"
```

## 3. 리뷰와 구현

사이클 Run을 `paused`로 두고 [Build Review](../build-review/SKILL.md)에 같은 `--review`를 넘긴다. 분석만 요청받았거나 수정할 항목이 없으면 분석 결과를 보고하고 리뷰와 사이클을 닫는다. 수정이 필요하면 원인이 명확한 국소 변경은 질의 없이 최종안에 담는다. 저장·export 계약, 데이터·메트릭 비교성, 탐색 정책, 실행 범위가 달라지는 항목은 실제 근거와 선택지를 함께 검토한다.

Solution Review 전체를 사용자가 승인하면 [Review2Code](../review2code/SKILL.md)로 이어서 구현한다. 최종 검증은 해당 프로젝트와 변경에 맞춘다. 최종 보고에 실행 결과, 검증, 커밋, 리뷰 HTML 경로를 넣고 자식 Run을 닫은 뒤 사이클을 닫는다.
