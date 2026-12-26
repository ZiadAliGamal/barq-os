#!/usr/bin/env python3
"""Does anything in the finished system still name the base or its makers, lead to them, or send them something?

  sudo scripts/image/leftovers.py SYSTEM                 SYSTEM is a mounted image, or remaster.py's tree
  scripts/image/leftovers.py --start FOLDER              what else is on the ISO, unpacked: start menus, notes, the first program

remaster.py asks this about every image before it packs it, and build.sh about every ISO; both stop when the answer is yes. The kernel
is checked where its names are changed (kernel_names.py). Three questions:

  * addresses: none of theirs in any file. In a text of an app it counts, unless our overlay puts another one in its place;
  * texts: every text of every app, in every language, has our name, in the app itself or in our overlay for it;
  * names in code and in other files: only those that the system needs to find its own parts. Apps ask for packages, permissions,
    settings and services by the names that these have always had. KEPT says which, and why.

Needs ANDROID_HOME with build-tools, and root to look into the system modules.
"""
import argparse
import gzip
import io
import re
import subprocess
import sys
import tempfile
import zipfile
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlays import build_tools, run  # noqa: E402

WORD = re.compile(rb'lineage|capiva|seiboth', re.I)
WIDE = re.compile(b'|'.join(b'\0'.join(bytes([c]) for c in word) for word in (b'lineage', b'capiva', b'seiboth')), re.I)
ADDRESS = re.compile(r'capivapp|\blineageos\.(?:org|com)\b|github(?:usercontent)?\.com/(?:lineageos|mateusseiboth)|lineageos4microg'
                     r'|sourceforge\.net/projects?/capivaos|mateusseiboth', re.I)
# A name for people, in contrast to one inside a longer word of a program.
SPOKEN = re.compile(r'\b(?:LineageOS|Lineage|CapivaOS|Capiva ?Connect|Capiva)\b', re.I)

# What may stay: (where, what, why).
KEPT = (
    ('', r'(?:Copyright|SPDX-FileCopyrightText|\(C\))[^\n]*', 'the license of a file, which has to stay with it'),
    ('', r'(?:L|\b)(?:org|com|vendor|hardware|device|packages|frameworks|out)[./$]lineage(?:os)?\b[\w./$;:*<>()\[\]@-]*',
     'packages, classes and the folders that they were built in'),
    ('', r'(?:\b|\\)lineage(?:os)?[\\./$]+(?!(?:png|jpg|svg|zip|iso|img|html?)\b)[\w./$;:*-]+', "the platform's own classes, actions, permissions, types and interfaces of devices"),
    ('', r'[\w./$]*[/$]lineage[/$][\w/$;]+', 'the same, as folders of classes'),
    ('', r':lineage:\w+', 'names of what one page tells the next'),
    ('', r'\b(?:ro|sys|persist|vendor|ctl|init)\.[\w.]*lineage[\w.]*', 'properties'),
    ('', r'(?:content|android\.resource)://[\w./]*lineage[\w./]*', 'addresses inside the system'),
    ('', r'\b(?!lineage(?:os)?\b|capiva(?:os|connect)?\b)\w*(?:lineage|capiva)\w*', 'names of classes, methods, settings and services'),
    ('', r'(?:sign|cert|key|ancest|packag|merged)[^\n]{0,80}lineage|lineage[^\n]{0,80}(?:sign|cert|divers)', "Android's word for a chain of signing keys"),
    ('', r'android[\\.]+hardware[\w.\\()|?@-]+lineage[\w-]*|camera\.device-impl\.lineage\.so', 'programs for devices, which find each other by these names'),
    ('system/framework/', r'[^\n]*lineage[^\n]*(?:service|HAL|table|binder|system)[^\n]*', 'notes for the log, in code that cannot be compiled alone'),
    ('SettingsProvider', r'--lineage|\bLINEAGE\b|[^\n]*(?:table|writing to lineage settings)[^\n]*', 'words of the program "settings" and its log'),
    ('SimpleSettingsConfig', r'[^\n]*(?:table|writing to lineage settings)[^\n]*', 'the same'),
    ('vendor/lib/modules/', r'lineage-pem\.ko', "a power supply for servers by Lineage Power, in every Linux"),
    ('.apk!res/', r'^lineage$', 'the short name of a namespace in a page'),
    ('PcTaskManager.apk!classes', r'^(?:[Ll]ineage(?:OS|os)?|org\\\.lineageos\\\.\[.*)$', 'our own table that puts our name in the place of theirs (hooks/PcTaskManager)'),
    ('GmsCore.apk!res/', r'Motorola Moto G \(LineageOS 14\.1\)|lineage-runner', "a phone in microG's list, by what it said about itself"),
    ('com.android.virt.apex', r'[^\n]*', "the small system in Android's own virtual machines, sealed with their keys; nothing shows it"),
    ('liblouis/tables/', r'always lineage [\d-]+', 'the English word, in Braille'),
    ('usr/share/vim/', r'(?:keyword|Value\.)[^\n]*', 'words of other languages, for their colors in the editor'),
    ('etc/build_flags.json', r'[^\n]*', 'where the settings of the build came from'),
    ('aconfig', r'[^\n]*', 'the same'),
)
KEPT = tuple((where, re.compile(what, re.I), why) for where, what, why in KEPT)
# Compiled forms of files that are looked at themselves, and what has no names in it.
SKIPPED = ('.odex', '.vdex', '.art', '.fsv_meta', '.ko', '.xz', '.ttf', '.otf', '.png', '.jpg', '.webp', '.ogg', '.cil', '.dict')
# Regions of phone numbers: Capivari is a town in Brazil.
PLACES = 'phonenumbers/'


