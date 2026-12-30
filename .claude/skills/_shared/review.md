# 리뷰 폴더

리뷰 정본은 Git에서 무시하는 `.claude/reviews/<KST>_<review-name>/`의 Markdown이다. 한 리뷰를 같은 경로에서 재개하고 커밋에 포함하지 않는다.

## 문서

| 파일 | 기록할 내용 | 모드 |
|---|---|---|
| `README.md` | 상태, 결과, 읽는 순서 | 공통 |
| `SCOPE.md` | 요청, 대상 프로젝트, 기준 커밋, 범위와 제약 | 공통 |
| `ANALYSIS.md` | 실행·데이터 흐름, 분석 결과와 한계 | 공통 |
| `FINDINGS.md` | `F`별 판정, 조건, 원인, 영향, 근거, 구현 후 해결표 | 공통 |
| `SOURCES.md` | `S`별 출처, 관련 버전과 사용 범위 | 공통 |
| `PROGRESS.md` | 상태, 마일스톤, 명령·검증 결과, 커밋·푸시, 재개 지점 | 공통 |
| `report.html` | 브라우저에서 읽는 설명과 상태 | 공통 |
| `DESIGN.md` | 수정안, 대안, 호환성, 회귀 위험 | solution |
| `DECISIONS.md` | `Q`별 질문·답, `D`별 결정과 근거 | solution |
| `SPEC.md` | `C`별 바꿀 파일·심볼, 동작, 경계 조건 | solution |
| `PLAN.md` | `M`별 의존성·완료 조건, 발견·수정·테스트 연결, 푸시 범위 | solution |
| `VALIDATION.md` | `T`별 명령, 입력, 성공 기준과 최종 검증 `V1` | solution |

해당 사항이 없으면 그 이유를 짧게 적는다. 해결표에는 발견, 마일스톤, 커밋, 수정, 검증, 남은 영향을 연결한다. `evidence/`에는 검증된 원본 경로와 필요한 발췌를 보관한다. 대용량 산출물의 원본은 producer 경로에서 확인한다.

## HTML 설명 페이지

결론과 근거를 앞에 두고 발견, 수정안, 검증·마일스톤 상태를 관련 ID와 함께 표시한다. 네트워크 없이 파일 하나로 열리게 하고, 코드·로그·XML은 HTML escape하고 민감 정보를 가린다. 원문 변경은 Markdown에 먼저 반영하고 페이지에서 달라진 부분을 갱신한다. 링크, 상태, ID와 값이 원문과 일치하는지 확인하고 가능한 경우 브라우저에서 렌더링한다.

## 도구

저장소 루트에서 실행한다. `REVIEW`에는 실제 리뷰 경로, `REVIEW_NAME`에는 소문자·숫자·하이픈으로 된 이름을 넣는다.

```bash
STORE=.claude/skills/_shared/review_store.py
python3 -I -B "$STORE" create --name "$REVIEW_NAME" --mode "$MODE" --commit "$(git rev-parse HEAD)"
python3 -I -B "$STORE" attach build-review --review "$REVIEW"
python3 -I -B "$STORE" import --source "$SOURCE" --name "$REVIEW_NAME" --commit "$(git rev-parse HEAD)"
python3 -I -B "$STORE" approve --review "$REVIEW" --evidence "$USER_APPROVAL"
python3 -I -B "$STORE" verify --review "$REVIEW"
python3 -I -B "$STORE" attach review2code --review "$REVIEW"
```

- `create`는 독립 리뷰와 Build Review Run을 한 번에 만들고 두 절대 경로를 반환한다. `attach build-review`는 기존 리뷰를 재개하거나 사이클에서 처음 인계받을 때 쓴다.
- `import`는 표준 이름의 Markdown을 가져와 `evidence/imported-source/`에 원본과 manifest를 남긴다. 나머지 근거는 출처를 적고 필요할 때 찾아 읽는다. 기존 승인 표시는 사용자 재승인에 참고하고 새 `report.html`을 생성한다.
- `attach`는 재개할 Run을 찾아 반환한다. 이전 세션이 끝난 것이 확인된 경우 `--interrupted`로 실행 중 상태를 이어받을 수 있다. 이미 끝난 단계를 다시 하라는 요청을 받았으면 `--new`로 시작한다. 동시에 열린 Run이 여럿이면 먼저 현재 소유권을 확인한다.

## 승인과 변경

사용자가 최종 Solution Review 전체를 승인한 실제 문구를 `--evidence`에 넣는다. `approve`는 `SCOPE`, `DESIGN`, `DECISIONS`, `SPEC`, `PLAN`, `VALIDATION`의 내용을 `evidence/approvals/R<n>/`에 고정한다. `verify`와 `attach review2code`는 승인본과 현재 문서를 대조한다. 승인 문서가 달라지면 diff를 검토하고 재승인을 받는다. 실행 중 바뀌는 상태와 구현 세부 사항은 `PROGRESS.md`와 `FINDINGS.md`에 기록한다. `report.html`은 해당 문서를 반영해 갱신한다.
