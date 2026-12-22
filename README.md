# openwrt-t5004

ipTIME T5004 전용 커스텀 OpenWrt 빌드 레시피와 펌웨어 릴리스입니다. 이 저장소에는 **빌드 레시피만** 들어 있고, 완성된 이미지는 [Releases](https://github.com/debpolaris/openwrt-t5004/releases)에 있습니다.

**받는 사람용 요약**: Releases에서 `*-squashfs-sysupgrade.bin`과 `SHA256SUMS`를 같은 폴더에 내려받아 `sha256sum -c --ignore-missing SHA256SUMS`로 확인한 뒤, **현장에서 LAN으로 접속해** `sysupgrade -n`으로 설치하십시오. `SHA256SUMS`는 Release에 평면으로 올라간 자산 파일명을 기준으로 하며, 내려받은 파일만 검증합니다. 원격 플래시는 지원하지 않는 시나리오입니다(아래 이유). 설치 후 구성은 이 저장소 밖에서 합니다.

## 왜 공식 OpenWrt 대신 커스텀 빌드인가

- **커널 보안 패치**: 이 빌드는 **Linux 6.12.118**이며 CVE-2026-98432와 CVE-2026-99288(NoisyTCP) 수정을 빌드 시 소스 수준에서 검증합니다.
- **DNS/SSH 보안 패치**: dnsmasq를 `2.93-r4`로 올려 CVE-2026-93006/93007/93008/93009/93011 및 CNVD-C-2026-590208 수정을 포함하고, Dropbear를 `2026.94-r1`로 올려 2026.92/93 보안 수정을 포함합니다.
- **재현 가능성**: `config/sources.json`이 시리즈(`series`)·브랜치(`branch`)·커밋·커널 버전과 4개 피드, AWG 소스를 고정합니다. 같은 레시피 → 같은 이미지. 시리즈 표기는 태그·릴리스 제목·노트에 자동으로 반영됩니다.
- **AmneziaWG 선택 제공**: 공식 저장소에 없는 AWG 커널 모듈/도구를 이 커널과 일치하는 버전으로 빌드해 **선택 패키지**로 동봉합니다. 기본 이미지에는 설치하지 않습니다.
- **SSH**: 기본 SSH는 Dropbear입니다. `openssh-sftp-server`는 펌웨어에 포함합니다. `openssh-server`와 `openssh-server-pam`은 포함하지 않으며, 빌드 검증이 이 패키지를 거부합니다.
- **복원 스크립트 전제 패키지**: 현장 복원 스크립트가 `dropbear`, `openssh-sftp-server`, `kmod-wireguard`, `wireguard-tools`, `uboot-envtools`(`fw_printenv`)를 전제로 합니다. 특히 `uboot-envtools`는 U-Boot `ethaddr`를 읽는 데 필요합니다.
- **불필요한 서비스 제외**: `microsocks`와 `luci-proto-amneziawg`는 빌드 설정에서 명시적으로 제외합니다.
- **자격증명 비 embed**: 이미지에 SSH 키·비밀번호 해시·개인키가 없음을 빌드 시 검사합니다.

## 현재 릴리스

[`v25.12-k6.12.118-1ae48a30b49e-e744153ea27f`](https://github.com/debpolaris/openwrt-t5004/releases/tag/v25.12-k6.12.118-1ae48a30b49e-e744153ea27f) (prerelease)

- OpenWrt 25.12-SNAPSHOT, revision `custom-1ae48a30b49e`, target `ramips/mt7621`, device `iptime,t5004`
- Linux 6.12.118, dnsmasq 2.93-r4, Dropbear 2026.94-r1 + `openssh-sftp-server`, WireGuard 포함, AWG 선택 모듈, 패키지 130개
- dnsmasq CVE-2026-93006/93007/93008/93009/93011·CNVD-C-2026-590208 수정과 Dropbear 2026.92/93 보안 수정을 포함합니다.
- **실기기 부팅·네트워크 테스트는 하지 않았습니다.** prerelease로 표시하는 이유입니다.
- 이전 `v25.12-k6.12.118-081ea0bddbf0-5a443a406ad3` 릴리스는 dnsmasq/Dropbear 보안 패치가 없어 이 태그로 대체했습니다.
- 알려진 제한: VLAN-aware bridge STP 사용 전 [OpenWrt issue 25457](https://github.com/openwrt/openwrt/issues/25457) 검토.

## 설치

```sh
# 현장에서 LAN 접속 후, 설정 전부 삭제하고 설치
sysupgrade -n /tmp/openwrt-ramips-mt7621-iptime_t5004-squashfs-sysupgrade.bin
```

- **원격 플래시 금지 사유**: 이미지에는 openssh-server가 없고 기본 dropbear는 자격증명이 없습니다. 접속이 끊기면 원격으로 복구할 수단이 없습니다. T5004에는 원격 콘솔이 없습니다.
- 설정 유지 업그레이드를 하더라도 `/root/.ssh/authorized_keys`와 `/root`의 스크립트는 기본 보존 대상이 아닙니다. `/etc/sysupgrade.conf`에 보존 목록을 명시하십시오.
- `*-initramfs-kernel.bin`은 플래시 없이 RAM으로 부팅해 테스트/복구할 때 씁니다.
- 커널 멤버는 3,438,422 bytes(약 3.28 MiB)로 T5004의 4 MiB 커널 파티션 이내임을 확인했습니다.

## 설치 후 구성

구성 스크립트와 자격증명은 이 저장소에 없습니다. 이미지에는 SSH 키가 없으므로 첫 로그인은 현장 LAN에서 합니다.

- **kmod ABI**: 이 이미지의 커널은 `config/sources.json`의 `openwrt.kernel`이고 공식 저장소의 kmod는 다른 ABI입니다. kmod 계열은 공식 저장소에서 설치하지 말고 릴리스의 `matching-packages.tar.zst`와 공개키 파일 `openwrt-25.12.pem`, `public-key.pem`을 사용하십시오.
- **owut / attended sysupgrade**: 공식 ASU 서버는 이 커널 패치를 모르는 이미지를 만듭니다. 업그레이드는 이 저장소 CI로 재빌드하십시오.

## 선택: AmneziaWG 설치

```sh
mkdir -p /tmp/awg-repo /tmp/awg-keys
tar -xf /tmp/matching-packages.tar.zst -C /tmp/awg-repo
cp /tmp/openwrt-25.12.pem /tmp/public-key.pem /tmp/awg-keys/
apk add --keys-dir /tmp/awg-keys \
  --repository file:///tmp/awg-repo/packages \
  --repository file:///tmp/awg-repo/targets/ramips/mt7621/packages \
  kmod-amneziawg amneziawg-tools
```

개별 `.apk` 파일은 서명이 없으므로 반드시 번들 서명 저장소를 통해 설치하십시오.

## 검증 상태

CI(`scripts/collect.py`, `scripts/verify.py`)와 독립 재검증으로 확인한 것:

- `SHA256SUMS` 19개 항목 일치, `profiles.json` 해시와 실제 이미지 일치
- 매니페스트의 `dnsmasq 2.93-r4`, `Dropbear 2026.94-r1` 버전 일치
- sysupgrade `CONTROL`/uImage/SquashFS 구조, 커널 파티션 크기 적합
- 메타데이터 `compat_version 1.1`, 지원 기기 `iptime,t5004`
- 매니페스트에 Dropbear·`openssh-sftp-server`·WireGuard·`uboot-envtools` 존재, OpenSSH 서버·AWG·microsocks 부재
- 커널 소스의 CVE-2026-98432·CVE-2026-99288 수정 존재, 컴파일된 `UTS_RELEASE` = 6.12.118
- 기존 설정·패키지 누락 없음, 이미지에 자격증명/개인키 없음, 선택 패키지 설치 시뮬레이션 통과

확인하지 않은 것: 실기기 부팅, 무선/유선 네트워크 동작, WireGuard 실터널, 장기 안정성.

## 커널 보안 업데이트

로컬 빌드는 사용하지 않습니다. 빌드와 릴리스는 GitHub Actions만 사용합니다.

1. `config/sources.json`의 `openwrt.commit`을 보안 패치가 들어 있는 해당 시리즈 브랜치(`openwrt.branch`) 커밋으로 바꿉니다. 시리즈가 바뀌는 경우는 아래 "시리즈 전환"을 따릅니다.
2. 같은 파일의 `openwrt.kernel`을 그 커널 버전으로 바꿉니다. `scripts/prepare.py`, `scripts/verify.py`, `scripts/collect.py`는 이 값을 읽어 소스와 컴파일 결과가 일치하는지 확인합니다.
3. Actions에서 `Build T5004 firmware`를 `workflow_dispatch`로 실행합니다. 성공하면 prerelease가 만들어집니다.

CVE 수정 여부를 보는 소스 패턴은 `scripts/verify.py`에 있습니다. 새 커널에서 그 패턴이 바뀌면 검사도 같이 고칩니다.

## dnsmasq / Dropbear 보안 업데이트

`config/sources.json`의 `openwrt.commit`에 dnsmasq 보안 수정이 포함된 커밋을 고정하고, `config/dropbear/` 오버레이의 `Makefile`, `Config.in`, `patches/`를 새 Dropbear 릴리스에 맞춰 갱신합니다. `scripts/verify.py`는 빌드된 매니페스트에서 `dnsmasq 2.93-r4`와 `dropbear 2026.94-r1`을 확인합니다. 오버레이는 임시 장치이므로 매월 존속 필요성을 재평가합니다(아래 "오버레이 수명주기").

## 오버레이 수명주기 (임시 장치)

`config/dropbear/`는 **업스트림이 아직 제공하지 않는 보안 수정을 선행 적용하기 위한 임시 오버레이**입니다. 영구 커스텀이 아니므로 매 빌드마다 존속 필요성을 재평가합니다.

현재 존재 이유: 핀된 OpenWrt 커밋이 가진 Dropbear보다 높은 버전(`2026.94-r1`)이 필요했고, 그 버전이 2026.92/93 보안 수정을 포함하기 때문입니다. `patches/`의 8개 패치는 전부 OpenWrt 업스트림 표준 패치이며 사용자 커스텀이 아닙니다.

매월 판정 기준:

| 상황 | 조치 |
| --- | --- |
| 새 핀의 업스트림 버전이 오버레이 버전 이상이고 필요한 수정을 모두 포함 | **폐지 후보** — 게이트에서 사람 승인 후 제거 |
| 업스트림이 아직 해당 수정을 미포함 | **유지** — 필요 시 오버레이를 새 버전으로 갱신 |
| 오버레이에 업스트림에 없는 패치가 존재 | **유지** — 해당 패치 유실 여부를 확인한 뒤 결정 |

폐지 전 필수 증거: 업스트림 `package/network/services/dropbear/Makefile`의 `PKG_VERSION`/`PKG_RELEASE`와 `patches/` 목록을 오버레이와 대조하여, **오버레이에만 있는 패치가 없음**을 확인합니다. 버전 번호만 비교하고 폐지하지 않습니다.

폐지 시 한 커밋으로 함께 가야 하는 것:

1. `config/dropbear/` 삭제
2. `scripts/prepare.py`의 `apply_dropbear_overlay()` 호출 제거 — 현재 무조건 호출되며 디렉터리가 없으면 예외를 던집니다
3. `scripts/verify.py`의 `REQUIRED_MANIFEST_VERSIONS`를 업스트림 버전으로 갱신
4. `scripts/test_verify.py`의 `test_dropbear_overlay_replaces_package` 제거 또는 갱신
5. `config/sources.json`의 `openwrt.commit`을 해당 업스트림 버전이 포함된 커밋으로 범프
6. 이 문서 갱신

오버레이를 신설하는 경우도 같은 절차를 따르며, 사람 승인 없이 신설하지 않습니다.

## 커널 수정이 업스트림에 아직 없을 때

커널 CVE 수정이 kernel.org에는 공개됐지만 OpenWrt 브랜치가 아직 커널을 범프하지 않은 경우가 있습니다. 이 저장소에는 **커널 패치 오버레이 메커니즘이 없습니다.** 커널 수정은 `openwrt.commit` 핀이 가진 커널 버전으로만 얻으며, `scripts/prepare.py`가 `target/linux/generic/kernel-<series>`의 `LINUX_VERSION-<series>` 일치를 검사합니다.

따라서 이 상황에서는 자동 커밋하지 말고 게이트에서 선택지를 제시합니다:

- 업스트림 범프 대기 (가장 안전)
- 범프가 이미 들어간 더 새로운 시리즈 브랜치 커밋으로 핀 이동
- 커널 패치 오버레이 신설 (`prepare.py`·`verify.py` 변경 필요, 사람 승인 필수)

`scripts/verify.py`의 CVE 소스 패턴을 삭제하거나 완화해서 빌드를 통과시키는 것은 **어떤 경우에도 금지**입니다. 검사가 실패하면 그것은 수정이 없다는 뜻이므로, 검사를 고치는 대신 소스를 고쳐야 합니다.

## 시리즈 지원 기한 (업스트림 정책)

2026-12-19 업스트림 정책 변경([forum 256452](https://forum.openwrt.org/t/256452))으로 보안 지원 기간이 단축되었습니다. 월간 검토는 이 기한을 기준으로 시리즈 전환 필요성을 판단합니다.

- **정책**: 각 메이저 릴리스는 차기 메이저 릴리스가 발표될 때까지만 지원합니다. 한 번에 하나의 안정화 시리즈만 유지보수합니다.
- **25.12 지원 종료 예상: 2027년 2월.** 그 이후에는 시리즈 전환이 선택이 아니라 필수 경로입니다.
- 24.10은 2026-09 EoL이며 변동 없습니다.
- **Security Advisories 위키 유지보수 중단.** `openwrt.org/advisory/start`는 더 이상 갱신되지 않습니다. 보안 수정은 해당 시리즈의 릴리스 노트·변경로그 또는 GitHub Security Advisories(repo-scoped)에서 확인합니다. `openwrt.org` 본문은 Anubis 봇 차단이 걸릴 수 있으므로 `forum.openwrt.org/raw/<토픽ID>` 형식으로 우회합니다.
- **CVE만으로는 부족합니다.** 모든 보안 수정에 CVE가 부여되지 않으므로, GHSA만 있는 항목과 커밋 메시지 기반 보안 수정도 검토 대상입니다. 식별자는 CVE가 있으면 CVE, 없으면 GHSA ID를 씁니다.
- 업스트림은 커널 LTS 범프의 회귀 위험을 명시적으로 인정합니다. 커널 핀은 브랜치 tip보다 **릴리스 태그** 기준이 안전합니다.

기한이 다가오면 월간 검토에서 시리즈 전환 게이트를 반드시 보고합니다. 전환 절차는 아래 "시리즈 전환"을 따릅니다.

## 시리즈 전환 (예: 25.12 → 26.x)

시리즈 전환은 월간 보안 범프와 다른 작업이며 **자동 커밋 대상이 아닙니다.** 에이전트는 전환을 감지하면 커밋하지 않고 중단한 뒤 아래 체크리스트를 보고해야 합니다.

`config/sources.json`의 `openwrt.series`가 태그·릴리스 제목·노트의 시리즈 표기를 결정하고, `openwrt.branch`는 업스트림 조회 기준 브랜치입니다. `scripts/collect.py`가 빌드된 이미지의 실제 버전과 `series` 일치를 검사하므로 선언이 틀리면 빌드가 실패합니다.

전환 시 함께 확인해야 하는 것:

1. **피드 재핀**: `feeds`의 4개 커밋을 새 시리즈 브랜치(`openwrt-<series>`)의 커밋으로 다시 고정합니다. 피드는 시리즈별로 ABI가 다릅니다.
2. **kmod ABI**: 커널이 바뀌면 공식 저장소 kmod는 호환되지 않습니다. 릴리스의 `matching-packages.tar.zst`만 사용한다는 전제가 유지되는지 확인합니다.
3. **AWG 호환**: `awg_kernel.version`이 새 커널과 일치해야 합니다. `scripts/prepare.py`는 AWG Makefile의 `Build/Prepare` 오버라이드와 `WIREGUARD_VERSION` 줄을 정규식으로 제거하므로, 업스트림 구조가 바뀌면 이 검사가 실패합니다.
4. **패키지 구성**: `config/t5004.config`의 패키지명·기본값이 새 시리즈에서 유효한지 확인하고 `scripts/verify.py`의 `REQUIRED_CONFIG`를 함께 갱신합니다.
5. **커널 파티션**: 새 커널이 T5004의 4 MiB 커널 파티션을 넘지 않는지 확인합니다.
6. **Dropbear 오버레이**: `config/dropbear/`가 새 시리즈의 패키지 구조와 맞는지 확인합니다.
7. **보안 검사 패턴**: `scripts/verify.py`의 CVE 소스 패턴과 `REQUIRED_MANIFEST_VERSIONS`, `scripts/test_verify.py`를 갱신합니다.
8. **현장 검증**: 시리즈 전환은 설정 마이그레이션 위험이 크므로 실기기 부팅·네트워크 확인 없이 플래시하지 않습니다.

## 빌드 재현

GitHub Actions 워크플로 `Build T5004 firmware`를 `workflow_dispatch`로 실행합니다. hosted runner에서 핀된 소스를 받아 빌드하고, 검증 후 `dist/`를 아티팩트로 올립니다(90일 보존). 성공하면 `v25.12-k<kernel>-<openwrt-commit12>-<recipe-commit12>` 태그의 **prerelease**를 자동 생성하고 펌웨어·선택 패키지·검증 파일·대응 소스를 Release 자산으로 업로드합니다.

```
config/sources.json   # 핀된 커밋/버전
config/dropbear/      # Dropbear 패키지 오버레이
config/t5004.config   # 빌드 설정(대상 기기, WireGuard, AWG=m, 제외 목록)
scripts/prepare.py    # 소스 준비
scripts/build.sh      # 빌드
scripts/verify.py     # 설정/커널 검증
scripts/collect.py    # 이미지/매니페스트/소스 검증과 수집
```

## 소스 제공 (GPL)

릴리스의 `corresponding-source.tar.zst`에 빌드 트리의 대응 소스가, `build-recipe.tar.zst`에 레시피 사본이 포함됩니다.

## 라이선스

[LICENSE](LICENSE)를 따릅니다. OpenWrt 및 포함 패키지의 라이선스는 각 상위 프로젝트를 따릅니다.
