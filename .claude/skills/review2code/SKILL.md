---
name: review2code
description: 승인된 ImplicitWorldModel 수정안 리뷰를 구현하고 프로젝트별 검증·마일스톤 커밋·리뷰 갱신을 한다. 사용자가 /review2code를 호출하거나 승인된 analyze-cycle에서 인계할 때 쓴다.
disable-model-invocation: true
---

# Review2Code

`--review PATH`는 필수다. 정확히 지정한 리뷰 폴더를 사용한다. 리뷰 문서, 승인, 상태는 [리뷰 폴더](../_shared/review.md)와 [Skill Run](../_shared/logging.md)을 따른다.

## 1. 시작과 재개

1. 브랜치, HEAD, 업스트림, 작업 트리와 기존 사용자 변경을 확인한다. 리뷰의 기준 SHA 뒤에 관련 코드가 바뀌었다면 근거와 영향받는 명세를 갱신하고 재승인받는다.
2. 외부 리뷰는 [import](../_shared/review.md#도구)로 가져온다. 원본 근거를 확인하고 현재 코드에 맞춰 문서와 HTML을 제시한 뒤 사용자 승인을 받는다.
3. `attach review2code`로 승인 일치와 Run 소유권을 확인한다. 재개 시 `PROGRESS.md`를 실제 diff·커밋·검증·푸시 기록과 대조해 끝나지 않은 마일스톤부터 잇는다. 같은 파일을 다른 세션이 작업 중이면 편집을 격리한다.

## 2. 마일스톤

1. 의존성 순서로 진행하고 시작할 때마다 `verify`로 승인 문서를 대조한다. 정상 진입점에서 첫 결함을 수정하고 직접 영향을 받는 테스트와 문서를 갱신한다.
2. 변경에 닿는 검증을 실행한다. 단순 수정과 프롬프트 변경은 관련 부분 테스트를 선택한다. 새 회귀 테스트가 필요하면 기준 소스에서 의도한 이유로 실패하는지 확인한다.
3. 마일스톤 대상 경로만 스테이징하고 cached diff를 확인한 뒤 로컬 커밋한다. `FINDINGS.md` 해결표, `PROGRESS.md`, `report.html`에 수정, 검증, 커밋, 남은 항목을 반영하고 진행을 보고한다.
4. 승인된 설계 안의 구현 세부 사항은 `PROGRESS.md`에 기록한다. 계약이나 범위가 달라지면 해당 명세와 HTML의 차이를 보여 주고 재승인받는다. 검증이 막혔으면 실패한 명령·이유·남은 영향과 함께 Run을 `blocked`로 둔다.

## 3. 검증과 마무리

| 변경 대상 | 검증 진입점 |
|---|---|
| Implicit-World-Modeling | 프로젝트 환경에서 `python -m pytest tests/해당_파일.py`. 레지스트리·GPU 정책·학습 YAML 변경은 `python -m implicit_world_modeling.gen_configs --check`도 확인한다. diff-loss 런타임 수정은 AGENTS에 명시된 LlamaFactory 환경으로 검증한다. |
| Monkey-Collector | 프로젝트 디렉터리에서 `./.venv/bin/python -m pytest tests/unit/해당_파일.py`. 코드 변경 시 [개발 게이트](../../../Monkey-Collector/README.md#7-개발-게이트)의 ruff·mypy와 [작업 규칙](../../../Monkey-Collector/AGENTS.md)을 적용한다. |
| 문서·스킬 | 링크, 해당 helper의 동작, `git diff --check`를 확인한다. |

`VALIDATION.md`의 `V1`을 마지막 수정이 반영된 HEAD에서 실행한다. 전체 pytest는 프로젝트 규칙이나 승인된 검증 범위에서 요구할 때 실행한다. 검증 조건, 종료 결과와 skip·미검증 부분을 `PROGRESS.md`에 적는다.

푸시가 승인된 범위에 있으면 업스트림을 조회해 올라갈 커밋이 이번 작업과 일치하고 원격이 fast-forward 가능한지 확인한 뒤 한 번 푸시한다. 결과가 애매하거나 이미 시도 기록이 있으면 `git ls-remote`로 확인한다. 원격이 다르면 이유와 상태를 기록한다.

최종 HTML에 검증·커밋·원격 상태를 반영한다. `review2code`, 열린 `build-review`, 사이클 순서로 해당 Run을 닫고, 사용자에게 변경 결과와 검증, 남은 항목, 리뷰 페이지 경로를 보고한다.
