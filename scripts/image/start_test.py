#!/usr/bin/env python3
"""Starts an ISO in a virtual computer, as from a USB stick, and waits until the system has started and stays up.

  scripts/image/start_test.py BarqOS-....iso [--firmware uefi|bios] [--minutes 30] [--pictures FOLDER]

It chooses "debug: serial console, kernel log" in the start menu, whose log says what the system does. Good is: the menu comes, the kernel
starts, Android says that it is through (sys.boot_completed), none of what it cannot do without ends again within the next minutes, and
the screen shows something. Needs qemu-system-x86_64 (and OVMF for uefi); /dev/kvm makes it ten times faster.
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
        for name in names:
            self.ask('send-key', keys=[{'type': 'qcode', 'data': name}])
            time.sleep(0.2)


def picture(monitor, folder, name):
    """Keeps what the screen shows as a PNG, and says how many colors that has."""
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
    return len({rows[i:i + 3] for i in range(0, len(rows), 3 * 97)})


def start(iso, firmware, folder, menu_seconds):
    has_kvm = Path('/dev/kvm').exists()
    command = ['qemu-system-x86_64', '-machine', 'q35,vmport=off', '-accel', 'kvm' if has_kvm else 'tcg,thread=multi', '-cpu', 'host' if has_kvm else 'max,-smap',
               '-smp', '4' if has_kvm else '2', '-m', '6144' if has_kvm else '4300', '-display', 'none', '-device', 'virtio-vga,xres=1366,yres=768',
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
        up_to = len(log.read_bytes())
        time.sleep(a.stays * 60)
        colors = picture(monitor, a.pictures, 'desktop')
        ended = [m[0].decode(errors='replace') for m in ENDED.finditer(log.read_bytes()[up_to:])]
        if ended:
            stop(f'{a.firmware}: it does not stay up: ' + '; '.join(ended[:5]))
        if colors < 50:
            stop(f'{a.firmware}: the screen stays empty ({colors} colors)')
        say(f'{a.firmware}: {a.iso.name} was through with its start after {took:.0f} s, stayed up for {a.stays:g} minutes, and shows {colors} colors')
    finally:
        computer.kill()


if __name__ == '__main__':
    main()
