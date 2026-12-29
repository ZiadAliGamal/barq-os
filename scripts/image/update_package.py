#!/usr/bin/env python3
"""The package with which installed computers go to this version, and the list that tells them about it.

  update_package.py PACKAGE.tar --url URL --notes RELEASE_NOTES.md [--before DIR] --system SYSTEM_IMG --start DIR --key KEY
  update_package.py PACKAGE.tar --url URL --notes RELEASE_NOTES.md [--before DIR]

PACKAGE.tar is a whole system as the install service takes it (docs/UPDATES.md in device/pc/pc_x86_64): the kernel, the start
image and the loaders exactly as they are in the ISO (DIR is its folder barq), and the system, packed, all signed with KEY, the
Secure Boot key. Without these three the package has to be there already: after a build of Android from source, make_update.py of
device/pc/pc_x86_64 makes it.

Beside it come the files that System updates reads (packages/apps/PcInstaller, OnlineUpdates.kt). They belong in the same release:

  updates.json       the newest system: its version, and where (URL) it is, whole and as changes
  changelog.md       what is new in it, taken from RELEASE_NOTES.md, and in the versions before it when their changelogs are in
  changelog.ar.md    the folder --before; one file in English and one in Arabic

Most of a system is the same from one version to the next, so it comes a second time, as changes, a tenth of the size:

  blocks.bin         a short sum of every block of this system, for the versions after it
  PACKAGE-from-VERSION.tar    for each VERSION whose blocks.bin is in the folder --before, under any name that ends in .bin: the
                     same package with only the blocks that VERSION has not. The install service puts the new system together
                     from the old one and these (installd/src/changes.h in packages/apps/PcInstaller), and takes it only when the
                     sum of all of it is right; else the app downloads the whole one.

DUMP_EROFS, in the environment, is the dump.erofs that reads the system image (default: the one on the PATH).
"""
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

CHUNK = 1 << 20
RELEASE_FILE_LIMIT = 2 << 30    # a file of a GitHub release has to be smaller
EDITION = 'microg'              # what the installed system says it is; there is only this one
# The loaders, in the order that the install service wants them (installd/src/bootfiles.c, BOOT_BUNDLE_FILES).
LOADERS = ('shimx64.efi', 'mmx64.efi', 'grubx64.efi', 'ENROLL_THIS_KEY_IN_MOKMANAGER.der')
# In which file the news of a language go, and under which line of the release notes they are.
NEWS = {'changelog.md': '**Mended in this version:**', 'changelog.ar.md': '**اللي اتصلح في النسخة دي:**'}
CHANGELOG = '## Changelog'      # the app reads what comes after this line
KEPT = 20                       # versions in a changelog
BLOCK = 4096
BLOCKS_HEAD = struct.Struct('<8s16sQ')      # blocks.bin: a mark, the version, its build; then SUM bytes for each block
BLOCKS_MARK = b'BARQBLK1'
SUM = 8
CHANGES_MARK = b'BARQCHG1'      # installd/src/changes.h
NEW = 0xffffffff


def describe(path):
    """Size and checksum of a file."""
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        while block := f.read(CHUNK):
            digest.update(block)
    return {'size': path.stat().st_size, 'sha256': digest.hexdigest()}


# ---- the package ----

def read_props(image):
    """The properties of the system in an image. The app compares ro.system.build.date.utc with the running system's."""
    text = subprocess.run([os.environ.get('DUMP_EROFS', 'dump.erofs'), '--cat', '--path=/system/build.prop', image],
                          stdout=subprocess.PIPE, text=True, check=True).stdout
    return dict(line.split('=', 1) for line in text.splitlines() if '=' in line and not line.startswith('#'))


def put(tar, path, name):
    """A file that belongs to nobody, whoever builds."""
    info = tar.gettarinfo(path, arcname=name)
    info.uid = info.gid = 0
    info.uname = info.gname = ''
    info.mode = 0o644
    with open(path, 'rb') as f:
        tar.addfile(info, f)


def sums(image):
    """A sum for each block. Eight bytes: a mistake is as good as impossible, and the installed computer checks the whole anyway."""
    with open(image, 'rb') as f:
        while block := f.read(BLOCK):
            yield hashlib.blake2b(block, digest_size=SUM).digest()


def write_blocks(out, image, props):
    with open(out, 'wb') as f:
        f.write(BLOCKS_HEAD.pack(BLOCKS_MARK, props['ro.system.build.version.incremental'].encode(), int(props['ro.system.build.date.utc'])))
        f.write(b''.join(sums(image)))


