#!/usr/bin/env python3
"""Changes in a compiled app that need more room than dexpatch.py has: a dex file is taken apart into smali, a few lines
are changed, and it is put together again. Longer additions are Java (hooks/), compiled into a dex file of their own,
and the changed lines only call them.

BARQ_SMALI is the folder with smali and baksmali and what they need (build.sh fetches them; they are on Google's Maven).
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

from dexpatch import PatchError

HOOKS = Path(__file__).resolve().parent / 'hooks'
API = 29            # dex version 039, as the release's own


def java(*arguments, memory='2g'):
    folder = Path(os.environ.get('BARQ_SMALI', ''))
    jars = sorted(folder.glob('*.jar'))
    if not jars:
        raise SystemExit('BARQ_SMALI: no folder with smali')
    quiet = {k: v for k, v in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}
    done = subprocess.run(['java', f'-Xmx{memory}', '-cp', ':'.join(map(str, jars)), *map(str, arguments)],
                          env=quiet, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if done.returncode:
        raise PatchError(f'{" ".join(map(str, arguments[:2]))}: {done.stdout[-1500:]}')


def tidy(text):
    """Without empty lines, line numbers and indentation, as the changes below are written."""
    lines = (line.strip() for line in text.splitlines())
    return '\n'.join(line for line in lines if line and not re.match(r'\.line \d+$', line))


class Smali:
    """A dex file as text."""

    def __init__(self, data, work):
        self.work = Path(work)
        self.folder = self.work / 'smali'
        (self.work / 'in.dex').write_bytes(data)
        java('com.android.tools.smali.baksmali.Main', 'd', '-a', API, '-o', self.folder, self.work / 'in.dex')

    def change(self, method, old, new):
        """In a method (Lclass;->name(...)...), put lines in the place of others, which have to be there exactly once."""
        owner, _, name = method.partition('->')
        path = self.folder / f'{owner[1:-1]}.smali'
        if not path.exists():
            raise PatchError(f'{method}: no such class')
        head, body, tail = self.find(tidy(path.read_text()), name)
        old, new = tidy(old), tidy(new)
        # With what is ahead of it, so that two that share the end of a line between them are two.
        found = len(re.findall(f'(?=\n{re.escape(old)}\n)', f'\n{body}\n'))
        if found != 1:
            raise PatchError(f'{method}: {found} times "{old.splitlines()[0]}..."')
        path.write_text(head + f'\n{body}\n'.replace(f'\n{old}\n', f'\n{new}\n').strip('\n') + tail)

    def reword(self, old, new):
        """A text, wherever the code has it as a whole."""
        found = [path for path in self.folder.rglob('*.smali') if f'"{old}"' in path.read_text()]
        if not found:
            raise PatchError(f'nowhere "{old}"')
        for path in found:
            path.write_text(path.read_text().replace(f'"{old}"', f'"{new}"'))

    def remove(self, folder):
        """Classes that go, a folder of them. Nothing that stays may know them."""
        if not (self.folder / folder).is_dir():
            raise PatchError(f'no classes in {folder}')
        shutil.rmtree(self.folder / folder)
        for path in self.folder.rglob('*.smali'):
            if f'L{folder}/' in path.read_text():
                raise PatchError(f'{path.name} needs {folder}')

    @staticmethod
    def find(text, name):
        found = [m for m in re.finditer(r'^\.method [^\n]*\n.*?^\.end method$', text, re.M | re.S)
                 if m[0].split('\n', 1)[0].endswith(' ' + name)]
        if len(found) != 1:
            raise PatchError(f'{name}: {len(found)} methods')
        return text[:found[0].start()], found[0][0], text[found[0].end():] + '\n'

    def finish(self):
        out = self.work / 'out.dex'
        java('com.android.tools.smali.smali.Main', 'a', '-a', API, '-o', out, self.folder)
        return out.read_bytes()


def additions(app, tools, android_jar, work):
    """The dex file with an app's own additions, hooks/APP, or None. hooks/stubs is what they know of the app."""
    sources = sorted((HOOKS / app).rglob('*.java'))
    if not sources:
        return None
    work = Path(work)
    quiet = {k: v for k, v in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}

    def compile_to(folder, files, path):
        folder.mkdir(parents=True)
        run(['javac', '-nowarn', '-encoding', 'UTF-8', '-source', '8', '-target', '8', '-Xlint:-options', '-d', str(folder),
             '-bootclasspath', path, *map(str, files)])
        return [str(p) for p in sorted(folder.rglob('*.class'))]

    def run(command):
        done = subprocess.run(command, env=quiet, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if done.returncode:
            raise SystemExit(f'{command[0]}: {done.stdout[-3000:]}')

    compile_to(work / 'stubs', sorted((HOOKS / 'stubs').rglob('*.java')), str(android_jar))
    classes = compile_to(work / 'classes', sources, f'{work / "stubs"}:{android_jar}')
    (work / 'dex').mkdir()
    run([str(tools / 'd8'), '--release', '--min-api', '35', '--lib', str(android_jar), '--classpath', str(work / 'stubs'),
         '--output', str(work / 'dex'), *classes])
    return (work / 'dex/classes.dex').read_bytes()
