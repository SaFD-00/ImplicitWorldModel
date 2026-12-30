---
name: build-review
description: ImplicitWorldModel의 현행 코드·실행 기록을 조사해 분석 또는 수정안 리뷰와 HTML 설명 페이지를 만들고 승인받는다. 사용자가 /build-review를 호출하거나 analyze-cycle에서 인계할 때 쓴다.
disable-model-invocation: true
---

# Build Review

[리뷰 문서와 승인](../_shared/review.md), [Skill Run](../_shared/logging.md)을 따른다. 이 단계에서 생성하고 수정할 파일은 리뷰 폴더의 문서, 근거, HTML이다.

- `--mode analysis|solution`은 요청에 따라 정한다. 원인·현황 분석은 `analysis`, 수정안은 `solution`이다.
- `--review PATH`가 있으면 정확한 폴더로 재개한다. `analyze-cycle`이 넘긴 폴더는 실행 근거가 닫혔는지 확인하고 이어서 쓴다.
- 새 리뷰는 `--review-name SLUG`를 받거나 주제에서 짓는다. 해당 프로젝트 트리오와 Git 상태를 확인한 뒤 [create](../_shared/review.md#도구)로 시작한다.

## 1. 조사와 설계

1. 조사 범위, 기준 SHA, 작업 트리, 관련 실행·데이터의 출처를 기록한다. 수집기 export와 모델 파이프라인이 만나는 변경은 양쪽 입력과 소비 지점을 확인한다.
2. 정상 진입점에서 실행·저장·채점 순서를 추적한다. 발견 `F`마다 기대 동작, 재현 조건, 첫 원인, 영향, `file:line`, 근거 경로를 넣고 확인한 판정과 추정을 표시한다.
3. `solution`이면 발견별 수정안, 호환성·회귀 위험, 바꿀 파일과 심볼을 명시한다. 수정과 검증이 같이 끝나는 단위로 마일스톤을 잡고, 푸시가 요청 범위에 속하는지도 기록한다.
4. 저장 계약, 실험 비교 조건, 앱 상태 등 선택이 필요한 부분을 실제 근거와 함께 묻고 `DECISIONS.md`에 기록한다. 재개할 때 그 문서와 `PROGRESS.md`부터 읽는다. 사용자 결정을 기다리는 동안 Run 상태는 `awaiting_user`다.

## 2. 승인과 인계

- `analysis`는 리뷰 문서와 `report.html`을 완성한 뒤 결과를 보고하고 Run을 `completed`로 닫는다. 사이클에서 수정 항목이 없으면 같은 방식으로 닫는다.
- `solution`은 전체 범위, 수정안, 마일스톤, 검증, 푸시 범위를 문서와 `report.html`로 제시한다. 단순 항목은 설계 질의를 생략할 수 있다. 전체 최종안에 대한 사용자 승인 문구를 받은 후 [approve](../_shared/review.md#승인과-변경)를 실행하고 Run을 `paused`로 둔다.
- 현재 요청에 구현이 포함되면 승인 직후 같은 폴더로 [Review2Code](../review2code/SKILL.md)를 이어서 수행한다. 사용자가 리뷰까지만 요청했으면 완료 결과와 경로를 보고하고, 나중에 `review2code`가 같은 리뷰를 열 수 있도록 승인 기록을 유지한다.
