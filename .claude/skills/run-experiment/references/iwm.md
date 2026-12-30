# Implicit-World-Modeling 실험

[작업 규칙](../../../../Implicit-World-Modeling/AGENTS.md), [실행 가이드](../../../../Implicit-World-Modeling/README.md), [시스템 레퍼런스](../../../../Implicit-World-Modeling/ARCHITECTURE.md)를 적용한다.

## 실행과 결과 확인

- 프로젝트 디렉터리에서 `scripts/stage1_*.sh`, `scripts/stage2_*.sh` 또는 해당 실험의 전용 스크립트를 쓴다. 먼저 해당 스크립트의 `--help`와 레지스트리 자격, 등록된 데이터, 선행 checkpoint를 확인한다. 학습·평가의 모델, 데이터셋, variant, epoch를 요청에 맞게 좁힌다.
- 실행 호스트의 conda 환경, GPU, 입력 데이터와 체크포인트 경로를 확인한다. 학습 진입점의 `DRY_RUN=1`은 GPU 학습을 건너뛴다. 공통 초기화는 로그 디렉터리나 데이터 등록 심볼릭 링크를 생성할 수 있으므로 읽기 전용 점검은 기존 파일을 검사하거나 dry-run을 격리된 작업 트리에서 수행한다. EXP08/09 전용 스크립트는 각자의 `--dry-run` 지원 여부를 확인한다. 일반 eval·merge는 입력과 선행 결과를 읽어서 점검한다. 로컬 merge는 `--no-hf-upload`를 준다. 원격 제출이나 Hub 쓰기는 요청에 포함된 범위에서 수행한다.
- 실행 단위별 로그와 실제 생성된 경로를 연결한다. train은 `adapters/` 아래 checkpoint, merge는 `merged/` 아래 epoch, eval은 `eval/` 아래 해당 모델·variant·epoch·test 셋 leaf를 확인한다. Stage 1 기본 지표는 `hungarian_metrics.json`, Stage 2 기본 지표는 `action_metrics.json`이다. 실행 전에 있던 marker로 skip한 leaf는 기존 결과로 기록한다. 정본 marker를 제거해 재실행하는 절차에는 별도 삭제 승인이 필요하다.
- 비교 표에 모델·데이터 계보·split·variant·epoch·좌표계·채점 옵션·샘플 수와 누락을 남긴다. Stage 1 상태 예측은 입력 복사 효과를 분리할 수 있는 경우 `state_diff_metrics.json`과 copy baseline도 함께 본다. Stage 2는 같은 ID/OOD 집합과 좌표 모드에서 비교한다.
- 원인은 데이터 생성기와 `configs/lf_dataset/dataset_info.json`에서 시작해 `lf_registry.py`, `gen_configs.py`, `scripts/gpu_policy.py`, `scripts/_common.sh`, 해당 채점기로 좁힌다. 수치 비교 전에 score 차이가 샘플·좌표·채점 계약의 차이에서 생겼는지 확인한다.

예를 들어 Stage 1의 단일 모델·데이터셋 조합은 프로젝트 디렉터리에서 아래처럼 단계를 선택한다. Stage 2는 대상 variant와 필요한 상류 Stage 1 계보를 [CLI 계약](../../../../Implicit-World-Modeling/ARCHITECTURE.md#cli-계약--어떤-인자가-무엇을-결정하는가)과 대조한다.

```bash
bash scripts/stage1_train.sh --model "$MODEL" --dataset "$TRAIN_DATASET" --stage1-mode "$MODE"
bash scripts/stage1_merge.sh --model "$MODEL" --dataset "$TRAIN_DATASET" --stage1-mode "$MODE" --no-hf-upload
bash scripts/stage1_eval.sh --model "$MODEL" --train-dataset "$TRAIN_DATASET" \
  --eval-datasets "$EVAL_DATASETS" --stage1-mode "$MODE" --variants "$VARIANTS" --epochs "$EPOCHS"
```
