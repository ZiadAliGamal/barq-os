#!/usr/bin/env python3
"""Our names in every text of the system, in every language it has.

  scripts/names.py SYSTEM            write overlay/*/res/values*/names.xml in barq_vendor_pc_ui; SYSTEM is a mounted image
  scripts/names.py SYSTEM --check    list texts that would still show the base's names; exit 1 when there are any

An app's own German wins over an overlay's default text, so each language needs its line. Run it after moving to a new
release of the base. Texts that somebody wrote by hand (strings.xml and the like in the same folder) stay as they are.
Needs ANDROID_HOME with build-tools.
"""
import argparse
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/image'))
from overlays import UI, build_tools, run  # noqa: E402

OVERLAYS = UI / 'overlay'
HEAD = '<?xml version="1.0" encoding="utf-8"?>\n<!-- Written by scripts/names.py: what this system is called. -->\n<resources>\n'
NAMES = (
    (re.compile(r'Capiva ?Connect'), 'Barq Connect'),
    (re.compile(r'(?:[Ll]ineageOS|CapivaOS)(?: for PCs| para PCs)?'), 'Barq OS'),
    (re.compile(r'\bLineage\b'), 'Barq OS'),
)
OLD = re.compile(r'[Ll]ineageOS|Capiva|\bLineage\b')
# Class names, addresses and references are not for reading.
NOT_TEXT = re.compile(r'org\.lineageos|[a-z.]+://|^@')
# About statistics that went to the makers of the base. Their pages are taken out of the apps (patches/packages/apps/LineageParts and
# SetupWizard), so nothing shows these texts; whoever finds them all the same reads what is true here, in English or Arabic.
NO_STATISTICS = {'anonymous_statistics_summary', 'anonymous_statistics_title', 'anonymous_statistics_warning',
                 'pc_privacy_metrics_summary', 'services_metrics_label', 'services_pp_explanation'}
TRUTH = {'ar': 'لا يجمع Barq OS أي بيانات عن استخدامك ولا يرسلها إلى أحد.'}
TRUTH_ENGLISH = 'Barq OS collects no data about how you use it, and sends none to anyone.'
# Replaced by our own app, under another package name.
REPLACED = {'org.lineageos.capivaconnect'}
# Languages that only test layouts.
PSEUDO = re.compile(r'(en-rXA|ar-rXB)')


def texts(tools, apk):
    """{(name, language): text} of an APK's strings that have one of the base's names."""
    found, name, language, lines = {}, None, None, None

    def finish():
        if lines and not PSEUDO.match(language):
            text = '\n'.join(lines)
            if text.startswith('"') and text.endswith('"') and OLD.search(text) and not NOT_TEXT.search(text):
                found[name, language] = text[1:-1]

    for line in run(tools / 'aapt2', 'dump', 'resources', apk).splitlines():
        if m := re.match(r' +resource 0x\w+ (\w+)/(\S+)', line):
            finish()
            name, lines = m[2] if m[1] == 'string' else None, None
        elif m := re.match(r'      \(([^)]*)\) (.*)', line):
            finish()
            language, lines = m[1], [m[2]] if name else None
        elif lines:
            lines.append(line.strip())
    finish()
    return found


def apps(system):
    """{package: APK} of the system's apps."""
    root, tools = system / 'system', build_tools()
    files = [*root.glob('*app/*/*.apk'), *root.glob('*/*app/*/*.apk'), *root.glob('framework/*.apk')]
    with ThreadPoolExecutor(2) as pool:
        names = list(pool.map(lambda f: run(tools / 'aapt2', 'dump', 'packagename', f).strip(), files))
    return dict(zip(names, files))


def folders():
    """{package: folder of the overlay for it}"""
    return {re.search(r'targetPackage="([^"]+)"', p.read_text())[1]: p.parent for p in sorted(OVERLAYS.glob('*/AndroidManifest.xml'))}


def by_hand(folder):
    """(name, language) of the texts in an overlay that this script did not write."""
    return {(name, path.parent.name.removeprefix('values').removeprefix('-')) for path in folder.glob('res/values*/*.xml')
            if path.name != 'names.xml' for name in re.findall(r'<string name="([^"]+)"', path.read_text())}


def ours(text):
    for old, new in NAMES:
        text = old.sub(new, text)
    return text


def quoted(text):
    """A text as it has to stand in strings.xml."""
    text = escape(text.replace('\\', '\\\\')).replace("'", "\\'").replace('"', '\\"').replace('\n', '\\n')
    return f'"{text}"' if text != text.strip() or '  ' in text else re.sub(r'^([@?])', r'\\\1', text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('system', type=Path)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    tools, overlays, installed = build_tools(), folders(), apps(a.system)
    left = 0
    for package, apk in sorted(installed.items()):
        if package in REPLACED:
            continue
        there = texts(tools, apk)
        if not there:
            continue
        if package not in overlays:
            raise SystemExit(f'{package} has no overlay yet: {", ".join(sorted({n for n, _ in there})[:5])}')
        folder = overlays[package]
        done = by_hand(folder)
        files = defaultdict(list)
        for (name, language), text in sorted(there.items()):
            if (name, language) not in done:
                text = TRUTH.get(language.split('-')[0], TRUTH_ENGLISH) if name in NO_STATISTICS else ours(text)
                files[language].append(f'    <string name="{name}">{quoted(text)}</string>\n')
        for language in files.keys() | {p.parent.name[7:] for p in folder.glob('res/values*/names.xml')}:
            path = folder / 'res' / ('values' + language and f'values-{language}'.rstrip('-')) / 'names.xml'
            new = HEAD + ''.join(files[language]) + '</resources>\n' if files.get(language) else None
            if a.check:
                if (path.read_text() if path.exists() else None) != new:
                    print(f'{folder.name}: {language or "default"} is not up to date')
                    left += 1
            elif new:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(new)
            else:
                path.unlink()
        print(f'{folder.name}: {sum(map(len, files.values()))} texts, {len(files)} languages')
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
