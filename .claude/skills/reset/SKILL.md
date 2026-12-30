---
name: reset
description: ImplicitWorldModel의 실행 설정을 점검하고 지정한 임시 override를 해제하거나, 요청된 Monkey-Collector collection root의 산출물을 범위별로 정리한다. /reset, 기본값 복원, 수집 결과 초기화 요청에 쓴다.
---

# Reset

기본값 복원과 산출물 초기화는 각각의 요청 범위에 따라 적용한다. 단독 호출은 [Skill Run](../_shared/logging.md)을 `start reset --mode config|collector`로 열고 확인한 대상과 결과를 적는다. `--check`는 변경 예상만 보고한다.

## 실행 설정 기본값

- `/reset`, `/reset config --target collector|iwm`은 관련 설정을 읽고 이번 실행에 지정한 임시 override를 확인한다. 복원 요청이 있으면 다음 실행에서 해당 옵션이나 환경변수만 빼고, 범위가 확인된 파일의 변경은 해당 부분만 되돌린다.
- Collector 기본 설정은 [`config/run.yaml`](../../../Monkey-Collector/config/run.yaml)이다. `--config`, `MC_*`, CLI 플래그가 있으면 해당 값의 출처를 확인한다. YAML의 실기기 serial은 커밋된 설정을 따른다.
- IWM은 호출 환경·플래그, 프로젝트 `.env`, 레지스트리·생성 YAML을 확인한다. 학습 YAML의 정본 재현은 [프로젝트 규칙](../../../Implicit-World-Modeling/AGENTS.md#검증-커맨드)을 따른다. 이미 생성된 데이터·체크포인트·평가 결과는 producer에 보관한다.
- 기존 `reset-defaults`의 Android 앱 endpoint 복원은 host-pull 범위에서 폐기됐다. 기기 연결을 바꾸는 요청은 [Setup의 ADB 절차](../setup/references/device.md#연결과-endpoint)를 사용한다.

## 수집 산출물 초기화

`/reset collector --root PATH --raw|--runtime|--export|--all [--check]`는 [Monkey-Collector reset](../../../Monkey-Collector/README.md#reset)의 동일 스코프를 사용한다. 호출한 root의 실제 경로와 실행 중인 수집·export를 확인한다. `raw`는 코퍼스, `runtime`은 실행 상태, `export`는 Stage 1 JSONL·이미지·메타데이터다.

```bash
# Monkey-Collector 디렉터리에서 승인받을 대상 확인
./.venv/bin/python -m monkey_collector.cli reset --root "$COLLECTION_ROOT" \
  "${SCOPES[@]}" --dry-run
```

`SCOPES`에는 요청된 네이티브 스코프 플래그를 넣는다. `--check`이면 여기서 종료한다. 삭제 대상이 요청에서 승인된 경로·범위와 일치하면 같은 명령에서 `--dry-run`을 빼고 실행한다. `review/` 판정과 `run.log`는 네이티브 CLI가 보존한다. 출력에 실제 대상과 종료 결과를 남긴다.
