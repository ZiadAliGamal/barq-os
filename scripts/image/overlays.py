#!/usr/bin/env python3
"""Build Barq OS' overlays without the Android tree: aapt2 against the system's own framework, signed with its key.

  scripts/image/overlays.py SYSTEM OUT            SYSTEM is a mounted system image, OUT gets <name>.apk for every overlay
  scripts/image/overlays.py SYSTEM OUT --check    also stop when an overlay has something that its app does not

The source build makes the same APKs from the Android.bp files. This is for scripts/image/build.sh, which makes Barq OS out
of the base's finished image. Needs ANDROID_HOME with build-tools 36 or newer.
"""
import argparse
import base64
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'barq_vendor_pc_ui'
KEYS = Path(__file__).resolve().parent / 'keys'


def build_tools():
    versions = sorted((Path(os.environ['ANDROID_HOME']) / 'build-tools').iterdir(), key=lambda p: [int(x) for x in p.name.split('.')])
    return versions[-1]


def run(*command):
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f'{" ".join(str(c) for c in command[:3])}...\n{done.stdout}{done.stderr}')
    return done.stdout


def key_of(apk):
    """Which of our keys an APK is signed with. Another one would make it a stranger to the apps that trust it."""
    data = Path(apk).read_bytes()
    for path in KEYS.glob('*.x509.pem'):
        if base64.b64decode(re.search(r'-----BEGIN CERTIFICATE-----(.*?)-----END', path.read_text(), re.S)[1]) in data:
            return path.name.removesuffix('.x509.pem')
    raise SystemExit(f'{apk}: not signed with a key that this has')


def sign(tools, apk, key, *options):
    run(tools / 'apksigner', 'sign', '--key', KEYS / f'{key}.pk8', '--cert', KEYS / f'{key}.x509.pem', '--v4-signing-enabled', 'false',
        *options, apk)


def build(tools, framework, folder, out, name=None):
    """One folder with AndroidManifest.xml and res/, an overlay or an app without code, as a signed APK."""
    apk = out / f'{name or folder.name}.apk'
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        run(tools / 'aapt2', 'compile', '--dir', folder / 'res', '-o', work / 'res.zip')
        # The names must stay as they are: the system matches them with the target's.
        run(tools / 'aapt2', 'link', '-I', framework, '--manifest', folder / 'AndroidManifest.xml', '--no-resource-deduping',
            '--no-resource-removal', '--auto-add-overlay', '--min-sdk-version', '35', '--target-sdk-version', '37',
            '--version-code', '1', '--version-name', '1', '-o', work / 'raw.apk', work / 'res.zip')
        run(tools / 'zipalign', '-f', '4', work / 'raw.apk', apk)
    sign(tools, apk, 'testkey')
    return apk


def resources(tools, apk):
    """The names of an APK's resources, without what aapt2 makes for itself."""
    dump = run(tools / 'aapt2', 'dump', 'resources', apk)
    return {n for n in re.findall(r'^\s+resource 0x\w+ (\S+)', dump, re.M) if '/$' not in n}


def strays(tools, system, folders, out):
    """{overlay: names that its target does not have}: Android would leave them out and say nothing."""
    root, apps = system / 'system', {}
    for apk in [*root.glob('*app/*/*.apk'), *root.glob('*/*app/*/*.apk'), *root.glob('framework/*.apk')]:
        apps[run(tools / 'aapt2', 'dump', 'packagename', apk).strip()] = apk
    found = {}
    for folder in folders:
        target = re.search(r'targetPackage="([^"]+)"', (folder / 'AndroidManifest.xml').read_text())[1]
        there = resources(tools, apps[target]) if target in apps else set()
        if extra := resources(tools, out / f'{folder.name}.apk') - there:
            found[folder.name] = sorted(extra)
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('system', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    tools, framework = build_tools(), a.system / 'system/framework/framework-res.apk'
    a.out.mkdir(parents=True, exist_ok=True)
    folders = sorted(p.parent for p in (UI / 'overlay').rglob('AndroidManifest.xml'))
    with ThreadPoolExecutor(2) as pool:
        made = list(pool.map(lambda f: build(tools, framework, f, a.out), folders))
    print(f'{len(made)} overlays in {a.out}')
    if a.check:
        found = strays(tools, a.system, folders, a.out)
        for name, extra in found.items():
            print(f'{name}: not in its app: {", ".join(extra)}')
        return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
