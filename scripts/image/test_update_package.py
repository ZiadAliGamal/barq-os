#!/usr/bin/env python3
"""python3 scripts/image/test_update_package.py (openssl and zstd have to be there)"""
import hashlib
import io
import json
import os
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import update_package as up  # noqa: E402

NOTES = HERE.parents[1] / 'docs/release-notes.md'
PROPS = '''# a comment
ro.system.build.date.utc=1800000000
ro.system.build.version.incremental=202701152140
ro.system.build.fingerprint=Barq/barq_x86_64/pc_x86_64:17/X/202701152140:userdebug/test-keys
'''
URL = 'https://example.org/v1-20270115-2140/update.tar'


class News(unittest.TestCase):
    def test_the_release_notes_say_what_is_new_in_both_languages(self):
        counts = set()
        for heading in up.NEWS.values():
            news = up.find_news(NOTES.read_text(), heading)
            self.assertTrue(all(line.startswith(('- ', '  ')) for line in news.splitlines()), news)
            counts.add(news.count('\n- '))
        self.assertEqual(len(counts), 1, 'the two languages do not say the same')

    def test_notes_without_news(self):
        self.assertEqual(up.find_news('**Something else:**\n\n- one\n', '**New:**'), '')

    def test_the_newest_version_comes_first(self):
        first = up.make_changelog('20270101-0000', '- one', '')
        self.assertEqual(first, '## Changelog\n\n### 20270101-0000\n\n- one\n')
        second = up.make_changelog('20270102-0000', '- two\n- three', first)
        self.assertEqual(up.read_sections(second), [('20270102-0000', '- two\n- three'), ('20270101-0000', '- one')])

    def test_a_version_that_was_built_again_is_there_once(self):
        first = up.make_changelog('20270101-0000', '- one', '')
        self.assertEqual(up.read_sections(up.make_changelog('20270102-0000', '- one', first)), [('20270102-0000', '- one')])
        self.assertEqual(up.read_sections(up.make_changelog('20270101-0000', '- two', first)), [('20270101-0000', '- two')])

    def test_a_changelog_does_not_grow_for_ever(self):
        text = ''
        for day in range(10, 40):
            text = up.make_changelog(f'202701{day}-0000', f'- {day}', text)
        self.assertEqual(len(up.read_sections(text)), up.KEPT)


