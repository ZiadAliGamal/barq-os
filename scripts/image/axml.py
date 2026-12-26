#!/usr/bin/env python3
"""Small changes in an app's compiled XML files: permissions more, another type of a foreground service, support for
right-to-left languages, other names, elements that go."""
import struct

from dexpatch import PatchError

POOL, IDS, START, END = 0x0001, 0x0180, 0x0102, 0x0103
UTF8 = 0x100
TEXT, FLAG = 0x03, 0x12      # types of an attribute's value
ANDROID = 'http://schemas.android.com/apk/res/android'
SUPPORTS_RTL = 0x010103af
NONE = 0xffffffff


class Document:
    def __init__(self, data):
        kind, header, size = struct.unpack_from('<HHI', data)
        if kind != 0x0003 or size != len(data):
            raise PatchError('not a compiled XML file')
        self.chunks, at = [], header
        while at < size:
            length = struct.unpack_from('<I', data, at + 4)[0]
            self.chunks.append(bytearray(data[at:at + length]))
            at += length
        if self.kind(self.chunks[0]) != POOL:
            raise PatchError('no strings')
        self.read_strings(self.chunks[0])

    @staticmethod
    def kind(chunk):
        return struct.unpack_from('<H', chunk)[0]

    # ---- strings

    def read_strings(self, chunk):
        _, header, _, count, styles, self.flags, start, _ = struct.unpack_from('<HHIIIIII', chunk)
        if styles:
            raise PatchError('styled strings')
        self.strings = []
        for i in range(count):
            at = start + struct.unpack_from('<I', chunk, header + 4 * i)[0]
            if self.flags & UTF8:
                _, at = self.length8(chunk, at)
                size, at = self.length8(chunk, at)
                self.strings.append(chunk[at:at + size].decode())
            else:
                size = struct.unpack_from('<H', chunk, at)[0]
                at += 2
                if size & 0x8000:
                    size, at = (size & 0x7fff) << 16 | struct.unpack_from('<H', chunk, at)[0], at + 2
                self.strings.append(chunk[at:at + 2 * size].decode('utf-16-le'))

    @staticmethod
    def length8(chunk, at):
        size = chunk[at]
        return ((size & 0x7f) << 8 | chunk[at + 1], at + 2) if size & 0x80 else (size, at + 1)

    def write_strings(self):
        offsets, body = b'', b''
        for text in self.strings:
            offsets += struct.pack('<I', len(body))
            wide = text.encode('utf-16-le')
            if self.flags & UTF8:
                narrow = text.encode()
                body += b''.join(struct.pack('>H', 0x8000 | n) if n > 0x7f else bytes([n]) for n in (len(wide) // 2, len(narrow)))
                body += narrow + b'\0'
            else:
                size = len(wide) // 2
                body += (struct.pack('<HH', 0x8000 | size >> 16, size & 0xffff) if size > 0x7fff else struct.pack('<H', size)) + wide + b'\0\0'
        body += b'\0' * (-len(body) % 4)
        start = 28 + len(offsets)
        self.chunks[0] = bytearray(struct.pack('<HHIIIIII', POOL, 28, start + len(body), len(self.strings), 0, self.flags & UTF8,
                                               start, 0) + offsets + body)

    def index(self, text):
        if text not in self.strings:
            self.strings.append(text)
        return self.strings.index(text)

    # ---- elements

    def name(self, chunk):
        return self.strings[struct.unpack_from('<I', chunk, 20)[0]]

    def attributes(self, chunk):
        """{name: where its raw value, type and data are}"""
        start, size, count = struct.unpack_from('<HHH', chunk, 24)
        found = {}
        for i in range(count):
            at = 16 + start + i * size
            found[self.strings[struct.unpack_from('<I', chunk, at + 4)[0]]] = at + 8
        return found

    def text(self, chunk, attribute):
        """The value of an attribute that is a text, else None."""
        at = self.attributes(chunk).get(attribute)
        return None if at is None or chunk[at + 7] != TEXT else self.strings[struct.unpack_from('<I', chunk, at + 8)[0]]

    def add_permissions(self, *names):
        """<uses-permission>, each after the last one that is there and made like it."""
        rows = [i for i, c in enumerate(self.chunks) if self.kind(c) == START and self.name(c) == 'uses-permission']
        if not rows:
            raise PatchError('no uses-permission to go by')
        there = {self.text(self.chunks[i], 'name') for i in rows}
        plain = [i for i in rows if len(self.attributes(self.chunks[i])) == 1]
        last = rows[-1] + 1
        for name in names:
            if name in there:
                continue
            row, end = bytearray(self.chunks[plain[-1]]), bytearray(self.chunks[plain[-1] + 1])
            at, value = self.attributes(row)['name'], self.index(name)
            struct.pack_into('<I', row, at, value)
            struct.pack_into('<I', row, at + 8, value)
            self.chunks[last + 1:last + 1] = [row, end]
            last += 2

    def right_to_left(self):
        """android:supportsRtl="true" for the app: without it, its pages stay left to right in Arabic."""
        app = next(c for c in self.chunks if self.kind(c) == START and self.name(c) == 'application')
        if at := self.attributes(app).get('supportsRtl'):
            struct.pack_into('<I', app, at + 8, NONE)
            return
        name = self.index('supportsRtl')
        ids = next((c for c in self.chunks if self.kind(c) == IDS), None)
        if ids is None or len(ids) // 4 - 2 > name:
            raise PatchError('no table of attributes to add one to')
        # The table goes with the texts by their number: the ones in between are no attributes.
        ids += bytes(4 * (name - (len(ids) // 4 - 2))) + struct.pack('<I', SUPPORTS_RTL)
        struct.pack_into('<I', ids, 4, len(ids))
        start, size, count = struct.unpack_from('<HHH', app, 24)
        known = struct.unpack(f'<{len(ids) // 4 - 2}I', ids[8:])

        def number(i):
            text = struct.unpack_from('<I', app, 16 + start + i * size + 4)[0]
            return known[text] if text < len(known) and known[text] else NONE

        # Android looks attributes up in the order of their numbers.
        place = next((i for i in range(count) if number(i) > SUPPORTS_RTL), count)
        at = 16 + start + place * size
        app[at:at] = struct.pack('<IIIHBBI', self.index(ANDROID), name, NONE, 8, 0, FLAG, NONE).ljust(size, b'\0')
        struct.pack_into('<I', app, 4, len(app))
        struct.pack_into('<H', app, 28, count + 1)
        for special in (30, 32, 34):
            index = struct.unpack_from('<H', app, special)[0]
            if index > place:
                struct.pack_into('<H', app, special, index + 1)

    def reword(self, old, new):
        """A name in every text that has it."""
        if not any(old in text for text in self.strings):
            raise PatchError(f'no {old}')
        self.strings = [text.replace(old, new) for text in self.strings]

    def foreground_type(self, service, old, new):
        found = [c for c in self.chunks if self.kind(c) == START and self.name(c) == 'service' and self.text(c, 'name') == service]
        at = self.attributes(found[0]).get('foregroundServiceType') if len(found) == 1 else None
        if at is None or struct.unpack_from('<I', found[0], at + 8)[0] != old:
            raise PatchError(f'{service}: not a foreground service of type {old}')
        struct.pack_into('<I', found[0], at + 8, new)

    def numbers(self, element, **changes):
        """Attributes of the one element that has all of these numbers: name=(now, then)."""
        def number(chunk, name):
            at = self.attributes(chunk).get(name)
            return None if at is None else struct.unpack_from('<I', chunk, at + 8)[0]

        found = [c for c in self.chunks if self.kind(c) == START and self.name(c) == element
                 and all(number(c, name) == now & NONE for name, (now, _) in changes.items())]
        if len(found) != 1:
            raise PatchError(f'{len(found)} times <{element}> with {", ".join(changes)}')
        for name, (_, then) in changes.items():
            struct.pack_into('<I', found[0], self.attributes(found[0])[name] + 8, then & NONE)

    def remove(self, element, attribute, value):
        """An element with everything in it."""
        found = [i for i, c in enumerate(self.chunks) if self.kind(c) == START and self.name(c) == element
                 and self.text(c, attribute) == value]
        if len(found) != 1:
            raise PatchError(f'{len(found)} times <{element} {attribute}="{value}">')
        end, depth = found[0], 0
        while True:
            depth += {START: 1, END: -1}.get(self.kind(self.chunks[end]), 0)
            end += 1
            if not depth:
                break
        del self.chunks[found[0]:end]

    def finish(self):
        self.write_strings()
        body = b''.join(self.chunks)
        return struct.pack('<HHI', 0x0003, 8, 8 + len(body)) + body
