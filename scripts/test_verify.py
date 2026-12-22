import io
import json
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from collect import existing_source_files, flatten_checksums
from prepare import replace_assignment
from verify import CVE_INET_OPT_UAF, CVE_NOISYTCP, KERNEL_CVES_VERIFIED, expected_series, verify_config, verify_kernel, verify_manifest, verify_manifest_versions, verify_metadata, verify_series, verify_shadow, verify_sysupgrade

ROOT = Path(__file__).resolve().parents[1]


class BuildValidationTests(unittest.TestCase):
    def test_seed_configuration(self):
        verify_config((ROOT / 'config/t5004.config').read_text())

    def test_awg_must_not_be_in_firmware(self):
        text = (ROOT / 'config/t5004.config').read_text().replace('CONFIG_PACKAGE_kmod-amneziawg=m', 'CONFIG_PACKAGE_kmod-amneziawg=y')
        with self.assertRaises(ValueError):
            verify_config(text)

    def test_second_device_is_rejected(self):
        text = (ROOT / 'config/t5004.config').read_text() + 'CONFIG_TARGET_ramips_mt7621_DEVICE_other=y\n'
        with self.assertRaises(ValueError):
            verify_config(text)

    def test_manifest_requires_wireguard(self):
        with self.assertRaises(ValueError):
            verify_manifest('base-files - 1\n')

    def test_manifest_excludes_optional_packages(self):
        with self.assertRaises(ValueError):
            verify_manifest('dropbear - 1\nopenssh-sftp-server - 1\nkmod-wireguard - 1\nwireguard-tools - 1\namneziawg-tools - 1\n')

    def test_manifest_rejects_openssh_server(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected OpenSSH packages'):
            verify_manifest('dropbear - 1\nopenssh-sftp-server - 1\nopenssh-server - 1\nkmod-wireguard - 1\nwireguard-tools - 1\nuboot-envtools - 1\n')

    def test_manifest_requires_uboot_envtools(self):
        with self.assertRaisesRegex(ValueError, 'U-Boot envtools is missing'):
            verify_manifest('dropbear - 1\nopenssh-sftp-server - 1\nkmod-wireguard - 1\nwireguard-tools - 1\n')

    def test_valid_manifest(self):
        verify_manifest('dropbear - 1\nopenssh-sftp-server - 1\nkmod-wireguard - 1\nwireguard-tools - 1\nuboot-envtools - 1\nbase-files - 1\n')

    def test_required_manifest_versions(self):
        versions = verify_manifest_versions('dnsmasq - 2.93-r6\ndropbear - 2026.95-r2\nkernel - 6.12.122\n')
        self.assertEqual(versions['dnsmasq'], '2.93-r6')
        self.assertEqual(versions['dropbear'], '2026.95-r2')

    def test_stale_security_versions_are_rejected(self):
        for manifest in [
            'dnsmasq - 2.93-r2\ndropbear - 2026.95-r2\n',
            'dnsmasq - 2.93-r6\ndropbear - 2026.94-r1\n',
            'dnsmasq - 2.93-r4\ndropbear - 2025.89-r3\n',
        ]:
            with self.subTest(manifest=manifest), self.assertRaisesRegex(ValueError, 'must be'):
                verify_manifest_versions(manifest)

    def test_config_rejects_openssh_server(self):
        text = (ROOT / 'config/t5004.config').read_text().replace(
            '# CONFIG_PACKAGE_openssh-server is not set', 'CONFIG_PACKAGE_openssh-server=y')
        with self.assertRaisesRegex(ValueError, 'Only openssh-sftp-server'):
            verify_config(text)

    def test_official_account_lock_markers(self):
        verify_shadow('root:::0:99999:7:::\ndaemon:*:0:0:99999:7:::\nservice:x:0:0:99999:7:::\nlocked:!:0:0:99999:7:::\n')

    def test_password_hashes_are_rejected(self):
        for password in ['$6$example$hash', '!$6$example$hash', 'ab12345678901']:
            with self.subTest(password=password), self.assertRaises(ValueError):
                verify_shadow(f'root:{password}:0:0:99999:7:::\n')

    def test_recipe_version_replacement(self):
        self.assertEqual(replace_assignment('PKG_VERSION:=old\n', 'PKG_VERSION', 'new'), 'PKG_VERSION:=new\n')

    def test_recipe_changes_fail_closed(self):
        with self.assertRaises(ValueError):
            replace_assignment('OTHER:=old\n', 'PKG_VERSION', 'new')

    def test_declared_series_matches_branch(self):
        lock = json.loads((ROOT / 'config/sources.json').read_text())
        self.assertEqual(lock['openwrt']['branch'], f'openwrt-{expected_series()}')

    def test_series_accepts_snapshot_and_point_release(self):
        for version in ['25.12', '25.12-SNAPSHOT', '25.12.7']:
            with self.subTest(version=version):
                verify_series({'version': {'version': version}}, '25.12')

    def test_series_mismatch_is_rejected(self):
        for version in ['26.04-SNAPSHOT', '24.10.5', '']:
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, 'does not match declared series'):
                verify_series({'version': {'version': version}}, '25.12')


