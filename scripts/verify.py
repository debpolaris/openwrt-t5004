import hashlib
import json
import os
import re
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def expected_kernel():
    lock = json.loads((ROOT / 'config/sources.json').read_text())
    return lock['openwrt']['kernel']


def expected_series():
    lock = json.loads((ROOT / 'config/sources.json').read_text())
    return lock['openwrt']['series']


REQUIRED_MANIFEST_VERSIONS = {
    'dnsmasq': '2.93-r6',
    'dropbear': '2026.95-r2',
}

REQUIRED_CONFIG = {
    'CONFIG_TARGET_ramips': 'y',
    'CONFIG_TARGET_ramips_mt7621': 'y',
    'CONFIG_TARGET_ramips_mt7621_DEVICE_iptime_t5004': 'y',
    'CONFIG_PACKAGE_dnsmasq': 'y',
    'CONFIG_PACKAGE_dropbear': 'y',
    'CONFIG_PACKAGE_openssh-sftp-server': 'y',
    'CONFIG_PACKAGE_wireguard-tools': 'y',
    'CONFIG_PACKAGE_kmod-wireguard': 'y',
    'CONFIG_PACKAGE_kmod-amneziawg': 'm',
    'CONFIG_PACKAGE_amneziawg-tools': 'm',
    'CONFIG_PACKAGE_uboot-envtools': 'y',
    'CONFIG_PACKAGE_luci': 'y',
    'CONFIG_PACKAGE_microsocks': 'n',
    'CONFIG_PACKAGE_luci-proto-amneziawg': 'n',
    'CONFIG_PACKAGE_openssh-server': 'n',
    'CONFIG_PACKAGE_openssh-server-pam': 'n',
}

FORBIDDEN_CONFIG = {
    'CONFIG_PACKAGE_openssh-server': 'y',
    'CONFIG_PACKAGE_openssh-server-pam': 'y',
    'CONFIG_PACKAGE_microsocks': 'y',
    'CONFIG_PACKAGE_luci-proto-amneziawg': 'y',
}


def verify_config(text):
    values = {}
    for line in text.splitlines():
        match = re.fullmatch(r'(CONFIG_[A-Za-z0-9_]+)=(.*)', line.strip())
        if match:
            values[match.group(1)] = match.group(2)
    for key, value in REQUIRED_CONFIG.items():
        if values.get(key) != value:
            raise ValueError(f'Expected {key}={value}, got {values.get(key, "unset")}')
    for key, value in FORBIDDEN_CONFIG.items():
        if values.get(key) == value:
            raise ValueError(f'Forbidden build setting: {key}={value}')


def verify_manifest(text):
    packages = {}
    for line in text.splitlines():
        match = re.match(r'^([A-Za-z0-9][A-Za-z0-9._+-]*) - (\S+)$', line.strip())
        if match:
            packages[match.group(1)] = match.group(2)
    for key in ['dnsmasq', 'dropbear', 'openssh-sftp-server', 'kmod-wireguard', 'wireguard-tools', 'uboot-envtools', 'base-files']:
        if key not in packages:
            raise ValueError(f'Missing required package in manifest: {key}')
    for key in ['openssh-server', 'openssh-server-pam', 'microsocks', 'luci-proto-amneziawg', 'kmod-amneziawg', 'amneziawg-tools']:
        if key in packages:
            raise ValueError(f'Package must not be installed in the firmware image: {key}')
    return packages


def verify_manifest_versions(text):
    versions = {}
    for line in text.splitlines():
        match = re.match(r'^([A-Za-z0-9][A-Za-z0-9._+-]*) - (\S+)$', line.strip())
        if match:
            versions[match.group(1)] = match.group(2)
    for package, required in REQUIRED_MANIFEST_VERSIONS.items():
        actual = versions.get(package)
        if actual != required:
            raise ValueError(f'{package} must be {required} for the security fixes, got {actual}')
    return versions


def verify_shadow(text):
    for line in text.splitlines():
        fields = line.split(':')
        if len(fields) > 1 and fields[0] == 'root':
            if fields[1] not in ('*', '!', '!!'):
                raise ValueError('Root must not carry a usable password hash')


