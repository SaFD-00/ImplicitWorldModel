# 실행 호스트 준비

## Monkey-Collector

[설치 가이드](../../../../Monkey-Collector/README.md#1-설치)에 따라 프로젝트 디렉터리에서 `uv sync --locked`를 쓴다. 개발 검증 도구도 요청하면 `uv sync --locked --extra dev`를 사용한다. 설치 후 아래 명령은 기기나 API 호출 없이 패키지·설정·카탈로그를 점검한다.

```bash
./.venv/bin/python -m monkey_collector.cli --help
./.venv/bin/python -m monkey_collector.cli catalog --stats
```

실행 호스트에서 ADB 경로와 기기 연결을 [기기 준비](device.md)에 따라 확인한다. LLM 경로를 쓰는 경우 `OPENROUTER_API_KEY` 설정 여부만 점검한다. 키가 비어 있으면 구조 해시·랜덤 입력 등 현재 코드의 fallback 경로를 사용한다.

## Implicit-World-Modeling

[설치 가이드](../../../../Implicit-World-Modeling/README.md#1-설치)에 맞춘 conda 환경에서 진행한다. 환경 준비가 요청되면 프로젝트 디렉터리에서 `python -m pip install -e '.[llamafactory]'`와 `bash scripts/setup_llamafactory.sh --install --verify`를 사용한다.

읽기 전용 점검은 활성 환경, 기존 `LlamaFactory/` checkout과 pin, 패치 및 설치 상태부터 확인한다. `setup_llamafactory.sh --verify`도 먼저 clone·pin·patch 경로를 거치므로 준비를 승인받았을 때 실행한다. 커밋 YAML 확인은 `python -m implicit_world_modeling.gen_configs --check`를 쓴다. GPU·데이터셋·모델을 지정했다면 [실험 설정](../../run-experiment/references/iwm.md)에 따라 해당 조합의 자격과 전제를 점검한다.