def around(data, start, end, wide):
    """The readable text that a word stands in."""
    step = 2 if wide else 1
    low, high = start, end
    while low >= step and start - low < 400 and 32 <= data[low - step] < 127 and (not wide or not data[low - 1]):
        low -= step
    while high + step <= len(data) and high - end < 400 and 32 <= data[high] < 127 and (not wide or not data[high + 1]):
        high += step
    return data[low:high].decode('utf-16-le' if wide else 'latin-1', 'replace')


def judge(place, text):
    """None when a text may stay, else why not."""
    if ADDRESS.search(text) and not re.search(r'Copyright|SPDX-', text):
        return 'address'
    for where, what, _ in KEPT:
        if where in place:
            text = what.sub(' ', text)
    return 'name' if re.search(r'lineage|capiva|seiboth', text, re.I) else None


def look(place, data, found):
    for pattern, wide in ((WORD, False), (WIDE, True)):
        seen = set()
        for m in pattern.finditer(data):
            text = around(data, m.start(), m.end(), wide)
            if text not in seen:
                seen.add(text)
                if why := judge(place, text):
                    found[place].append((why, text))


def inside(place, data, found):
    """A file, and what is in it when it is packed."""
    if place.endswith(SKIPPED) or PLACES in place:
        return
    if data[:4] == b'PK\x03\x04':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for item in z.infolist():
                # The texts of apps are for texts(), which knows our overlays.
                if not item.is_dir() and item.filename != 'resources.arsc':
                    inside(f'{place}!{item.filename}', z.read(item), found)
    elif place.endswith('!apex_payload.img'):
        with tempfile.NamedTemporaryFile() as image, tempfile.TemporaryDirectory() as folder:
            image.write(data)
            image.flush()
            run('mount', '-o', 'loop,ro', image.name, folder)
            try:
                tree(Path(folder), found, f'{place}/')
            finally:
                run('umount', folder)
    elif data[:4] == b'\x28\xb5\x2f\xfd':
        inside(f'{place} (unpacked)', subprocess.run(['zstd', '-dcq', '--long=31'], input=data, stdout=subprocess.PIPE).stdout, found)
    elif data[:2] == b'\x1f\x8b':
        try:
            inside(f'{place} (unpacked)', gzip.decompress(data), found)
        except (OSError, EOFError):
            look(place, data, found)
    elif data[:6] == b'070701' and (at := data.find(b'\x1f\x8b\x08')) > 0:
        # The first files of a start: the processor's, as they are, and the packed rest behind them.
        look(place, data[:at], found)
        look(f'{place} (unpacked)', zlib.decompressobj(31).decompress(data[at:]), found)
    else:
        look(place, data, found)


