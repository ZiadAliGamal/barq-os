#!/usr/bin/env python3
"""Starts an ISO in a virtual computer, as from a USB stick, and waits until the system has started and stays up.

  scripts/image/start_test.py BarqOS-....iso [--firmware uefi|bios] [--minutes 30] [--pictures FOLDER]

It chooses "debug: serial console, kernel log" in the start menu, whose log says what the system does. Good is: the menu comes, the kernel
starts, Android says that it is through (sys.boot_completed), none of what it cannot do without ends again from that moment on, the
desktop stays the same picture, and it answers: the start menu opens and closes, and the settings open. Needs qemu-system-x86_64 (and
OVMF for uefi); /dev/kvm makes it ten times faster.
"""
import argparse
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

# What the log says, in this order, and what that means.
MILESTONES = (
    (re.compile(rb'Linux version \S+'), 'the kernel starts'),
    (re.compile(rb'pc-init: .*starting Android'), 'the system is found on the drive'),
    (re.compile(rb"starting service 'zygote'"), 'Android starts'),
    (re.compile(rb'processing action \(sys\.boot_completed=1'), 'Android is through with its start'),
)
# Without these there is no desktop: they may not end once it is there.
NEEDED = rb'zygote|surfaceflinger|servicemanager|system_server|vold|keystore2|vendor\.hwcomposer[^\']*|vendor\.graphics\.allocator[^\']*'
ENDED = re.compile(rb"Service '(" + NEEDED + rb")' \(pid \d+\)[^\n]*(exited with status|received signal)[^\n]*")
PANIC = re.compile(rb'Kernel panic[^\n]*')
# Which part of the screen may change while nothing happens, and which part has to when the start menu (16%) or the settings (26%) open.
STILL, MENU, WINDOW = 0.03, 0.08, 0.2
OVMF = [('/usr/share/OVMF/OVMF_CODE_4M.fd', '/usr/share/OVMF/OVMF_VARS_4M.fd'), ('/usr/share/OVMF/OVMF_CODE.fd', '/usr/share/OVMF/OVMF_VARS.fd')]


class Monitor:
    """QEMU's own connection for commands."""

    def __init__(self, path):
        for _ in range(100):
            try:
                self.socket = socket.socket(socket.AF_UNIX)
                self.socket.connect(str(path))
                break
            except OSError:
                time.sleep(0.1)
        self.file = self.socket.makefile('rw')
        self.file.readline()
        self.ask('qmp_capabilities')

    def ask(self, command, **arguments):
        self.file.write(json.dumps({'execute': command, 'arguments': arguments}) + '\n')
        self.file.flush()
        while True:
            answer = json.loads(self.file.readline())
            if 'event' not in answer:
                return answer

    def key(self, *names):
        """One after the other; several at once are given together, as ('meta_l', 'i')."""
        for name in names:
            self.ask('send-key', keys=[{'type': 'qcode', 'data': each} for each in ([name] if isinstance(name, str) else name)])
            time.sleep(0.2)


def picture(monitor, folder, name):
    """Keeps what the screen shows as a PNG, and returns some of its points, one color each."""
    raw = folder / f'{name}.ppm'
    monitor.ask('screendump', filename=str(raw))
    time.sleep(1)
    data = raw.read_bytes()
    raw.unlink()
    head = re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s', data)
    width, height = int(head[1]), int(head[2])
    rows = data[head.end():]
    lines = b''.join(b'\0' + rows[y * width * 3:(y + 1) * width * 3] for y in range(height))
    def part(kind, content):
        return struct.pack('>I', len(content)) + kind + content + struct.pack('>I', zlib.crc32(kind + content))
    (folder / f'{name}.png').write_bytes(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>2I5B', width, height, 8, 2, 0, 0, 0)) +
                                         part(b'IDAT', zlib.compress(lines, 6)) + part(b'IEND', b''))
    # Every 97th: that goes into no usual width, so the points lie all over the picture.
    return [rows[i:i + 3] for i in range(0, len(rows) - 2, 3 * 97)]


def changed(one, other):
    """Which part of the screen looks different, from 0 to 1. The clock and a blinking line are next to nothing."""
    if len(one) != len(other):
        return 1.0
    return sum(any(abs(a - b) > 24 for a, b in zip(*points)) for points in zip(one, other)) / max(1, len(one))


def until(seconds, look):
    """Looks again and again, for so many seconds at most, until that is true."""
    end = time.time() + seconds
    while not (result := look()) and time.time() < end:
        time.sleep(1)
    return result


def ended_after_start(log):
    """What of that which the desktop needs ended after Android had said that it is through, up to the end of the log."""
    through = MILESTONES[-1][0].search(log)
    return [found[0].decode(errors='replace') for found in ENDED.finditer(log, through.end() if through else 0)]