def read_blocks(path):
    """(version, build, sums) of an older system, or None for a file that is something else, or not all of one."""
    data = path.read_bytes()
    if len(data) <= BLOCKS_HEAD.size or (len(data) - BLOCKS_HEAD.size) % SUM:
        return None
    mark, version, build = BLOCKS_HEAD.unpack_from(data)
    version = version.rstrip(b'\0')
    # The version becomes a part of a file's name.
    if mark != BLOCKS_MARK or not re.fullmatch(rb'[0-9]{12}', version):
        return None
    return version.decode(), str(build), [data[i:i + SUM] for i in range(BLOCKS_HEAD.size, len(data), SUM)]


def find_pieces(new, old):
    """[blocks, first of them in the old image or NEW]: how the new image is put together. Both are lists of sums."""
    where = {}
    for i, value in enumerate(old):
        where.setdefault(value, i)
    pieces = []
    for value in new:
        blocks, first = pieces[-1] if pieces else (0, NEW)
        after = first + blocks
        # What goes on where the last piece ends stays one piece, also when an equal block lies elsewhere too.
        if first != NEW and after < len(old) and old[after] == value or first == NEW and blocks and value not in where:
            pieces[-1][0] += 1
        else:
            pieces.append([1, where.get(value, NEW)])
    return pieces


def write_changes(out, image, pieces):
    with open(image, 'rb') as f, subprocess.Popen(['zstd', '-q', '-T0', '-10', '--long=27', '-f', '-o', out], stdin=subprocess.PIPE) as packer:
        packer.stdin.write(CHANGES_MARK)
        at = 0
        for blocks, first in pieces:
            packer.stdin.write(struct.pack('<II', blocks, first))
            if first == NEW:
                f.seek(at * BLOCK)
                for _ in range(blocks):
                    packer.stdin.write(f.read(BLOCK))
            at += blocks
    if packer.returncode:
        raise SystemExit('zstd could not pack the changes')


class Package:
    """What the whole package and those with changes have in common."""

    def __init__(self, system, start, key, work):
        self.system, self.start, self.key, self.work = system, start, key, work
        self.props = read_props(system)
        self.stamp = self.props['ro.system.build.version.incremental']
        if not re.fullmatch(r'\d{12}', self.stamp):
            raise SystemExit(f'{system}: version {self.stamp}, which is not a time like 202701152140')
        self.image = describe(system)
        self.loaders = work / 'bootloader.tar'
        with tarfile.open(self.loaders, 'w', format=tarfile.USTAR_FORMAT) as tar:
            for name in LOADERS:
                put(tar, start / name, name)

    def write(self, out, packed, **more):
        """A package whose system is the file PACKED; MORE goes into what the manifest says about that. The result is the manifest."""
        members = {'kernel': (self.start / 'kernel', 'kernel'), 'initrd.img': (self.start / 'initrd.img', 'initrd'),
                   packed.name: (packed, 'system'), 'bootloader.tar': (self.loaders, 'bootloader')}
        files = [{'name': name, 'role': role, **describe(path)} for name, (path, role) in members.items()]
        files[2].update(image_size=self.image['size'], image_sha256=self.image['sha256'], **more)
        manifest = {'format': 1, 'type': 'update', 'version': f'{self.stamp[:8]}-{self.stamp[8:]}', 'name': '', 'description': '',
                    'flavor': EDITION, 'build': self.props['ro.system.build.date.utc'],
                    'fingerprint': self.props['ro.system.build.fingerprint'], 'files': files}
        text, signature = self.work / 'manifest.json', self.work / 'manifest.sig'
        text.write_text(json.dumps(manifest, indent=2) + '\n')
        subprocess.run(['openssl', 'dgst', '-sha256', '-sign', self.key, '-out', signature, text], check=True)
        with tarfile.open(out, 'w', format=tarfile.USTAR_FORMAT) as tar:
            for path in (text, signature):
                put(tar, path, path.name)
            for name, (path, _) in members.items():
                put(tar, path, name)
        return manifest


def make_package(out, system, start, key):
    """Writes the package. The result is its manifest."""
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        package = Package(system, start, key, Path(folder))
        packed = package.work / 'system.img.zst'
        subprocess.run(['zstd', '-q', '-T0', '-10', '--long=27', '-o', packed, system], check=True)
        return package.write(out, packed)