class Package(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.at = Path(folder.name)
        (self.at / 'barq').mkdir()
        for name in ('kernel', 'initrd.img', *up.LOADERS):
            (self.at / 'barq' / name).write_bytes(name.encode() * 100)
        (self.at / 'system.img').write_bytes(b'system' * 100000)
        (self.at / 'props').write_text(PROPS)
        dump = self.at / 'dump.erofs'
        dump.write_text(f'#!/bin/sh\ncat {self.at}/props\n')
        dump.chmod(0o755)
        os.environ['DUMP_EROFS'] = str(dump)
        subprocess.run(['openssl', 'genpkey', '-quiet', '-algorithm', 'RSA', '-out', self.at / 'key'], check=True)
        self.package = self.at / 'update.tar'

    def make(self):
        return up.make_package(self.package, self.at / 'system.img', self.at / 'barq', self.at / 'key')

    def test_it_is_what_the_install_service_reads(self):
        manifest = self.make()
        self.assertEqual((manifest['version'], manifest['build'], manifest['flavor']), ('20270115-2140', '1800000000', 'microg'))
        with tarfile.open(self.package) as tar:
            self.assertEqual(tar.getnames(), ['manifest.json', 'manifest.sig', 'kernel', 'initrd.img', 'system.img.zst', 'bootloader.tar'])
            members = {name: tar.extractfile(name).read() for name in tar.getnames()}
        self.assertEqual(json.loads(members['manifest.json']), manifest)
        for file in manifest['files']:
            content = members[file['name']]
            self.assertEqual((file['size'], file['sha256']), (len(content), hashlib.sha256(content).hexdigest()))
        system = subprocess.run(['zstd', '-dcq', '--long=27'], input=members['system.img.zst'], stdout=subprocess.PIPE, check=True).stdout
        self.assertEqual(system, (self.at / 'system.img').read_bytes())
        self.assertEqual((manifest['files'][2]['image_size'], manifest['files'][2]['image_sha256']),
                         (len(system), hashlib.sha256(system).hexdigest()))
        with tarfile.open(fileobj=io.BytesIO(members['bootloader.tar'])) as tar:
            self.assertEqual(tuple(tar.getnames()), up.LOADERS)

    def test_it_is_signed(self):
        self.make()
        with tarfile.open(self.package) as tar:
            for name in ('manifest.json', 'manifest.sig'):
                (self.at / name).write_bytes(tar.extractfile(name).read())
        subprocess.run(['openssl', 'pkey', '-in', self.at / 'key', '-pubout', '-out', self.at / 'public'], check=True)
        subprocess.run(['openssl', 'dgst', '-sha256', '-verify', self.at / 'public', '-signature', self.at / 'manifest.sig',
                        self.at / 'manifest.json'], check=True, stdout=subprocess.DEVNULL)

    def test_the_list_leads_to_it(self):
        manifest = self.make()
        self.assertEqual(up.read_manifest(self.package), manifest)
        system = up.make_list(manifest, self.package, URL)['system']
        self.assertEqual((system['url'], system['size']), (URL, self.package.stat().st_size))
        self.assertEqual(system['sha256'], hashlib.sha256(self.package.read_bytes()).hexdigest())
        self.assertEqual((system['version'], system['build'], system['flavor'], system['requires']), ('20270115-2140', '1800000000', 'microg', {}))

    def expand(self, packed, old):
        """What installd/src/changes.c does."""
        data = subprocess.run(['zstd', '-dcq', '--long=27'], input=packed, stdout=subprocess.PIPE, check=True).stdout
        self.assertEqual(data[:8], up.CHANGES_MARK)
        out, at = b'', 8
        while at < len(data):
            blocks, first = struct.unpack_from('<II', data, at)
            at += 8
            if first == up.NEW:
                out += data[at:at + blocks * up.BLOCK]
                at += blocks * up.BLOCK
            else:
                out += old[first * up.BLOCK:(first + blocks) * up.BLOCK]
        return out

    def test_the_changes_make_the_new_system_out_of_the_old_one(self):
        def block(n):
            return hashlib.sha256(str(n).encode()).digest() * (up.BLOCK // 32)
        old, new = ([block(n) for n in numbers] for numbers in ([*range(50), 7, 0], [90, *range(10, 40), 91, 92, 7, 0, 3, 93]))
        (self.at / 'old.img').write_bytes(b''.join(old))
        (self.at / 'system.img').write_bytes(b''.join(new))
        before = self.at / 'before'
        before.mkdir()
        up.write_blocks(before / 'v1.bin', self.at / 'old.img', {'ro.system.build.version.incremental': '202701142000', 'ro.system.build.date.utc': '1799900000'})
        up.write_blocks(before / 'v2.bin', self.at / 'old.img', {'ro.system.build.version.incremental': '202701152140', 'ro.system.build.date.utc': '1800000000'})
        (before / 'v3.bin').write_bytes(b'<html>Not Found')
        parts = self.at / 'system.img', self.at / 'barq', self.at / 'key', before
        changes = up.make_changes(self.package, *parts)
        self.assertEqual([build for build, _ in changes], ['1799900000'], 'only for a version before this one')
        package = changes[0][1]
        self.assertEqual(package.name, 'update-from-20270114-2000.tar')
        manifest = up.read_manifest(package)
        file = manifest['files'][2]
        self.assertEqual((file['name'], file['role'], file['base']), ('system.changes.zst', 'system', '1799900000'))
        with tarfile.open(package) as tar:
            system = self.expand(tar.extractfile(file['name']).read(), b''.join(old))
        self.assertEqual(system, b''.join(new))
        self.assertEqual((file['image_size'], file['image_sha256']), (len(system), hashlib.sha256(system).hexdigest()))
        listed = up.make_list(self.make(), self.package, URL, changes)['system']['changes']
        self.assertEqual([(e['from'], e['url'], e['size']) for e in listed],
                         [('1799900000', 'https://example.org/v1-20270115-2140/update-from-20270114-2000.tar', package.stat().st_size)])
        sums = up.read_blocks(self.at / 'blocks.bin')[2]
        self.assertEqual(up.find_pieces(sums, up.read_blocks(before / 'v1.bin')[2]), [[1, up.NEW], [30, 10], [2, up.NEW], [1, 7], [1, 0], [1, 3], [1, up.NEW]])

    def test_a_list_of_blocks_that_is_damaged(self):
        path = self.at / 'damaged.bin'
        head = up.BLOCKS_HEAD.pack(up.BLOCKS_MARK, b'202701142000', 1799900000)
        for data, is_good in ((head + bytes(8), True), (head + bytes(16), True), (head, False), (head[:-1], False), (head + bytes(1), False), (head + bytes(9), False),
                              (up.BLOCKS_HEAD.pack(up.BLOCKS_MARK, b'\xff\xfe2701142000', 1) + bytes(8), False), (up.BLOCKS_HEAD.pack(up.BLOCKS_MARK, b'../../etc', 1) + bytes(8), False),
                              (bytes(len(head) + 8), False)):
            path.write_bytes(data)
            self.assertEqual(up.read_blocks(path) is not None, is_good, data)

    def test_a_system_that_was_not_built_for_a_release(self):
        (self.at / 'props').write_text(PROPS.replace('incremental=202701152140', 'incremental=eng.user'))
        with self.assertRaises(SystemExit):
            self.make()


if __name__ == '__main__':
    unittest.main()