class ChecksumTests(unittest.TestCase):
    def test_release_checksums_use_flat_asset_names(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'SHA256SUMS').write_text('abc  firmware/image.bin\ndef  optional-packages/pkg.apk\n')
            flatten_checksums(root)
            self.assertEqual((root / 'SHA256SUMS').read_text(), 'abc  image.bin\ndef  pkg.apk\n')

    def test_missing_tracked_files_are_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'present').write_text('x')
            (root / 'link').symlink_to('present')
            files = existing_source_files(root, b'present\0missing\0link\0')
            self.assertEqual(files, [b'present', b'link'])

    def test_duplicate_release_asset_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'SHA256SUMS').write_text('abc  firmware/image.bin\ndef  other/image.bin\n')
            with self.assertRaisesRegex(ValueError, 'must be unique'):
                flatten_checksums(root)


class KernelValidationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.kernel = self.work / 'build_dir/target-mipsel/linux-ramips_mt7621/linux-6.12.122'
        (self.kernel / 'net/ipv4').mkdir(parents=True)
        (self.kernel / 'net/ipv6').mkdir(parents=True)
        (self.kernel / 'include/generated').mkdir(parents=True)
        (self.kernel / 'net/ipv4/af_inet.c').write_text('kfree_rcu(rcu_dereference_protected(inet->inet_opt, 1), rcu);\n')
        (self.kernel / 'net/ipv4/tcp_ipv4.c').write_text('kfree_rcu(rcu_dereference_protected(inet_rsk(req)->ireq_opt, 1), rcu);\n')
        patched = {
            'net/ipv4/inet_hashtables.c': 'hlist_nulls_unhashed_lockless(&sk->sk_nulls_node)\n',
            'net/ipv6/inet6_hashtables.c': 'hlist_nulls_unhashed_lockless(&sk->sk_nulls_node)\n',
            'net/ipv4/inet_connection_sock.c': (
                '/* The timer was not armed, drop its reference here. */\n'
                'reqsk_put(nreq);\nno_ownership:\n'
                'reqsk_migrate_reset(nreq);\nreqsk_queue_removed(queue, nreq);\n'
                '/* Drop the temporary reference and the one reserved for ehash. */\n'
                'reqsk_put(nreq);\nreqsk_put(nreq);\n'
                '__NET_INC_STATS(sock_net(sk), LINUX_MIB_TCPMIGRATEREQFAILURE);\n'
                'reqsk_migrate_reset(nreq);\nreqsk_put(nreq);\n'
                '__NET_INC_STATS(sock_net(nsk), LINUX_MIB_TCPMIGRATEREQFAILURE);\n'
                'reqsk_migrate_reset(nreq);\nreqsk_put(nreq);\n'
            ),
            'net/ipv4/syncookies.c': (
                'bh_unlock_sock(child);\nsock_put(child);\nreqsk_put(req);\nreturn NULL;\n'
            ),
            'net/ipv4/tcp_input.c': (
                '/* tcp_disconnect() already dropped one reqsk ref. */\nreqsk_put(req);\ngoto drop;\n'
            ),
        }
        for filename, content in patched.items():
            (self.kernel / filename).write_text(content)
        (self.kernel / 'include/generated/utsrelease.h').write_text('#define UTS_RELEASE "6.12.122"\n')

    def test_patched_kernel(self):
        self.assertEqual(verify_kernel(self.work), self.kernel)

    def test_both_security_corrections_are_required(self):
        for filename in ['af_inet.c', 'tcp_ipv4.c']:
            with self.subTest(filename=filename):
                source = self.kernel / 'net/ipv4' / filename
                original = source.read_text()
                source.write_text(original.replace('kfree_rcu', 'kfree'))
                with self.assertRaisesRegex(ValueError, 'correction missing'):
                    verify_kernel(self.work)
                source.write_text(original)

    def test_noisytcp_guards_are_required(self):
        for filename in ['net/ipv4/inet_hashtables.c', 'net/ipv6/inet6_hashtables.c']:
            with self.subTest(filename=filename):
                source = self.kernel / filename
                original = source.read_text()
                source.write_text(original.replace('hlist_nulls_unhashed_lockless', 'hlist_nulls_is_empty'))
                with self.assertRaisesRegex(ValueError, 'CVE-2026-99288 correction missing'):
                    verify_kernel(self.work)
                source.write_text(original)

    def test_noisytcp_request_reference_corrections_are_required(self):
        requirements = [
            ('net/ipv4/inet_connection_sock.c', '/* The timer was not armed, drop its reference here. */'),
            ('net/ipv4/inet_connection_sock.c', '/* Drop the temporary reference and the one reserved for ehash. */'),
            ('net/ipv4/inet_connection_sock.c', '__NET_INC_STATS(sock_net(sk), LINUX_MIB_TCPMIGRATEREQFAILURE);'),
            ('net/ipv4/inet_connection_sock.c', '__NET_INC_STATS(sock_net(nsk), LINUX_MIB_TCPMIGRATEREQFAILURE);'),
            ('net/ipv4/syncookies.c', 'bh_unlock_sock(child);'),
            ('net/ipv4/tcp_input.c', '/* tcp_disconnect() already dropped one reqsk ref. */'),
        ]
        for filename, marker in requirements:
            with self.subTest(filename=filename, marker=marker):
                source = self.kernel / filename
                original = source.read_text()
                source.write_text(original.replace(marker, '/* correction removed */'))
                with self.assertRaisesRegex(ValueError, 'CVE-2026-99288 correction missing'):
                    verify_kernel(self.work)
                source.write_text(original)

    def test_compiled_release_must_match(self):
        (self.kernel / 'include/generated/utsrelease.h').write_text('#define UTS_RELEASE "6.12.117"\n')
        with self.assertRaisesRegex(ValueError, 'Compiled kernel release'):
            verify_kernel(self.work)

    def test_kernel_cve_errors_name_exported_cves(self):
        source = self.kernel / 'net/ipv4/af_inet.c'
        original = source.read_text()
        source.write_text(original.replace('kfree_rcu', 'kfree'))
        with self.assertRaises(ValueError) as caught:
            verify_kernel(self.work)
        self.assertTrue(any(cve in str(caught.exception) for cve in KERNEL_CVES_VERIFIED))
        source.write_text(original)

    def test_exported_cve_list_matches_constants(self):
        self.assertEqual(KERNEL_CVES_VERIFIED, (CVE_INET_OPT_UAF, CVE_NOISYTCP))

    def test_ambiguous_kernel_tree_is_rejected(self):
        (self.work / 'build_dir/target-other/linux-ramips_mt7621/linux-6.12.122').mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            verify_kernel(self.work)