def answers(monitor, folder, patience):
    """Uses the desktop as a person does. Returns what is wrong with it, or None, and how much of the screen each step changed. A step may
    take so many seconds."""
    parts = []

    def step(name, right):
        """Waits until the part of the screen that differs from the desktop is right."""
        def look():
            part = changed(desktop, picture(monitor, folder, name))
            parts[-1:] = [f'{name} {part:.1%}']
            return right(part)
        parts.append('')
        return until(patience, look)

    # A start that never ends has pictures as well, but they move, and so do windows that open again and again.
    end = time.time() + patience
    while True:
        desktop = picture(monitor, folder, 'desktop')
        time.sleep(10)
        part = changed(desktop, picture(monitor, folder, 'later'))
        parts[:] = [f'by itself {part:.1%}']
        if part < STILL:
            break
        if time.time() > end:
            return 'the desktop does not come to rest', parts
    if len(set(desktop)) < 50:
        return f'the screen stays empty ({len(set(desktop))} colors)', parts
    monitor.key('meta_l')
    if not step('start-menu', lambda part: part >= MENU):
        return 'the start menu does not open', parts
    monitor.key('esc')
    if not step('closed', lambda part: part < STILL):
        return 'the start menu does not close', parts
    monitor.key(('meta_l', 'i'))
    if not step('settings', lambda part: part >= WINDOW):
        return 'the settings do not open', parts
    return None, parts


def start(iso, firmware, folder, menu_seconds):
    # The width of the screen has to be a multiple of 16: this graphics card of QEMU's shows others aslant.
    has_kvm = Path('/dev/kvm').exists()
    command = ['qemu-system-x86_64', '-machine', 'q35,vmport=off', '-accel', 'kvm' if has_kvm else 'tcg,thread=multi', '-cpu', 'host' if has_kvm else 'max,-smap',
               '-smp', '4' if has_kvm else '2', '-m', '6144' if has_kvm else '4300', '-display', 'none', '-device', 'virtio-vga,xres=1280,yres=800',
               '-device', 'qemu-xhci', '-device', 'usb-tablet', '-device', 'usb-kbd',
               '-drive', f'file={iso},format=raw,if=none,id=stick,readonly=on', '-device', 'usb-storage,drive=stick,bootindex=0',
               '-netdev', 'user,id=net', '-device', 'virtio-net-pci,netdev=net',
               '-serial', f'file:{folder / "log.txt"}', '-qmp', f'unix:{folder / "monitor"},server,nowait']
    if firmware == 'uefi':
        code, variables = next(pair for pair in OVMF if Path(pair[0]).exists())
        shutil.copyfile(variables, folder / 'variables.fd')
        command += ['-drive', f'if=pflash,format=raw,readonly=on,file={code}', '-drive', f'if=pflash,format=raw,file={folder / "variables.fd"}']
    computer = subprocess.Popen(command)
    monitor = Monitor(folder / 'monitor')
    # Down to the last entry, for as long as the menu may need to come: that stops its clock as well. The help is the last one, the
    # network the one before, then the entry with the log.
    end = time.time() + menu_seconds
    while time.time() < end:
        monitor.key('down')
        time.sleep(0.5)
    picture(monitor, folder, 'menu')
    monitor.key('up', 'up', 'ret')
    return computer, monitor


def say(text, kind='notice'):
    # On GitHub it stands on the page of the run.
    print(f'::{kind}::{text}' if os.environ.get('GITHUB_ACTIONS') else text, flush=True)


def stop(text):
    say(text, 'error')
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('iso', type=Path)
    ap.add_argument('--firmware', choices=('uefi', 'bios'), default='uefi')
    ap.add_argument('--minutes', type=float, default=30, help='how long the start may take')
    ap.add_argument('--stays', type=float, default=3, help='for how many minutes it has to stay up after that')
    ap.add_argument('--patience', type=float, default=60, help='seconds that the start menu and the settings may take')
    ap.add_argument('--menu', type=float, default=40, help='seconds until the start menu is there for sure')
    ap.add_argument('--pictures', type=Path, default=Path('start-test'), help='where the pictures and the log go')
    a = ap.parse_args()
    a.pictures.mkdir(parents=True, exist_ok=True)
    for old in a.pictures.iterdir():
        old.unlink()
    began = time.time()
    computer, monitor = start(a.iso, a.firmware, a.pictures.resolve(), a.menu)
    log = a.pictures / 'log.txt'
    try:
        for number, (sign, meaning) in enumerate(MILESTONES):
            while not sign.search(log.read_bytes()):
                panic = PANIC.search(log.read_bytes())
                if panic or computer.poll() is not None or time.time() - began > a.minutes * 60:
                    picture(monitor, a.pictures, 'end') if computer.poll() is None else None
                    print(log.read_bytes()[-6000:].decode(errors='replace'))
                    stop(f'{a.firmware}: it does not come so far that {meaning}' + (f': {panic[0].decode(errors="replace")}' if panic else ''))
                time.sleep(1)
            print(f'{a.firmware}: {meaning}, after {time.time() - began:.0f} s', flush=True)
        took = time.time() - began - a.menu
        time.sleep(a.stays * 60)
        wrong, parts = answers(monitor, a.pictures.resolve(), a.patience)
        parts = 'changed on the screen: ' + ', '.join(parts)
        # Asked last, so that it also says what the start menu and the settings brought down.
        if ended := ended_after_start(log.read_bytes()):
            stop(f'{a.firmware}: it does not stay up: ' + '; '.join(ended[:5]))
        if wrong:
            stop(f'{a.firmware}: {wrong} ({parts})')
        say(f'{a.firmware}: {a.iso.name} was through with its start after {took:.0f} s and stayed up for {a.stays:g} minutes. The desktop is there, '
            f'and the start menu and the settings open ({parts})')
    finally:
        computer.kill()


if __name__ == '__main__':
    main()
