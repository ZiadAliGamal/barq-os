#!/usr/bin/env python3
"""Which code of an app its pages need, recorded on a running Barq OS, for remaster.py to compile ahead.

  scripts/image/record_profile.py PACKAGE NAME     after a walk through the app's pages; writes profiles/NAME.txt.gz

NAME is the name of the APK without .apk. adb has to reach the computer (the start menu's entry for it, or Developer options). A profile
is a list of classes and methods; it says nothing about the person who used the app.
"""
import argparse
import gzip
import re
import subprocess
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / 'profiles'


def shorten(text):
    """Methods that ran become hot, those of the start hot at the start; the types that a call met go."""
    lines = set()
    for line in text.splitlines():
        if re.fullmatch(r'L\S+;', line):
            lines.add(line)
        elif m := re.match(r'([HSP]+)(L\S+?;->[^+]+)', line):
            lines.add(('HSP' if 'S' in m[1] else 'HP') + m[2])
    return '\n'.join(sorted(lines, key=lambda x: x.lstrip('HSP'))) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('package')
    ap.add_argument('name')
    a = ap.parse_args()
    subprocess.run(['adb', 'shell', f'pm dump-profiles --dump-classes-and-methods {a.package}'], check=True, stdout=subprocess.DEVNULL)
    text = subprocess.run(['adb', 'exec-out', f'cat /data/misc/profman/{a.package}-primary.prof.txt'], check=True, capture_output=True, text=True).stdout
    FOLDER.mkdir(exist_ok=True)
    out = FOLDER / f'{a.name}.txt.gz'
    out.write_bytes(gzip.compress(shorten(text).encode(), 9, mtime=0))
    print(f'{out}: {len(shorten(text).splitlines())} classes and methods')


if __name__ == '__main__':
    main()