class ImageValidationTests(unittest.TestCase):
    @unittest.skipUnless(all(shutil.which(tool) for tool in ['fakeroot', 'mksquashfs', 'unsquashfs']), 'SquashFS host tools unavailable')
    def test_unprivileged_device_node_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source'
            (source / 'dev').mkdir(parents=True)
            (source / 'payload').write_text('verified')
            image = root / 'root.squashfs'
            command = 'mknod "$1/dev/console" c 5 1 && mksquashfs "$1" "$2" -noappend -no-progress -processors 1'
            subprocess.run(['fakeroot', 'sh', '-c', command, 'sh', str(source), str(image)], check=True, stdout=subprocess.DEVNULL)
            output = root / 'unpacked'
            subprocess.run(['fakeroot', 'unsquashfs', '-no-progress', '-d', str(output), str(image)], check=True, stdout=subprocess.DEVNULL)
            self.assertEqual((output / 'payload').read_text(), 'verified')
            self.assertTrue((output / 'dev/console').exists())

    def test_dsa_metadata(self):
        verify_metadata({'compat_version': '1.1', 'new_supported_devices': ['iptime,t5004'],
                         'supported_devices': ['Image version mismatch'], 'version': {'target': 'ramips/mt7621'}})

    def test_wrong_metadata(self):
        with self.assertRaises(ValueError):
            verify_metadata({'compat_version': '1.0', 'supported_devices': ['iptime,t5004']})
        with self.assertRaises(ValueError):
            verify_metadata({'compat_version': '1.1', 'new_supported_devices': ['other,device']})

    def test_sysupgrade_members(self):
        cases = [
            ('valid', b'BOARD=iptime_t5004\n', b'\x27\x05\x19\x56data', b'hsqsdata', False, True),
            ('wrong board', b'BOARD=other\n', b'\x27\x05\x19\x56data', b'hsqsdata', False, False),
            ('wrong header', b'BOARD=iptime_t5004\n', b'not uImage', b'hsqsdata', False, False),
            ('empty root', b'BOARD=iptime_t5004\n', b'\x27\x05\x19\x56data', b'', False, False),
            ('symlink root', b'BOARD=iptime_t5004\n', b'\x27\x05\x19\x56data', b'hsqsdata', True, False),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'image.bin'
            for name, control, kernel, root, link, valid in cases:
                with self.subTest(name=name):
                    with tarfile.open(path, 'w') as image:
                        for member, data in [('CONTROL', control), ('kernel', kernel), ('root', root)]:
                            info = tarfile.TarInfo(f'sysupgrade-iptime_t5004/{member}')
                            if link and member == 'root':
                                info.type = tarfile.SYMTYPE
                                info.linkname = 'kernel'
                                image.addfile(info)
                            else:
                                info.size = len(data)
                                image.addfile(info, io.BytesIO(data))
                    if valid:
                        verify_sysupgrade(path)
                    else:
                        with self.assertRaises(ValueError):
                            verify_sysupgrade(path)


if __name__ == '__main__':
    unittest.main()