def make_changes(out, system, start, key, before):
    """Writes blocks.bin, and a package for each older version that BEFORE has the blocks of. [(build of that version, package)]"""
    if system.stat().st_size % BLOCK:
        raise SystemExit(f'{system} does not end with a block')
    made = []
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        package = Package(system, start, key, Path(folder))
        blocks = out.parent / 'blocks.bin'
        write_blocks(blocks, system, package.props)
        new = read_blocks(blocks)[2]
        for path in sorted(before.glob('*.bin')) if before else []:
            if not (known := read_blocks(path)):
                print(f'{path.name} is damaged: no smaller update from that version', file=sys.stderr)
                continue
            version, build, old = known
            if int(build) >= int(package.props['ro.system.build.date.utc']) or build in (b for b, _ in made):
                continue
            packed = package.work / 'system.changes.zst'
            write_changes(packed, system, find_pieces(new, old))
            name = out.with_name(f'{out.stem}-from-{version[:8]}-{version[8:]}.tar')
            package.write(name, packed, base=build)
            made.append((build, name))
    return made


def read_manifest(package):
    with tarfile.open(package) as tar:
        return json.load(tar.extractfile('manifest.json'))


# ---- the list ----

def make_list(manifest, package, url, changes=()):
    """updates.json, which has room for more than Barq OS publishes: other editions, single fixes and add-ons."""
    folder = url.rpartition('/')[0]
    system = {'version': manifest['version'], 'build': manifest['build'], 'url': url, **describe(package),
              'flavor': manifest['flavor'], 'requires': {},
              'changes': [{'from': build, 'url': f'{folder}/{path.name}', **describe(path)} for build, path in changes]}
    return {'format': 1, 'updates': {}, 'patches': [], 'addons': [], 'system': system}


def find_news(notes, heading):
    """The list under a line of the release notes; nothing when the notes have no such line."""
    _, _, after = notes.partition(heading)
    return after.strip().split('\n\n')[0].strip()


def read_sections(changelog):
    """[(version, text)], newest first."""
    parts = re.split(r'^### (\S+)$', changelog.partition(CHANGELOG)[2], flags=re.M)
    return [(version, text.strip()) for version, text in zip(parts[1::2], parts[2::2])]


def make_changelog(version, news, before):
    """[before] is the changelog until now. A version that brought the same news as this one goes: it was built again."""
    older = [(v, text) for v, text in read_sections(before) if v != version and text != news]
    return '\n'.join([CHANGELOG, *(f'\n### {v}\n\n{text}' for v, text in [(version, news), *older][:KEPT])]) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('package', type=Path)
    ap.add_argument('--url', required=True, help='where the package will be, https://...')
    ap.add_argument('--notes', type=Path, required=True)
    ap.add_argument('--before', type=Path, help='folder with the changelogs of the release before, and with blocks.bin of some')
    ap.add_argument('--system', type=Path)
    ap.add_argument('--start', type=Path)
    ap.add_argument('--key', type=Path)
    a = ap.parse_args()
    if not a.url.startswith('https://'):
        ap.error('--url: the app only takes https://')
    parts = a.system, a.start, a.key
    if any(parts) and not all(parts):
        ap.error('--system, --start and --key go together')
    manifest = make_package(a.package, *parts) if a.system else read_manifest(a.package)
    if manifest['version'] not in a.url:
        raise SystemExit(f'the package has version {manifest["version"]}, and its address is {a.url}')
    changes = make_changes(a.package, *parts, a.before) if a.system else []
    listed = make_list(manifest, a.package, a.url, changes)
    if listed['system']['size'] >= RELEASE_FILE_LIMIT:
        print(f'update_package.py: {a.package} is too large for a GitHub release', file=sys.stderr)
    folder = a.package.parent
    (folder / 'updates.json').write_text(json.dumps(listed, indent=2) + '\n')
    notes = a.notes.read_text()
    for name, heading in NEWS.items():
        news = find_news(notes, heading)
        if not news:
            print(f'update_package.py: {a.notes} does not say what is new ({heading})', file=sys.stderr)
        before = a.before / name if a.before else None
        text = make_changelog(manifest['version'], news, before.read_text() if before and before.exists() else '')
        (folder / name).write_text(text)
    print(f'{a.package.name}: version {manifest["version"]}, {listed["system"]["size"] >> 20} MiB')
    for entry in listed['system']['changes']:
        print(f'{entry["url"].rpartition("/")[2]}: {entry["size"] >> 20} MiB')


if __name__ == '__main__':
    main()
