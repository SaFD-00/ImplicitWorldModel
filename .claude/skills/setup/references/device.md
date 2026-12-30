# Monkey-Collector 기기 준비

[기기 규칙](../../../../Monkey-Collector/AGENTS.md#1-디바이스--어느-것을-몰고-어느-것을-건드리면-안-되는가)과 [카탈로그·provision 사용법](../../../../Monkey-Collector/README.md#3-카탈로그)을 따른다. 수집 대상은 기본 설정의 실기기이며, `emulator-5556`은 다른 작업이 점유 중이다. 실계정 기기에는 action guard가 없다.

## 연결과 endpoint

1. 실제 실행 호스트에서 `adb devices -l`로 연결 상태를 보고 요청된 serial을 확인한다. `offline`·`unauthorized`이면 먼저 ADB 연결 또는 기기 승인 상태를 복구한다.
2. 대상 확인 뒤 `adb -s "$SERIAL" get-state`와 `adb -s "$SERIAL" shell wm size`를 확인한다. 설치 확인은 `adb -s "$SERIAL" shell pm list packages`나 아래 `sync-installed --dry-run`을 쓴다.
3. Python 수집기는 같은 호스트의 ADB를 통해 기기를 직접 제어한다. 원격 실행 요청이면 그 실행 호스트에서 기기가 보이는지 검증하고 `monkey-collect run --serial "$SERIAL"`로 선택한다. 예전 Android 앱의 server IP/port 설정은 host-pull 전환으로 폐기됐다.
4. stayon·OTA 억제·회전 설정은 정상 `run` 시작 시 적용된다. 준비 점검은 기기 설정을 조회하고, 수집을 시작할 때 [수집 절차](../../run-experiment/references/collector.md)로 넘긴다.

## 요청된 AVD

- 명시한 AVD 이름을 `emulator -list-avds`와 비교한다. 이미 실행 중이면 해당 emulator serial의 `adb -s SERIAL emu avd name`과 일치하는지 확인한다. 점유 중인 serial에는 질의나 설정 명령을 보내지 않는다.
- 기존 AVD는 `emulator -avd "$AVD"`로 부팅한다. 새 AVD가 필요하면 SDK 도구 `sdkmanager`, `avdmanager`로 요청된 API·ABI의 이미지를 확인해 생성한다. 대상 APK의 ABI와 호스트 가속 지원을 같이 확인한다. 이름 충돌이나 초기화가 필요한 경우 기존 AVD의 상태와 소유권을 먼저 확인한다.
- ADB에 연결된 뒤 `adb -s "$SERIAL" shell getprop sys.boot_completed`가 `1`인지, 예상 화면 크기와 기기 상태가 맞는지 본다. 후속 명령은 확인된 serial을 계속 쓴다.

## APK 및 앱 상태

```bash
./.venv/bin/python -m monkey_collector.cli sync-installed --serial "$SERIAL" --dry-run
./.venv/bin/python -m monkey_collector.cli provision --serial "$SERIAL" \
  --only "${PACKAGES[@]}" --dry-run --no-download
```

`PACKAGES`는 요청한 카탈로그 package ID 배열이다. 기본 설치 소스는 APK 캐시 → AndroidWorld 고정 버전 → F-Droid다. 실제 설치 요청은 `--dry-run`을 빼고, 다운로드가 범위에 포함되면 `--no-download`도 뺀다. AVD에서 생긴 설치 상태는 커밋된 실기기 카탈로그에 반영하지 않는다. 해당 기기의 실제 설치 목록과 카탈로그의 수집 대상 교집합을 확인한다.

첫 실행에 권한 화면이나 계정 안내가 있으면 현재 기기의 화면에서 확인한다. 이전 AVD 테스트의 [앱별 온보딩](app-first-run.md), [추가 앱 관찰](app-first-run-batch2.md), [설치·로그인 기록](install-matrix.md)은 참고 자료다. 별도 시험 AVD의 더미데이터가 필요하면 [seed 절차](seed-helpers.md)를 읽고 현재 앱 버전에서 레시피를 대조한다.
