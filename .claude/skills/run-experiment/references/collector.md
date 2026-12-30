# Monkey-Collector 수집·export

[작업 규칙](../../../../Monkey-Collector/AGENTS.md), [실행 가이드](../../../../Monkey-Collector/README.md), [시스템 레퍼런스](../../../../Monkey-Collector/ARCHITECTURE.md)를 적용한다.

## 수집

- 기존 기록은 지정한 collection root에서 읽는다. 새 수집은 요청한 기기 serial, package ID, 예산으로 범위를 한정한다. 기기 점유를 확인하고 `emulator-5556`은 사용하지 않는다. 실제 계정이 로그인된 폰에는 action guard가 없다. 앱 데이터나 계정에 영향을 주는 수정과 초기화는 해당 조치가 승인된 경우에만 수행한다.
- 프로젝트 디렉터리에서 `run`에 `--serial`, `--apps`, `--root`를 지정한다. 새 실행은 지정된 root를 쓰거나 `$SKILL_RUN/records/collection`에 격리한다. 기존 산출물을 이어받을 때는 동일 root와 설정을 쓰고 `--force`는 명시적인 재수집에만 사용한다.
- 사전 점검은 `catalog --stats`와 [기기 점검](../../setup/references/device.md#연결과-endpoint)으로 카탈로그의 수집 가능 여부와 실설치를 대조한다. `--include-auth`가 지정된 경우에만 계정 필요 앱을 포함한다. `run`에는 dry-run 플래그가 없다.
- `run.log`와 `raw/{package}/metadata.json`의 `stop_reason`, `completed_at`을 대조한다. `completed_at`은 예산 소진 후 재실행 시 앱을 건너뛰는 표시다. 프로세스가 0으로 종료해도 대상 앱이 없거나 일부 앱만 확인됐는지 점검한다. 중단·오류·복구 한도 종료는 별도로 기록한다.
- 앱별 관측·triple·AIG page/edge·activity coverage·LLM 호출/비용을 필요한 범위에서 집계한다. `raw/{package}/`의 `triples.jsonl`, `graph.json`과 `runtime/apps/{package}/`의 CSV를 함께 본다. 정책 효과를 주장할 때는 AGENTS의 측정 프로토콜에 맞춰 시작 앱 상태, seed, 기기, 예산, 변동을 확인한다. 실계정 리셋은 그 조치가 승인된 경우에만 한다.

```bash
./.venv/bin/python -m monkey_collector.cli run --serial "$SERIAL" \
  --apps "${PACKAGES[@]}" --root "$COLLECTION_ROOT" --budget-mode time --max-duration "$DURATION"
```

`PACKAGES`는 요청한 package ID 배열이다. 스텝 예산은 같은 위치에 `--budget-mode steps --max-steps "$STEPS"`를 쓴다. 두 예산 중 선택된 모드만 종료에 적용된다.

## Export와 소비 계약

- `./.venv/bin/python -m monkey_collector.cli export --root "$COLLECTION_ROOT"`는 같은 root에 JSONL, 이미지, `export_meta.json`을 쓴다. 읽기 전용 점검은 해당 root의 `raw/`와 기존 `review/` 및 export 파일을 확인한다. 검증용 export는 해당 실행의 작업 root에서 수행한다. 이 경로는 디바이스가 필요 없다.
- `export_meta.json`의 분할과 드롭 사유, review 판정 및 stale 수를 확인한다. 수집의 AIG와 export의 입력인 triple을 구분한다. 오답이 좌표 문제면 세션 해상도, 스크린샷에서 유도한 export 프레임, XML bbox와 action의 변환을 함께 확인한다.
- 수집 문제는 `cli.py` → `loop.py` → 탐색·page matching·semantic·session/AIG 순으로 좁힌다. export 문제는 `export.py`와 `review/`의 판정 적용을 추적한다. 소비 계약을 바꾸는 경우 [IWM 데이터 빌더](../../../../Implicit-World-Modeling/scripts/build_exp08_data.py)와 두 프로젝트의 검증 요건도 확인한다.