def verify_metadata(metadata):
    if str(metadata.get('compat_version')) != '1.1':
        raise ValueError(f"Unexpected compat_version: {metadata.get('compat_version')}")
    supported = metadata.get('supported_devices') or metadata.get('metadata', {}).get('supported_devices')
    if supported and 'iptime,t5004' not in supported:
        raise ValueError(f'Unexpected supported devices: {supported}')
    return metadata


def verify_series(metadata, series):
    version = str(metadata.get('version') or metadata.get('distversion') or '')
    if version and series not in version:
        raise ValueError(f'Image version {version} does not match the declared series {series}')
    return version


def verify_sysupgrade(path):
    prefix = 'sysupgrade-iptime_t5004/'
    with tarfile.open(path) as image:
        members = image.getmembers()
        required = {}
        for name in ['CONTROL', 'kernel', 'root']:
            matches = [item for item in members if item.name == prefix + name]
            if len(matches) != 1 or not matches[0].isfile() or matches[0].size == 0:
                raise ValueError(f'Invalid sysupgrade member: {name}')
            required[name] = matches[0]
        if image.extractfile(required['CONTROL']).read().strip() != b'BOARD=iptime_t5004':
            raise ValueError('Unexpected sysupgrade board')
        if required['kernel'].size > 4 * 1024 * 1024:
            raise ValueError('Kernel exceeds the T5004 4 MiB partition')
        if image.extractfile(required['kernel']).read(4) != b'\x27\x05\x19\x56':
            raise ValueError('Expected a uImage kernel')
        if image.extractfile(required['root']).read(4) != b'hsqs':
            raise ValueError('Expected a SquashFS root filesystem')


def verify_kernel(work):
    kernel_version = expected_kernel()
    candidates = list(work.glob(f'build_dir/target-*/linux-ramips_mt7621/linux-{kernel_version}'))
    if len(candidates) != 1:
        raise ValueError(f'Expected exactly one prepared Linux {kernel_version} tree')
    kernel = candidates[0]
    for filename, expression in [
        ('net/ipv4/af_inet.c', 'kfree_rcu(rcu_dereference_protected(inet->inet_opt, 1), rcu);'),
        ('net/ipv4/tcp_ipv4.c', 'kfree_rcu(rcu_dereference_protected(inet_rsk(req)->ireq_opt, 1), rcu);'),
        ('net/ipv4/inet_hashtables.c', 'hlist_nulls_unhashed_lockless(&sk->sk_nulls_node)'),
        ('net/ipv6/inet6_hashtables.c', 'hlist_nulls_unhashed_lockless(&sk->sk_nulls_node)'),
        ('net/ipv4/inet_connection_sock.c', '/* The timer was not armed, drop its reference here. */'),
        ('net/ipv4/inet_connection_sock.c', '/* Drop the temporary reference and the one reserved for ehash. */'),
        ('net/ipv4/inet_connection_sock.c', '__NET_INC_STATS(sock_net(sk), LINUX_MIB_TCPMIGRATEREQFAILURE);'),
        ('net/ipv4/inet_connection_sock.c', '__NET_INC_STATS(sock_net(nsk), LINUX_MIB_TCPMIGRATEREQFAILURE);'),
        ('net/ipv4/syncookies.c', 'bh_unlock_sock(child);'),
        ('net/ipv4/tcp_input.c', '/* tcp_disconnect() already dropped one reqsk ref. */'),
    ]:
        source = kernel / filename
        if not source.is_file() or expression not in source.read_text():
            raise ValueError(f'CVE-2026-99288 correction missing in {filename}: {expression}')
    uts = kernel / 'include/generated/utsrelease.h'
    if not uts.is_file() or f'UTS_RELEASE "{kernel_version}"' not in uts.read_text():
        raise ValueError(f'Compiled kernel release does not match the pinned version {kernel_version}')
    return kernel


def main():
    work = Path(os.environ['OPENWRT_DIR']).resolve()
    config = (work / '.config').read_text()
    verify_config(config)
    verify_kernel(work)
    print('Verified build configuration and kernel sources.')


if __name__ == '__main__':
    main()
