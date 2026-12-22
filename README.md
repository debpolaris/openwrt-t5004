# openwrt-t5004

ipTIME T5004 전용 커스텀 OpenWrt 빌드 레시피와 펌웨어 릴리스입니다. 이 저장소에는 **빌드 레시피만** 들어 있고, 완성된 이미지는 [Releases](https://github.com/debpolaris/openwrt-t5004/releases)에 있습니다.

**받는 사람용 요약**: Releases에서 `*-squashfs-sysupgrade.bin`과 `SHA256SUMS`를 같은 폴더에 내려받아 `sha256sum -c --ignore-missing SHA256SUMS`로 확인한 뒤, **현장에서 LAN으로 접속해** `sysupgrade -n`으로 설치하십시오. `SHA256SUMS`는 Release에 평면으로 올라간 자산 파일명을 기준으로 하며, 내려받은 파일만 검증합니다. 원격 플래시는 지원하지 않는 시나리오입니다(아래 이유). 설치 후 구성은 이 저장소 밖에서 합니다.

## 왜 공식 OpenWrt 대신 커스텀 빌드인가

- **커널 보안 패치**: 이 빌드는 **Linux 6.12.122**이며 CVE-2026-98432와 CVE-2026-99288(NoisyTCP) 수정을 빌드 시 소스 수준에서 검증합니다.
- **DNS/SSH 보안 패치**: OpenWrt 업스트림(`v25.12.7`)만 사용해 dnsmasq `2.93-r6`(CVE-2026-93006/93007/93008/93009/93011·CNVD-C-2026-590208, DNSSecurity 계열 CVE-2026-149676/4891/133730)과 Dropbear `2026.95-r2`(CVE-2026-146431)를 얻습니다. 패키지 오버레이는 2026-12-22에 폐지했습니다.
- **재현 가능성**: `config/sources.json`이 시리즈(`series`)·브랜치(`branch`)·커밋·커널 버전과 4개 피드, AWG 소스를 고정합니다. 같은 레시피 → 같은 이미지. 시리즈 표기는 태그·릴리스 제목·노트에 자동으로 반영됩니다.
- **AmneziaWG 선택 제공**: 공식 저장소에 없는 AWG 커널 모듈/도구를 이 커널과 일치하는 버전으로 빌드해 **선택 패키지**로 동봉합니다. 기본 이미지에는 설치하지 않습니다.
- **SSH**: 기본 SSH는 Dropbear입니다. `openssh-sftp-server`는 펌웨어에 포함합니다. `openssh-server`와 `openssh-server-pam`은 포함하지 않으며, 빌드 검증이 이 패키지를 거부합니다.
- **복원 스크립트 전제 패키지**: 현장 복원 스크립트가 `dropbear`, `openssh-sftp-server`, `kmod-wireguard`, `wireguard-tools`, `uboot-envtools`(`fw_printenv`)를 전제로 합니다. 특히 `uboot-envtools`는 U-Boot `ethaddr`를 읽는 데 필요합니다.
- **불필요한 서비스 제외**: `microsocks`와 `luci-proto-amneziawg`는 빌드 설정에서 명시적으로 제외합니다.
- **자격증명 비 embed**: 이미지에 SSH 키·비밀번호 해시·개인키가 없음을 빌드 시 검사합니다.

## 현재 릴리스

**내려받을 수 있는 최신 릴리스**: [`v25.12-k6.12.122-9b2171e9c493-2df8a728d443`](https://github.com/debpolaris/openwrt-t5004/releases/tag/v25.12-k6.12.122-9b2171e9c493-2df8a728d443) (prerelease)

- OpenWrt **25.12.7**, revision `custom-9b2171e9c493`, target `ramips/mt7621`, device `iptime,t5004`
- Linux **6.12.122**, dnsmasq `2.93-r6`, Dropbear `2026.95-r2`. **패키지 오버레이 없이** 업스트림 핀만으로 얻은 버전입니다(`verification.json`의 `package_overlay_applied false`). 설치 패키지 130개, `openssh-sftp-server`와 WireGuard 포함, AWG는 선택 모듈
- 커널 CVE-2026-98432·CVE-2026-99288(NoisyTCP) 수정을 빌드 시 소스 수준에서 검증했습니다. dnsmasq 쪽은 CVE-2026-93006/93007/93008/93009/93011·CNVD-C-2026-590208과 DNSSecurity 계열 CVE-2026-149676/4891/133730, Dropbear 쪽은 CVE-2026-146431입니다.
- sysupgrade 이미지의 커널 멤버 3,445,723 bytes로 4 MiB 커널 파티션 대비 여유가 748,581 bytes(약 17.9%)입니다. 직전 6.12.118 이미지보다 7,301 bytes 늘었습니다.
- **실기기 부팅·네트워크 테스트는 하지 않았습니다**(`runtime_tested false`). prerelease로 유지하는 이유입니다.
- 이전 `v25.12-k6.12.118-1ae48a30b49e-e744153ea27f`는 구 핀(`1ae48a30b49e` = 25.12-SNAPSHOT, Linux 6.12.118)과 폐지 전 패키지 오버레이로 만든 산출물이므로 이 태그로 대체했습니다. 같은 구 핀에서 레시피 커밋만 달라진 `v25.12-k6.12.118-1ae48a30b49e-b705b232583b`은 중복 산출물입니다.
- 알려진 제한: VLAN-aware bridge STP 사용 전 [OpenWrt issue 25457](https://github.com/openwrt/openwrt/issues/25457) 검토.

## 설치

```sh
# 현장에서 LAN 접속 후, 설정 전부 삭제하고 설치
sysupgrade -n /tmp/openwrt-ramips-mt7621-iptime_t5004-squashfs-sysupgrade.bin
```

- **원격 플래시 금지 사유**: 이미지에는 openssh-server가 없고 기본 dropbear는 자격증명이 없습니다. 접속이 끊기면 원격으로 복구할 수단이 없습니다. T5004에는 원격 콘솔이 없습니다.
- 설정 유지 업그레이드를 하더라도 `/root/.ssh/authorized_keys`와 `/root`의 스크립트는 기본 보존 대상이 아닙니다. `/etc/sysupgrade.conf`에 보존 목록을 명시하십시오.
- `*-initramfs-kernel.bin`은 플래시 없이 RAM으로 부팅해 테스트/복구할 때 씁니다.
- 커널 파티션 여유: 현재 릴리스 `v25.12-k6.12.122-…` 이미지에서 커널 멤버 3,445,723 bytes(약 3.29 MiB)로 T5004의 4 MiB 커널 파티션 이내임을 확인했습니다. 빌드마다 `scripts/verify.py`의 `verify_sysupgrade()`가 4 MiB 초과를 거부하므로, 범프 후 여유가 줄었으면 새 릴리스 값으로 판단합니다.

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

기준 릴리스는 `v25.12-k6.12.122-9b2171e9c493-2df8a728d443`(Actions run `51013391552`, attempt 1)이고, 아래 두 문단을 구분해 적습니다. 게이트를 통과시킨 검사의 출처는 `scripts/verify.py`와 `scripts/collect.py`이며 매 빌드마다 다시 수행됩니다.

**CI가 게이트한 것** — 위 run의 빌드·검증 스텝이 전부 success였고, 아래 검사들은 실패하면 예외로 빌드가 멈추는 구조입니다:

- `profiles.json`의 `sha256`과 실제 이미지 해시 일치, sysupgrade 이미지 1개만 존재, 이미지 경로·기기명 검증
- sysupgrade 구조(`CONTROL`/uImage/SquashFS)와 커널 멤버 4 MiB 이내 검증
- `fwtool` 메타데이터의 `compat_version 1.1`, 지원 기기 `iptime,t5004`, target 일치와 시리즈(`25.12`) 일치
- 매니페스트 강제 버전: `dnsmasq 2.93-r6`, `dropbear 2026.95-r2`, `kernel 6.12.122~cad6721f161c4354b717bb92871f5b7d-r1`, `uhttpd 2026.11.05~93b05e0b-r3`, `busybox 1.37.0-r8`, `procd 2026.03.13~58eb263d-r2`
- 매니페스트 존재·부재: `uboot-envtools`·`openssh-sftp-server`·`kmod-wireguard` 존재, OpenSSH 서버·AWG·`microsocks` 부재
- 커널 소스에서 CVE-2026-98432·CVE-2026-99288 수정 패턴 확인, 컴파일된 `UTS_RELEASE` = 6.12.122
- 루트파일스터리에서 dropbear·ssh 호스트키, `root/.ssh`, `authorized_keys`, `PRIVATE KEY-----` 문자열, sshd 아티팩트 부재 / `etc/apk/keys` 공개키 존재
- 실제 이미지 페이로드: `usr/bin/wg`·`wireguard.ko`·`usr/sbin/dropbear`·sftp 서버와 호환 심볼릭 링크 존재, AWG는 미설치
- 선택 패키지 설치 시뮬레이션(`apk add --simulate`, `optional_install_simulation_passed true`)과 대응 소스 아카이브(`linux-6.12.122`, AWG) 존재

**이번 검토에서 릴리스 자산에서 직접 실측한 것**:

- 자산 20개, `SHA256SUMS` 19행
- `verification.json`: `openwrt_series 25.12`, `openwrt_version 25.12.7`, `kernel 6.12.122`, `package_overlay_applied false`, `installed_package_count 130`, `runtime_tested false`, `kernel_cves_verified` = CVE-2026-98432·CVE-2026-99288
- 크기: sysupgrade 6,728,223 bytes, initramfs 6,585,571 bytes, 커널 멤버 3,445,723 bytes, `matching-packages.tar.zst` 4,216,647 bytes, `corresponding-source.tar.zst` 561,657,189 bytes
- 릴리스 노트의 버전·CVE·패키지 수·오버레이 문구가 `verification.json` 값과 일치(커넥터 제약 섹션의 파생 노트 동작 확인)
- 레시피 단위 테스트 33개 통과(`python3 -m unittest discover -s scripts -p 'test_*.py'`)

**확인하지 않은 것**: 실기기 부팅, 무선·유선 네트워크 동작, WireGuard 실터널, 장기 안정성. `SHA256SUMS`는 행 수와 자산 파일명 구성만 맞봤을 뿐 **해시를 다시 계산해 대조하지 않았습니다** — 내려받는 사람이 `sha256sum -c --ignore-missing SHA256SUMS`로 확인하십시오. 실패한 run `51007917231`의 로그는 커넥터에 Actions 로그 권한이 없어 확인하지 못했습니다(해당 태그의 릴리스는 만들어지지 않았습니다).

## 커널 보안 업데이트

로컬 빌드는 사용하지 않습니다. 빌드와 릴리스는 GitHub Actions만 사용합니다.

1. `config/sources.json`의 `openwrt.commit`을 보안 패치가 들어 있는 해당 시리즈 브랜치(`openwrt.branch`) 커밋으로 바꿉니다. 시리즈가 바뀌는 경우는 아래 "시리즈 전환"을 따릅니다.
2. 같은 파일의 `openwrt.kernel`을 그 커널 버전으로 바꿉니다. `scripts/prepare.py`, `scripts/verify.py`, `scripts/collect.py`는 이 값을 읽어 소스와 컴파일 결과가 일치하는지 확인합니다.
3. Actions에서 `Build T5004 firmware`를 `workflow_dispatch`로 실행합니다. 성공하면 prerelease가 만들어집니다.

CVE 수정 여부를 보는 소스 패턴은 `scripts/verify.py`에 있습니다. 새 커널에서 그 패턴이 바뀌면 검사도 같이 고칩니다.

## dnsmasq / Dropbear 보안 업데이트

두 패키지는 **업스트림 핀만으로** 관리합니다. `config/sources.json`의 `openwrt.commit`에 필요한 보안 수정이 들어간 커밋을 고정하면 되고, 현재 `config/`에는 패키지 오버레이가 없습니다. `scripts/verify.py`는 빌드된 매니페스트에서 `dnsmasq 2.93-r6`과 `dropbear 2026.95-r2`를 확인합니다. 확인 버전을 바꾸는 것은 게이트 3(사람 승인) 대상입니다. 업스트림이 아직 수정을 제공하지 않아 오버레이가 다시 필요해지면 아래 수명주기 판정을 따릅니다.

## 패키지 오버레이 수명주기 (현재 오버레이 없음)

`config/dropbear/`는 **업스트림이 아직 제공하지 않는 보안 수정을 선행 적용하기 위한 임시 장치**였습니다. 2026-12-22 월간 보안 검토에서 요건이 사라져 **폐지**했고, 이제 dnsmasq·Dropbear 보안 수정은 전부 OpenWrt 업스트림 핀(`9b2171e9c493` = `v25.12.7`)에서 얻습니다.

폐지 근거(실측 대조):

- 업스트림이 오버레이가 요구한 `2026.94-r1`보다 높은 `dropbear 2026.95-r2`를 제공(`d8db73c`)하고, CVE-2026-146431(ECDSA 서명 타이밍, NVD 8.7)이 그 수정으로 해결됩니다.
- 업스트림 `package/network/services/dropbear/patches/`와 오버레이 `patches/`의 파일명이 **8/8 일치**, 오버레이에만 있는 패치 **0개**.
- 내용까지 달랐던 4개 패치는 전부 업스트림 `6a86e76`(root 인증 검사 강화)에 반영된 것이어서, 폐지 시 유실되는 보안 동작이 없습니다.
- 오버레이에만 있던 Kconfig 항목 2개의 기본값은 Dropbear 2026.95의 `src/default_options.h`와 동일했습니다(`MAX_PUBKEY_QUERIES` 15, `DEFAULT_MAX_DURATION` 0). 릴리스 `build.config`도 같은 값을 담고 있고, `DROPBEAR_ECDSA`는 2026.95에서 `default y if !SMALL_FLASH`라 켜진 상태라 안전합니다.

원칙은 그대로 유효합니다. 오버레이가 존재하는 상태에서는 매 빌드마다 존속 필요성을 재평가합니다:

| 상황 | 조치 |
| --- | --- |
| 새 핀의 업스트림 버전이 오버레이 버전 이상이고 필요한 수정을 모두 포함 | **폐지 후보** — 게이트 2에서 사람 승인 후 제거 |
| 업스트림이 아직 해당 수정을 미포함 | **유지** — 필요 시 오버레이를 새 버전으로 갱신 |
| 오버레이에 업스트림에 없는 패치가 존재 | **유지** — 해당 패치 유실 여부를 확인한 뒤 결정 |

폐지 전 필수 증거: 업스트림 `package/network/services/dropbear/Makefile`의 `PKG_VERSION`/`PKG_RELEASE`와 `patches/` 목록을 오버레이와 대조하여, **오버레이에만 있는 패치가 없음**을 확인합니다. 버전 번호만 비교하고 폐지하지 않습니다.

신설·폐지할 때 한 커밋으로 함께 가야 하는 것(2026-12-22 폐지에서 실제 변경한 항목):

1. `config/dropbear/` 삭제 (신설이면 추가)
2. `scripts/prepare.py`의 `apply_dropbear_overlay()` 함수와 호출 — 오버레이를 없애면 호출도 같이 제거합니다(호출은 무조건 실행되며 디렉터리가 없으면 예외를 던집니다)
3. `scripts/verify.py`의 `REQUIRED_MANIFEST_VERSIONS`를 업스트림 버전으로 갱신
4. `scripts/test_verify.py`의 `test_dropbear_overlay_replaces_package` 제거 또는 갱신
5. `config/sources.json`의 `openwrt.commit`을 해당 업스트림 버전이 포함된 커밋으로 범프
6. `.github/workflows/build.yml`의 push 트리거 경로 목록과 릴리스 노트 문구
7. 이 문서 갱신

신설도 같은 절차를 따르며, **사람 승인 없이(게이트 2) 오버레이를 신설하지 않습니다.**

2026-12-22 폐지 커밋에서는 위 6항을 반영하지 못했습니다. 리뷰 에이전트는 `.github/workflows/build.yml`을 고칠 수 없어서 push 트리거의 `config/dropbear/**` 경로와 릴리스 노트 문구가 그대로 남아 있습니다. 지금은 그 경로에 해당하는 디렉터리가 없어 빌드 동작에는 영향이 없고, 사람이 후속으로 정리할 항목입니다.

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
6. **패키지 오버레이**: 현재 `config/`에 오버레이가 없습니다(2026-12-22 폐지). 새 시리즈에서 업스트림만으로 필요한 보안 버전을 얻는지 확인하고, 오버레이를 되살려야 하면 게이트 2 승인을 받습니다.
7. **보안 검사 패턴**: `scripts/verify.py`의 CVE 소스 패턴과 `REQUIRED_MANIFEST_VERSIONS`, `scripts/test_verify.py`를 갱신합니다.
8. **현장 검증**: 시리즈 전환은 설정 마이그레이션 위험이 크므로 실기기 부팅·네트워크 확인 없이 플래시하지 않습니다.

## 빌드 재현

GitHub Actions 워크플로 `Build T5004 firmware`를 `workflow_dispatch`로 실행합니다. hosted runner에서 핀된 소스를 받아 빌드하고, 검증 후 `dist/`를 아티팩트로 올립니다(90일 보존). 성공하면 `v25.12-k<kernel>-<openwrt-commit12>-<recipe-commit12>` 태그의 **prerelease**를 자동 생성하고 펌웨어·선택 패키지·검증 파일·대응 소스를 Release 자산으로 업로드합니다.

```
config/sources.json   # 핀된 커밋/버전
config/t5004.config   # 빌드 설정(대상 기기, WireGuard, AWG=m, 제외 목록)
scripts/prepare.py    # 소스 준비
scripts/build.sh      # 빌드
scripts/verify.py     # 설정/커널 검증
scripts/collect.py    # 이미지/매니페스트/소스 검증과 수집
```

## GitHub MCP 커넥터 제약과 워크플로 변경 절차

Cloud Qoder의 GitHub MCP 커넥터는 Qoder 관리 게이트웨이(`mcp.qoder.com`)를 사용하며 토큰에 `workflow` 스코프가 없습니다. 따라서 **`.github/workflows/**`는 커넥터로 쓸 수 없습니다**(contents API와 git push 모두 거부됩니다). 브랜치 삭제 도구도 없습니다. 스코프는 사용자 설정으로 늘릴 수 없고, PAT 기반 커스텀 커넥터는 정적 헤더/env 때문에 클라우드 동기화 대상이 아닙니다.

**월간 보안 범프는 커넥터만으로 완결됩니다.** 릴리스 노트의 가변 문구는 `scripts/collect.py`가 만드는 `dist/verification.json`에서 파생되므로 `build.yml`을 고칠 필요가 없습니다.

| 노트 문구 | 출처 |
| --- | --- |
| 커널 CVE 목록 | `scripts/verify.py`의 `KERNEL_CVES_VERIFIED` → `kernel_cves_verified` |
| 오버레이 유무 | `config/dropbear/` 존재 여부 → `package_overlay_applied` |
| 시리즈·실제 버전 | `openwrt_series`, `openwrt_version` |
| dnsmasq·Dropbear 버전 | 빌드 매니페스트 → `dnsmasq_version`, `dropbear_version` |
| 태그·릴리스 제목 | `config/sources.json`의 `series` |

CVE 검사를 추가·변경할 때는 `scripts/verify.py`의 상수와 검사 패턴만 고치면 노트가 따라옵니다.

**워크플로 자체를 바꿔야 하는 드문 경우**에는 사용자가 GitHub 웹 UI에서 직접 편집합니다. 에이전트는 편집할 정확한 문자열을 산출해 제시하고 사용자가 붙여넣습니다.

- 워크플로 편집: `https://github.com/debpolaris/openwrt-t5004/edit/main/.github/workflows/build.yml`
- 브랜치 삭제: `https://github.com/debpolaris/openwrt-t5004/branches`

`.github/`는 push 트리거의 `paths`에 없으므로 워크플로만 고치는 커밋은 빌드를 발화시키지 않습니다.

오버레이를 다시 도입할 때는 `config/dropbear/` 디렉터리와 `scripts/prepare.py`의 적용 함수를 **함께** 복원해야 `package_overlay_applied`가 정확해집니다. 디렉터리만 있으면 노트는 오버레이가 적용됐다고 보고하지만 실제로는 적용되지 않습니다.

## 소스 제공 (GPL)

릴리스의 `corresponding-source.tar.zst`에 빌드 트리의 대응 소스가, `build-recipe.tar.zst`에 레시피 사본이 포함됩니다.

## 라이선스

[LICENSE](LICENSE)를 따릅니다. OpenWrt 및 포함 패키지의 라이선스는 각 상위 프로젝트를 따릅니다.