def tree(root, found, prefix=''):
    files = [p for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink() and not p.name.endswith(SKIPPED)]
    with ThreadPoolExecutor(2) as pool:
        for _ in pool.map(lambda p: inside(prefix + str(p.relative_to(root)), p.read_bytes(), found), files):
            pass
    for path in root.rglob('*'):
        if judge(prefix + str(path.relative_to(root)), path.name):
            found[prefix + str(path.relative_to(root))].append(('name', 'of the file itself'))


def values(tools, apk):
    """{(type/name, language): text} of the resources with one of the names in a text."""
    out, name, language, lines = {}, None, None, None

    def finish():
        if lines and not re.match(r'(en-rXA|ar-rXB)', language):
            text = '\n'.join(lines)
            if '(file)' not in text and '@' not in text[:1] and (SPOKEN.search(re.sub(r'org\.lineageos[\w.]*|\w+://\S*', '', text)) or ADDRESS.search(text)):
                out[name, language] = text.strip('"')

    for line in run(tools / 'aapt2', 'dump', 'resources', apk).splitlines():
        if m := re.match(r' +resource 0x\w+ (\S+)', line):
            finish()
            name, lines = m[1], None
        elif m := re.match(r'      \(([^)]*)\) (.*)', line):
            finish()
            language, lines = m[1], [m[2]]
        elif lines:
            lines.append(line.strip())
    finish()
    return out


def texts(root, found):
    """Texts of apps that would show, or open, one of theirs."""
    tools, ours, theirs = build_tools(), {}, {}
    files = [p for p in root.rglob('*.apk') if p.is_file()]

    def package(path):
        name = run(tools / 'aapt2', 'dump', 'packagename', path).strip()
        target = re.search(r'targetPackage\S*="([^"]+)"', run(tools / 'aapt2', 'dump', 'xmltree', '--file', 'AndroidManifest.xml', path))
        return path, name, target and target[1]

    with ThreadPoolExecutor(2) as pool:
        for path, name, target in pool.map(package, files):
            if name.startswith('org.barqos.overlay.'):
                ours[target] = path
            theirs[path] = name
        for path, left in zip(theirs, pool.map(lambda p: values(tools, p), theirs)):
            if not left:
                continue
            covered = set()
            if overlay := ours.get(theirs[path]):
                key = None
                for line in run(tools / 'aapt2', 'dump', 'resources', overlay).splitlines():
                    if m := re.match(r' +resource 0x\w+ (\S+)', line):
                        key = m[1]
                    elif m := re.match(r'      \(([^)]*)\) ', line):
                        covered.add((key, m[1]))
            for (key, language), text in left.items():
                if (key, language) not in covered:
                    found[str(path.relative_to(root))].append(('text', f'{key} ({language or "default"}): {text[:160]}'))


def report(found):
    count = 0
    for place in sorted(found):
        print(place)
        for why, text in sorted(set(found[place]))[:12]:
            print(f'    {why}: {text[:220]!r}')
        count += len(set(found[place]))
    print(f'{count} left in {len(found)} files' if count else 'Nothing left of the base: no address, no text, no name.')
    return count


def check(root):
    """Of a system: how much is left."""
    found = defaultdict(list)
    tree(Path(root) / 'system', found, 'system/')
    texts(Path(root), found)
    return report(found)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('system', type=Path, nargs='?')
    ap.add_argument('--start', type=Path)
    a = ap.parse_args()
    if a.start:
        found = defaultdict(list)
        tree(a.start, found)
        return 1 if report(found) else 0
    if not a.system:
        ap.error('SYSTEM or --start')
    return 1 if check(a.system) else 0


if __name__ == '__main__':
    sys.exit(main())
