#!/usr/bin/env python3
"""Find what breaks when a user switches between languages, above all between Arabic and English, across the apps of the tree or this workspace.

  scripts/audit_i18n.py PROJECT...             a table, one line per project
  scripts/audit_i18n.py --details PROJECT...   every finding with its file and line
  scripts/audit_i18n.py --strict PROJECT...    exit 1 when there is any finding (for CI)

For each project it counts:
  strings  texts the app shows, and how many have no Arabic translation (values-ar)
  formats  translations into any language whose %1$s placeholders do not match the English text: these crash on screen
  sides    layouts and code that say left or right where start or end would follow the language
  arrows   directional icons that do not flip (android:autoMirrored)
  rtl      a manifest that turns right-to-left layouts off, or never turns them on
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LANGUAGE = 'ar'
SKIP = {'build', '.gradle', '.git', 'out', 'tests', 'test', 'androidTest'}
# For a layout a side is only wrong when the attribute has a start or end twin.
XML_SIDES = re.compile(r'android:(?:layout_(?:margin|alignParent|align|to)?|padding|drawable)(?:Left|Right)(?:Of)?\w*='
                       r'|android:(?:layout_)?gravity="[^"]*\b(?:left|right)\b')
CODE_SIDES = re.compile(r'Gravity\.(?:LEFT|RIGHT)\b|TextAlign\.(?:Left|Right)\b|\babsolute(?:Padding|Offset)\b'
                        r'|\bRelativeLayout\.ALIGN_(?:PARENT_)?(?:LEFT|RIGHT)\b|\b(?:left|right)Margin\s*=[^=]')
# Not next, previous and play: media buttons point along the tape in every language.
ARROW = re.compile(r'(?:arrow|chevron)_?(?:back|forward|left|right|next|prev)|(?:^|_)(?:back|forward|send|undo|redo)$')
PLACEHOLDER = re.compile(r'%(?:\d+\$)?[-#+0,(]*\d*(?:\.\d+)?[a-zA-Z]')


def files(root, pattern):
    for path in sorted(root.rglob(pattern)):
        if not SKIP & set(path.relative_to(root).parts[:-1]):
            yield path


def line_of(text, position):
    return text.count('\n', 0, position) + 1


def texts(root, folder):
    """{(res folder, name): (text, file)} of the strings and plurals in <res>/<folder>/*.xml."""
    found = {}
    for path in files(root, '*.xml'):
        if path.parent.name != folder or path.parent.parent.name.startswith('.'):
            continue
        try:
            tree = ET.parse(path).getroot()
        except ET.ParseError:
            continue
        for node in tree:
            if node.tag not in ('string', 'plurals') or node.get('translatable') == 'false':
                continue
            text = ''.join(node.itertext())
            if node.tag == 'plurals':
                text = max((''.join(item.itertext()) for item in node), key=len, default='')
            if text.strip() and not text.strip().startswith('@'):
                found[(str(path.parent.parent.relative_to(root)), node.get('name'))] = (text, path)
    return found


def placeholders(text):
    """The arguments a text takes, in a form that does not depend on their order."""
    marks = [m for m in PLACEHOLDER.findall(text.replace('%%', ''))]
    return sorted(m if '$' in m else f'%{i}${m[1:]}' for i, m in enumerate(marks, 1))


def audit(root):
    """(counts, [(kind, file, line, what)]) of one project."""
    english, arabic = texts(root, 'values'), texts(root, f'values-{LANGUAGE}')
    findings = [('string', path, 0, key[1]) for key, (_, path) in english.items() if key not in arabic]
    for folder in sorted({path.name for path in files(root, 'values-*') if path.is_dir()}):
        for key, (text, path) in texts(root, folder).items():
            here, there = placeholders(english.get(key, (text,))[0]), placeholders(text)
            if here != there:
                findings.append(('format', path, 0, f'{key[1]}: {here} in English, {there} in {folder}'))
    for path in files(root, '*.xml'):
        folder = path.parent.name
        if folder.startswith(('layout', 'values', 'drawable')):
            text = path.read_text(errors='replace')
            if not folder.startswith('drawable'):
                findings += [('side', path, line_of(text, m.start()), m.group()) for m in XML_SIDES.finditer(text)]
            elif '<vector' in text and ARROW.search(path.stem) and 'autoMirrored="true"' not in text:
                findings.append(('arrow', path, 0, path.stem))
        elif path.name == 'AndroidManifest.xml' and '<application' in text_of(path):
            if 'supportsRtl="true"' not in text_of(path):
                findings.append(('rtl', path, 0, 'android:supportsRtl="true" is missing'))
    for pattern in ('*.kt', '*.java'):
        for path in files(root, pattern):
            text = path.read_text(errors='replace')
            findings += [('side', path, line_of(text, m.start()), m.group()) for m in CODE_SIDES.finditer(text)]
    counts = {kind: sum(f[0] == kind for f in findings) for kind in ('string', 'format', 'side', 'arrow', 'rtl')}
    return {'strings': len(english), **counts}, findings


def text_of(path):
    return path.read_text(errors='replace')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('projects', nargs='+', type=Path)
    ap.add_argument('--details', action='store_true')
    ap.add_argument('--strict', action='store_true')
    a = ap.parse_args()
    print(f'{"project":<26}{"strings":>8}{"no Arabic":>11}{"formats":>9}{"sides":>7}{"arrows":>8}{"rtl":>5}')
    total = 0
    for root in a.projects:
        counts, findings = audit(root.resolve())
        total += len(findings)
        print(f'{root.resolve().name:<26}{counts["strings"]:>8}{counts["string"]:>11}{counts["format"]:>9}'
              f'{counts["side"]:>7}{counts["arrow"]:>8}{counts["rtl"]:>5}')
        if a.details:
            for kind, path, line, what in findings:
                print(f'    {kind}: {path.relative_to(root.resolve())}{f":{line}" if line else ""}: {what}')
    return 1 if a.strict and total else 0


if __name__ == '__main__':
    sys.exit(main())
