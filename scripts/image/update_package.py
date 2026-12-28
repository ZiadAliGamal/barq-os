#!/usr/bin/env python3
"""The package with which installed computers go to this version, and the list that tells them about it.

  update_package.py PACKAGE.tar --url URL --notes RELEASE_NOTES.md [--before DIR] --system SYSTEM_IMG --start DIR --key KEY
  update_package.py PACKAGE.tar --url URL --notes RELEASE_NOTES.md [--before DIR]

PACKAGE.tar is a whole system as the install service takes it (docs/UPDATES.md in device/pc/pc_x86_64): the kernel, the start
image and the loaders exactly as they are in the ISO (DIR is its folder barq), and the system, packed, all signed with KEY, the
Secure Boot key. Without these three the package has to be there already: after a build of Android from source, make_update.py of
device/pc/pc_x86_64 makes it.

Beside it come the files that System updates reads (packages/apps/PcInstaller, OnlineUpdates.kt). They belong in the same release:

  updates.json       the newest system: its version, and where (URL) it is
  changelog.md       what is new in it, taken from RELEASE_NOTES.md, and in the versions before it when their changelogs are in
  changelog.ar.md    the folder --before; one file in English and one in Arabic

DUMP_EROFS, in the environment, is the dump.erofs that reads the system image (default: the one on the PATH).
"""
import argparse
import hashlib
import json
import os
import re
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


def collect(system, start, work):
    """The members, name -> (file, role), and what the manifest says about them."""
    packed = work / 'system.img.zst'
    subprocess.run(['zstd', '-q', '-T0', '-10', '--long=27', '-o', packed, system], check=True)
    loaders = work / 'bootloader.tar'
    with tarfile.open(loaders, 'w', format=tarfile.USTAR_FORMAT) as tar:
        for name in LOADERS:
            put(tar, start / name, name)
    members = {'kernel': (start / 'kernel', 'kernel'), 'initrd.img': (start / 'initrd.img', 'initrd'),
               'system.img.zst': (packed, 'system'), 'bootloader.tar': (loaders, 'bootloader')}
    files = [{'name': name, 'role': role, **describe(path)} for name, (path, role) in members.items()]
    image = describe(system)
    files[2].update(image_size=image['size'], image_sha256=image['sha256'])
    return members, files


def make_package(out, system, start, key):
    """Writes the package. The result is its manifest."""
    props = read_props(system)
    stamp = props['ro.system.build.version.incremental']
    if not re.fullmatch(r'\d{12}', stamp):
        raise SystemExit(f'{system}: version {stamp}, which is not a time like 202701152140')
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        work = Path(folder)
        members, files = collect(system, start, work)
        manifest = {'format': 1, 'type': 'update', 'version': f'{stamp[:8]}-{stamp[8:]}', 'name': '', 'description': '',
                    'flavor': EDITION, 'build': props['ro.system.build.date.utc'],
                    'fingerprint': props['ro.system.build.fingerprint'], 'files': files}
        (work / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        subprocess.run(['openssl', 'dgst', '-sha256', '-sign', key, '-out', work / 'manifest.sig', work / 'manifest.json'],
                       check=True)
        with tarfile.open(out, 'w', format=tarfile.USTAR_FORMAT) as tar:
            for name in ('manifest.json', 'manifest.sig'):
                put(tar, work / name, name)
            for name, (path, _) in members.items():
                put(tar, path, name)
    return manifest


def read_manifest(package):
    with tarfile.open(package) as tar:
        return json.load(tar.extractfile('manifest.json'))


# ---- the list ----

def make_list(manifest, package, url):
    """updates.json, which has room for more than Barq OS publishes: other editions, single fixes and add-ons."""
    system = {'version': manifest['version'], 'build': manifest['build'], 'url': url, **describe(package),
              'flavor': manifest['flavor'], 'requires': {}}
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
    ap.add_argument('--before', type=Path, help='folder with the changelogs of the release before')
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
    listed = make_list(manifest, a.package, a.url)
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


if __name__ == '__main__':
    main()
