"""scripts/image/publish.sh with a gh that only looks at what it is given: python3 -m pytest tests/test_publish.py"""
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/image/publish.sh'
FILES = ['BarqOS-1-x86_64.iso', 'BarqOS-1-x86_64.iso.sha256', 'BarqOS-1-update.tar', 'BarqOS-1-update-from-0.tar', 'blocks.bin', 'updates.json', 'changelog.md', 'changelog.ar.md']


@pytest.fixture
def run(tmp_path):
    dist, tools = tmp_path / 'dist', tmp_path / 'tools'
    dist.mkdir(), tools.mkdir()
    for name in FILES:
        (dist / name).write_text(name)
    (tmp_path / 'sources.txt').write_text('a commit')
    (tools / 'gh').write_text('#!/bin/bash\nprintf "%s\\n" "$@" >"$SAID"\n')
    (tools / 'gh').chmod(0o755)

    def run(change=lambda dist: None):
        change(dist)
        # Built by root, published by somebody else.
        dist.chmod(0o555)
        said = tmp_path / 'said'
        said.unlink(missing_ok=True)
        done = subprocess.run([SCRIPT, dist, tmp_path / 'sources.txt', 'abc'], capture_output=True, text=True,
                              env={**os.environ, 'PATH': f'{tools}:{os.environ["PATH"]}', 'SAID': str(said), 'GITHUB_REPOSITORY': 'a/b'})
        dist.chmod(0o755)
        return done, said.read_text().splitlines() if said.exists() else None
    return run


def test_everything_goes_up(run):
    done, said = run()
    assert done.returncode == 0, done.stdout + done.stderr
    assert said[:3] == ['release', 'create', 'v1']
    assert {Path(word).name for word in said} >= {*FILES, 'sources.txt', 'release-notes.md'}


@pytest.mark.parametrize('name', FILES[:3] + FILES[4:])
def test_nothing_goes_up_when_a_file_is_missing(run, name):
    done, said = run(lambda dist: (dist / name).unlink())
    assert done.returncode and said is None and '::error::' in done.stdout


def test_a_file_that_github_does_not_take(run):
    done, said = run(lambda dist: os.truncate(dist / FILES[0], 2 ** 31))
    assert done.returncode and said is None and 'larger' in done.stdout
