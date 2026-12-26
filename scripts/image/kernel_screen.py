#!/usr/bin/env python3
"""Barq OS' logo and colors on the kernel's crash screen, and its name in the kernel, without building the kernel again.

  scripts/image/kernel_screen.py KERNEL OUT --keys KEYS  a finished kernel (bzImage). KEYS: this build's key (kernel_names.py)
  scripts/image/kernel_screen.py --source PATCH          the same in kernel/patches/0007-drm-panic-..., to build from source
  scripts/image/kernel_screen.py --art                   print the art

The base's kernel draws a screen of its own when it stops (kernel/patches/0007-drm-panic-...): a picture in purple and
orange characters, what happened, and where to report it. This opens the compressed kernel inside the bzImage, changes the
art, the colors, the address and the names in place, and packs it again in the same room. Every change checks what it replaces,
so on another kernel this stops instead of guessing. The result has to be signed again. Needs the zstd program and Pillow.
barq_device_pc_x86_64/patches has the same change for a kernel built from source, made with --source.
"""
import argparse
import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernel_names  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ICON = ROOT / 'assets/branding/barq_icon_b.png'
RAMP = ' .`:-~+=<>i?1tfjxnvzYUJ0OZmwqdbkhaoM#W&8%B@$'
OLD_ADDRESS = b'github.com/mateusseiboth/android_device_pc_x86_64/issues'
ADDRESS = b'github.com/ZiadAliGamal/barq-os/issues'

BIG, SMALL = (60, 46), (43, 33)      # the two sizes of the art: lines, and how many of them the logo takes

# name: (upstream's, ours). The title stays red.
COLORS = {
    'background': (0x0b031b, 0x0f172a), 'text': (0xe6e0f5, 0xe2e8f0), 'labels': (0xb094ff, 0x38bdf8),
    'reason': (0xf59836, 0x67e8f9), 'log': (0x9a93b0, 0x94a3b8), 'line': (0x301782, 0x2563eb), 'marks': (0xffc85a, 0xfbbf24),
}
# The art's gradient: from the top to the bottom. Red may only grow: the compiler divides it without a sign.
OLD_TOP, OLD_BOTTOM = (0xc2, 0x9b, 0xff), (0xf5, 0x98, 0x36)
TOP, BOTTOM = (0x22, 0xd3, 0xee), (0x25, 0x63, 0xeb)


def die(text):
    raise SystemExit(f'kernel_screen: {text}')


def art(rows, tall):
    """The B monogram in `tall` lines of characters, in the middle of `rows`."""
    from PIL import Image
    icon = Image.open(ICON).convert('RGBA')
    icon = icon.crop(icon.getchannel('A').point(lambda v: 255 * (v > 128)).getbbox())
    wide = round(tall * 2 * icon.width / icon.height)       # a character is twice as tall as it is wide
    small = icon.resize((wide, tall), Image.LANCZOS)
    lines = []
    for y in range(tall):
        line = ''
        for x in range(wide):
            r, g, b, a = small.getpixel((x, y))
            light = (0.45 + 0.55 * (0.3 * r + 0.59 * g + 0.11 * b) / 200) * a / 255
            line += RAMP[min(len(RAMP) - 1, int(light * (len(RAMP) - 1) + (x * 7 + y * 13) % 5 / 5))] if a > 24 else ' '
        lines.append(line.rstrip().encode())
    above = (rows - tall) // 2
    return [b''] * above + lines + [b''] * (rows - tall - above)


class Kernel:
    """The kernel proper, unpacked: an ELF file whose addresses can be looked up."""

    def __init__(self, data):
        self.data = bytearray(data)
        at, = struct.unpack_from('<Q', data, 32)
        count, = struct.unpack_from('<H', data, 56)
        parts = [struct.unpack_from('<IIQQQQQQ', data, at + 56 * i) for i in range(count)]
        self.parts = [(p[2], p[3], p[5]) for p in parts if p[0] == 1]

    def address(self, offset):
        return next(a + offset - o for o, a, size in self.parts if o <= offset < o + size)

    def offset(self, address):
        return next(o + address - a for o, a, size in self.parts if a <= address < a + size)

    def find(self, what, start=0, end=None):
        return [m.start() for m in re.finditer(re.escape(what), self.data[start:end or len(self.data)])] if not start else \
            [start + m.start() for m in re.finditer(re.escape(what), bytes(self.data[start:end or len(self.data)]))]

    def once(self, what, start=0, end=None):
        found = self.find(what, start, end)
        if len(found) != 1:
            die(f'{len(found)} times instead of one: {what[:40]!r}')
        return found[0]


