#!/usr/bin/env python3
"""What start_test.py takes for a good start, with a computer that is only pretended.

  python3 -m pytest scripts/image/test_start_test.py
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import start_test as st  # noqa: E402

THROUGH = b"[   40.1] init: processing action (sys.boot_completed=1 && sys.x=1) from (/init.rc:9)\n"
ENDS = b"[   40.2] init: Service 'zygote' (pid 512) received signal 6\n"
WIDTH, HEIGHT = 300, 200


class Screen:
    """Shows what its state says, and changes that with the keys as the desktop does."""

    def __init__(self, *broken):
        self.broken, self.state, self.shown = broken, 'desktop', 0

    def ask(self, command, filename):
        self.shown += 1
        part = {'desktop': 0, 'menu': 0.2, 'settings': 0.5}[self.state]
        if 'moves' in self.broken:
            part = self.shown % 2 * 0.5
        rows = bytearray()
        for y in range(HEIGHT):
            for x in range(WIDTH):
                rows += b'\0\0\0' if 'empty' in self.broken else b'\xff\xff\xff' if y < part * HEIGHT else bytes((x % 200, y, 90))
        Path(filename).write_bytes(b'P6\n%d %d\n255\n' % (WIDTH, HEIGHT) + rows)

    def key(self, *names):
        for name in names:
            state = {'meta_l': 'menu', 'esc': 'desktop', ('meta_l', 'i'): 'settings'}[name]
            if name not in self.broken:
                self.state = state


class Start(unittest.TestCase):
    def test_what_ends_before_the_start_is_through_does_not_count(self):
        self.assertEqual(st.ended_after_start(ENDS + THROUGH + b'[ 41.0] init: Service \'bootanim\' (pid 9) exited with status 0\n'), [])

    def test_what_ends_right_after_that_counts(self):
        # Both lines may come between two looks at the log.
        self.assertEqual(len(st.ended_after_start(THROUGH + ENDS)), 1)

    def answers(self, *broken):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(st.time, 'sleep'):
            return st.answers(Screen(*broken), Path(folder), 0.2)[0]

    def test_a_desktop_that_answers(self):
        self.assertIsNone(self.answers())

    def test_what_is_wrong_is_said(self):
        for broken, text in (('empty', 'empty'), ('moves', 'rest'), ('meta_l', 'does not open'), ('esc', 'does not close'), (('meta_l', 'i'), 'settings')):
            self.assertIn(text, self.answers(broken) or '')


if __name__ == '__main__':
    unittest.main()
