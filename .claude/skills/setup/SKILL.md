---
name: setup
description: ImplicitWorldModel의 기기 및 실행 호스트 환경을 준비하거나 점검한다. Monkey-Collector의 ADB 기기·AVD·APK 준비와 두 프로젝트의 Python 환경·LlamaFactory 부트스트랩을 다룬다.
---

# Setup

`/setup client`는 Monkey-Collector의 Android 대상, `/setup server`는 명령을 실행하는 호스트를 뜻한다. 요청한 하위 작업에 맞춰 기존 도구를 사용한다. 단독 호출은 [Skill Run](../_shared/logging.md)을 `start setup --mode client|server --arm …`로 열고, 다른 스킬의 준비 단계라면 부모 Run에 기록한다.

## Client

| 호출 | 작업 |
|---|---|
| `client check --serial S` | ADB 연결, 대상 기기와 설치 상태 확인 |
| `client emulator --avd NAME` | 요청된 AVD 준비·부팅·검증 |
| `client provision --serial S --only PKG …` | 카탈로그 지원 APK 확인·설치 |
| `client endpoint` | 호스트에서 대상 기기에 닿는 ADB 경로를 확인하고 수집 명령의 `--serial`을 정함 |

[기기 준비](references/device.md)에 따라 실행한다. Monkey-Collector의 연결 설정은 호스트 ADB 선택과 `--serial`로 적용한다. 설치나 앱 온보딩, 테스트용 데이터 삽입은 해당 단계가 요청에 포함된 경우에 진행한다.

## Server

| 호출 | 작업 |
|---|---|
| `server check --target collector` | 호스트 ADB, 프로젝트 Python, 설정과 카탈로그 점검 |
| `server prepare --target collector` | 프로젝트의 uv 환경 준비 |
| `server check --target iwm` | conda 환경, LlamaFactory 상태, 요청한 데이터·GPU 전제 점검 |
| `server prepare --target iwm` | conda 환경 및 커밋된 pin·patch에 맞춘 LlamaFactory 준비 |

[호스트 환경](references/host.md)의 명령을 프로젝트 디렉터리에서 실행한다. 수집이나 학습까지 요청했으면 [Run Experiment](../run-experiment/SKILL.md)에서 이어서 실행한다. 마무리에는 확인한 기기·호스트·설정과 실패 또는 누락된 전제를 기록한다.