def tables(kernel, lines):
    """Where the pointers to the lines of the art are: the one run of so many texts, a little after the title."""
    title = kernel.once(b'KERNEL PANIC\0')
    run = []
    for at in range(title + 13 + -(title + 13) % 8, title + 0x1000, 8):
        address, = struct.unpack_from('<Q', kernel.data, at)
        try:
            start = kernel.offset(address)
        except StopIteration:
            is_text = False
        else:
            text = bytes(kernel.data[start:start + 200]).split(b'\0')[0]
            is_text = 0 < len(text) < 160 and all(32 <= c < 127 for c in text)
        if is_text:
            run.append(at)
        elif len(run) >= lines:
            break
        else:
            run = []
    if len(run) != lines:
        die(f'the art has {len(run)} lines instead of {lines}')
    return run


def redraw(kernel, first, rows, tall):
    """Our art in place of one array: the longest of ours goes where the longest of theirs was."""
    slots = []
    for i in range(rows):
        start = kernel.offset(struct.unpack_from('<Q', kernel.data, first + 8 * i)[0])
        slots.append((kernel.data.index(0, start) - start, start))
    lines = art(rows, tall)
    for (room, start), row in zip(sorted(slots, reverse=True), sorted(range(rows), key=lambda i: -len(lines[i]))):
        if len(lines[row]) > room:
            die(f'a line of the art has {len(lines[row])} characters and there is room for {room}')
        kernel.data[start:start + room] = lines[row].ljust(room, b'\0')
        struct.pack_into('<Q', kernel.data, first + 8 * row, kernel.address(start))


def recolor(kernel, code, table):
    """The colors are constants in the drawing code and in the table of marked log lines, all inside these two ranges."""
    for name, (old, new) in COLORS.items():
        places = [at for start, end in (code, table) for at in kernel.find(struct.pack('<I', old), start, end)]
        if not places or len(places) > 8:
            die(f'{name}: {len(places)} places')
        for at in places:
            struct.pack_into('<I', kernel.data, at, new)

    def swap(old, new):
        at = kernel.once(old, *code)
        if len(old) != len(new):
            die('an instruction would change its size')
        kernel.data[at:at + len(old)] = new

    i32 = lambda value: struct.pack('<i', value)        # noqa: E731
    i8 = lambda value: struct.pack('<b', value)         # noqa: E731
    # out |= (from + (to - from) * row / rows) << shift, as the compiler wrote it: lea first(%rax), and a step for each row
    swap(b'\x8d\xb0' + i32(OLD_TOP[2]), b'\x8d\xb0' + i32(TOP[2]))
    swap(b'\x8d\xb8' + i32(OLD_TOP[1] << 8), b'\x8d\xb8' + i32(TOP[1] << 8))
    swap(b'\x44\x8d\x80' + i32(OLD_TOP[0] << 16), b'\x44\x8d\x80' + i32(TOP[0] << 16))
    swap(b'\x41\x83\xc5' + i8(OLD_BOTTOM[0] - OLD_TOP[0]) + b'\x41\x83\xc7' + i8(OLD_BOTTOM[1] - OLD_TOP[1]),
         b'\x41\x83\xc5' + i8(BOTTOM[0] - TOP[0]) + b'\x41\x83\xc7' + i8(BOTTOM[1] - TOP[1]))
    swap(b'\x05' + i32(OLD_BOTTOM[2] - OLD_TOP[2]), b'\x05' + i32(BOTTOM[2] - TOP[2]))


def change(kernel):
    first = tables(kernel, BIG[0] + SMALL[0])[0]
    redraw(kernel, first, *BIG)
    redraw(kernel, first + BIG[0] * 8, *SMALL)
    background = kernel.once(struct.pack('<I', COLORS['background'][0]))
    recolor(kernel, (background - 0x400, background + 0x2000), (first, first + 0x800))
    at = kernel.once(OLD_ADDRESS + b'\0')
    kernel.data[at:at + len(OLD_ADDRESS)] = ADDRESS.ljust(len(OLD_ADDRESS), b'\0')


