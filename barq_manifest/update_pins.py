#!/usr/bin/env python3
"""Move Barq OS to the newest commits of the base system, all of them together.

  update_pins.py            write barq_pins.xml from the branches as they are now
  update_pins.py --check    list what changed there since the pins; exit 1 when there is something new

The base changes several projects for one feature, and our patches are made for exact commits, so the pins move as one set.
Fixes made after its last release are on a branch of their own, which is taken where a project has one. After moving the
pins: sync, run apply_barq_patches.sh, build, and start the ISO before publishing the new file.
"""
import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

PINS = Path(__file__).resolve().parent / 'barq_pins.xml'
OWNER = 'mateusseiboth'
DEVICE = 'android_device_pc_x86_64'
NEWEST = 'lineage-next'
HEAD = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Written by update_pins.py: the commits of the base system that this version of Barq OS is made for. -->
<manifest>
'''


def heads_of(name):
    """{branch: commit} of a project as it is now."""
    out = subprocess.run(['git', 'ls-remote', '--heads', f'https://github.com/{OWNER}/{name}'], check=True, capture_output=True,
                         text=True).stdout
    return {ref.removeprefix('refs/heads/'): commit for commit, ref in (line.split('\t') for line in out.splitlines())}


def newest_of(name, branch):
    heads = heads_of(name)
    if commit := heads.get(NEWEST, heads.get(branch)):
        return commit
    raise SystemExit(f'{name} has no branch {branch}')


def read_projects(device_commit):
    """(name, branch) of every project the base keeps itself. What it takes from others is pinned in its own file."""
    url = f'https://raw.githubusercontent.com/{OWNER}/{DEVICE}/{device_commit}/local_manifest.xml'
    with urlopen(url, timeout=60) as reply:
        root = ET.fromstring(reply.read())
    return [(p.get('name'), p.get('revision')) for p in root.iter('project')
            if p.get('remote') == 'pc' and not p.get('revision').startswith('refs/tags/')]


def pinned():
    return dict(re.findall(r'name="([^"]+)" revision="([0-9a-f]{40})"', PINS.read_text())) if PINS.exists() else {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    projects = read_projects(newest_of(DEVICE, NEWEST))
    with ThreadPoolExecutor(8) as pool:
        commits = list(pool.map(lambda p: newest_of(*p), projects))
    old = pinned()
    changed = [(name, old.get(name), commit) for (name, _), commit in zip(projects, commits) if old.get(name) != commit]
    for name, before, after in changed:
        print(f'https://github.com/{OWNER}/{name}/compare/{before[:12]}...{after[:12]}' if before else f'new: {name} {after[:12]}')
    print(f'{len(changed)} of {len(projects)} projects changed')
    if a.check:
        return 1 if changed else 0
    lines = [f'  <extend-project name="{name}" revision="{commit}" />\n' for (name, _), commit in zip(projects, commits)]
    PINS.write_text(HEAD + ''.join(lines) + '</manifest>\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