def change_source(text):
    """The same in the patch that adds the screen to the kernel's source. It keeps its number of lines."""
    def once(old, new):
        nonlocal text
        if text.count(old) != 1:
            die(f'{text.count(old)} times instead of one: {old!r}')
        text = text.replace(old, new)

    names = {'background': 'BACKGROUND', 'text': 'TEXT', 'labels': 'LABEL', 'reason': 'REASON', 'log': 'LOG', 'line': 'RULE',
             'marks': 'LOG_MARK'}
    colors = [(names[name], *pair) for name, pair in COLORS.items()]
    colors += [('ART_TOP', int.from_bytes(OLD_TOP), int.from_bytes(TOP)), ('ART_BOTTOM', int.from_bytes(OLD_BOTTOM), int.from_bytes(BOTTOM))]
    for name, old, new in colors:
        text, count = re.subn(rf'(#define PC_{name}\s+)0x{old:06x}\b', rf'\g<1>0x{new:06x}', text)
        if count != 1:
            die(f'PC_{name}: {count} times')
    once(OLD_ADDRESS.decode(), ADDRESS.decode())
    for array, size in (('pc_art_big', BIG), ('pc_art_small', SMALL)):
        rows = ''.join('+\t"{}",\n'.format(line.decode().replace('?', '\\?')) for line in art(*size))
        text, count = re.subn(rf'({array}\[\] = \{{\n)(?:\+\t".*",\n){{{size[0]}}}(?=\+\}};)', lambda m: m[1] + rows, text)
        if count != 1:
            die(f'{array}: not as expected')
    once('the log in colors and a capybara', 'the log in colors and the logo')
    once('a capybara drawn with text', 'the logo drawn with text')
    once('LineageOS for PCs: what happened', 'Barq OS: what happened')
    once('worth more than the capybara', 'worth more than the logo')
    once('The biggest capybara', 'The biggest logo')
    once('The capybara of the "pc" panic screen', "Barq OS' B on the \"pc\" panic screen")
    return text


def unpack(data):
    done = subprocess.run(['zstd', '-dcq'], input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return done.stdout


def pack(data):
    return subprocess.run(['zstd', '-22', '--ultra', '-cq'], input=data, stdout=subprocess.PIPE, check=True).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kernel', type=Path, nargs='?')
    ap.add_argument('out', type=Path, nargs='?')
    ap.add_argument('--keys', type=Path)
    ap.add_argument('--source', type=Path)
    ap.add_argument('--art', action='store_true')
    a = ap.parse_args()
    if a.art:
        print(b'\n'.join(art(*BIG)).decode())
        return
    if a.source:
        a.source.write_text(change_source(a.source.read_text()))
        return
    if not a.out or not a.keys:
        ap.error('KERNEL, OUT and --keys')
    image = bytearray(a.kernel.read_bytes())
    if image[0x202:0x206] != b'HdrS':
        die(f'{a.kernel} is not a bzImage')
    setup, (offset, length) = image[0x1f1] or 4, struct.unpack_from('<II', image, 0x248)
    start = (setup + 1) * 512 + offset
    room = length - 4       # the last four bytes are the unpacked size
    if image[start:start + 4] != b'\x28\xb5\x2f\xfd':
        die('the kernel inside is not packed with zstd')
    size, = struct.unpack_from('<I', image, start + room)
    kernel = Kernel(unpack(bytes(image[start:start + room])))
    if len(kernel.data) != size:
        die(f'unpacked to {len(kernel.data)} bytes instead of {size}')
    change(kernel)
    kernel_names.change(kernel, a.keys)
    kernel_names.change_header(image)
    packed = pack(bytes(kernel.data))
    if len(packed) > room:
        die(f'{len(packed) - room} bytes too large')
    # The kernel's own unpacker stops at the end of the zstd frame, whatever comes after it.
    image[start:start + room] = packed.ljust(room, b'\0')
    a.out.write_bytes(image)
    print(f'{a.out}: {len(packed)} of {room} bytes used')


if __name__ == '__main__':
    sys.exit(main())
