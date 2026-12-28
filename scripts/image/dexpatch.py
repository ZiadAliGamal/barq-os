#!/usr/bin/env python3
"""Small, exact changes to compiled Android code, for a system image that was not built from source here.

A patch names a method and one instruction in it, and is refused unless that instruction is found exactly once. Nothing is
moved in the dex file: an instruction gets another of the same size, a text gets one of the same length. The checksum and
signature are made again. Each patch has the same change as source, in barq_device_pc_x86_64/patches, for source builds.
"""
import hashlib
import struct
import zlib

# Instruction sizes in 16-bit units by opcode, for walking a method (dex 039).
SIZES = [1] * 256
for ops, size in (((0x02, 0x05, 0x08, 0x13, 0x15, 0x16, 0x19, 0x1a, 0x1c, 0x1f, 0x20, 0x22, 0x23, 0x29), 2),
                  (range(0x2d, 0x3e), 2), (range(0x44, 0x6e), 2), (range(0x90, 0xb0), 2), (range(0xd0, 0xe3), 2), ((0xfe, 0xff), 2),
                  ((0x03, 0x06, 0x09, 0x14, 0x17, 0x1b, 0x24, 0x25, 0x26, 0x2a, 0x2b, 0x2c), 3), (range(0x6e, 0x73), 3),
                  (range(0x74, 0x79), 3), ((0xfc, 0xfd), 3), ((0xfa, 0xfb), 4), ((0x18,), 5)):
    for op in ops:
        SIZES[op] = size


class PatchError(Exception):
    pass


def uleb(data, at):
    value = shift = 0
    while True:
        byte = data[at]
        at += 1
        value |= (byte & 0x7f) << shift
        if byte < 0x80:
            return value, at
        shift += 7


class Dex:
    def __init__(self, data):
        self.data = bytearray(data)
        if self.data[:4] != b'dex\n' or self.data[4:7] not in (b'035', b'037', b'038', b'039', b'040'):
            raise PatchError(f'not a dex file this can read: {bytes(self.data[:8])!r}')
        head = struct.unpack_from('<20I', self.data, 32)
        (self.string_n, self.string_at, self.type_n, self.type_at, self.proto_n, self.proto_at, _, _, self.method_n, self.method_at,
         self.class_n, self.class_at) = head[6:18]

    def u32(self, at):
        return struct.unpack_from('<I', self.data, at)[0]

    def u16(self, at):
        return struct.unpack_from('<H', self.data, at)[0]

    def string(self, index):
        _, at = uleb(self.data, self.u32(self.string_at + 4 * index))
        # Modified UTF-8: a zero is written as c0 80, so that a real one ends the text.
        return self.data[at:self.data.index(0, at)].replace(b'\xc0\x80', b'\0').decode('utf-8', 'surrogatepass')

    def type(self, index):
        return self.string(self.u32(self.type_at + 4 * index))

    def proto(self, index):
        at = self.proto_at + 12 * index
        params = self.u32(at + 8)
        types = [self.type(self.u16(params + 4 + 2 * i)) for i in range(self.u32(params))] if params else []
        return f'({"".join(types)}){self.type(self.u32(at + 4))}'

    def method(self, index):
        """Lclass;->name(params)return"""
        at = self.method_at + 8 * index
        return f'{self.type(self.u16(at))}->{self.string(self.u32(at + 4))}{self.proto(self.u16(at + 2))}'

    def method_index(self, wanted):
        owner, name = wanted.split('->')[0], wanted.split('->')[1].split('(')[0]
        for i in range(self.method_n):
            at = self.method_at + 8 * i
            if self.type(self.u16(at)) == owner and self.string(self.u32(at + 4)) == name and self.method(i) == wanted:
                return i
        raise PatchError(f'no reference to {wanted}')

    def code(self, wanted):
        """Where the instructions of a method are: (offset, size in 16-bit units)."""
        owner = wanted.split('->')[0]
        for i in range(self.class_n):
            at = self.class_at + 32 * i
            if self.type(self.u32(at)) != owner:
                continue
            at = self.u32(at + 24)
            counts = []
            for _ in range(4):
                value, at = uleb(self.data, at)
                counts.append(value)
            for _ in range(counts[0] + counts[1]):
                _, at = uleb(self.data, at)
                _, at = uleb(self.data, at)
            for count in counts[2:]:
                index = 0
                for _ in range(count):
                    step, at = uleb(self.data, at)
                    _, at = uleb(self.data, at)
                    code, at = uleb(self.data, at)
                    index += step
                    if self.method(index) == wanted:
                        return code + 16, self.u32(code + 12)
        raise PatchError(f'no method {wanted}')

    def instructions(self, wanted):
        at, size = self.code(wanted)
        end = at + 2 * size
        while at < end:
            unit = self.u16(at)
            if unit in (0x0100, 0x0200, 0x0300):      # the tables of a switch or an array come after the code
                return
            yield at, unit & 0xff
            at += 2 * SIZES[unit & 0xff]

    def swap_static_call(self, method, old, new, registers):
        """invoke-static/range {..}, old -> invoke-static/range {first `registers` of them}, new."""
        old, new = self.method_index(old), self.method_index(new)
        found = [at for at, op in self.instructions(method) if op == 0x77 and self.u16(at + 2) == old]
        if len(found) != 1:
            raise PatchError(f'{method}: {len(found)} calls instead of one')
        self.data[found[0] + 1] = registers
        struct.pack_into('<H', self.data, found[0] + 2, new)

    def change_const4(self, method, old, new, before):
        """const/4 vX, old -> const/4 vX, new; the last one before a call to `before` that this call gets."""
        call, last, found = self.method_index(before), {}, []
        for at, op in self.instructions(method):
            if op == 0x12:
                last[self.data[at + 1] & 0xf] = at
            elif 0x6e <= op <= 0x72 or 0x74 <= op <= 0x78:
                if self.u16(at + 2) != call:
                    continue
                if op < 0x74:
                    # Up to five registers, four bits each; the fifth is beside their number.
                    words = self.u16(at + 4) | (self.data[at + 1] & 0xf) << 16
                    given = [words >> 4 * i & 0xf for i in range(self.data[at + 1] >> 4)]
                else:
                    given = range(self.u16(at + 4), self.u16(at + 4) + self.data[at + 1])
                constants = {last[register] for register in given if register in last and self.data[last[register] + 1] >> 4 == old & 0xf}
                if len(constants) > 1:
                    raise PatchError(f'{method}: {len(constants)} constants {old} for one call')
                found += constants
        if len(found) != 1:
            raise PatchError(f'{method}: {len(found)} constants instead of one')
        self.data[found[0] + 1] = (new & 0xf) << 4 | self.data[found[0] + 1] & 0xf

    def change_numbers(self, method, numbers):
        """Colors and other constants: {old: new}. A constant may be there once or several times, but not never."""
        left = set(numbers)
        for at, op in self.instructions(method):
            # const (0x14) and const-wide/32 (0x17) hold 32 bits, const-wide (0x18) holds 64
            if op not in (0x14, 0x17, 0x18):
                continue
            value = struct.unpack_from('<q' if op == 0x18 else '<I', self.data, at + 2)[0]
            if value in numbers:
                struct.pack_into('<q' if op == 0x18 else '<I', self.data, at + 2, numbers[value])
                left.discard(value)
        if left:
            raise PatchError(f'{method}: no {", ".join(hex(n) for n in left)}')

    def always_jump(self, method, after):
        """The first if-nez behind a call to `after` jumps in every case."""
        call, is_behind = self.method_index(after), False
        for at, op in self.instructions(method):
            if op in (0x6e, 0x70, 0x71) and self.u16(at + 2) == call:
                is_behind = True
            elif is_behind and op == 0x39:
                struct.pack_into('<H', self.data, at, 0x29)      # goto/16, with the same distance
                return
        raise PatchError(f'{method}: no jump behind {after}')

    def share_case(self, method, cases):
        """{one: other}: these cases of the method's only packed-switch go where the other case goes."""
        switches = [at for at, op in self.instructions(method) if op == 0x2b]
        if len(switches) != 1:
            raise PatchError(f'{method}: {len(switches)} switches')
        table = switches[0] + 2 * struct.unpack_from('<i', self.data, switches[0] + 2)[0]
        ident, size, first = struct.unpack_from('<HHi', self.data, table)
        if ident != 0x100 or any(not 0 <= case - first < size for pair in cases.items() for case in pair):
            raise PatchError(f'{method}: another kind of switch')
        for one, other in cases.items():
            target, = struct.unpack_from('<i', self.data, table + 8 + 4 * (other - first))
            struct.pack_into('<i', self.data, table + 8 + 4 * (one - first), target)

    def change_string(self, old, new):
        """A text for another of the same length that sorts to the same place."""
        if len(old) != len(new) or not (old + new).isascii():
            raise PatchError(f'the new text must have {len(old)} plain characters, not {len(new)}: {new}')
        found = [i for i in range(self.string_n) if self.string(i) == old]
        if len(found) != 1:
            raise PatchError(f'{len(found)} times instead of one: {old}')
        i = found[0]
        if i and self.string(i - 1) >= new or i + 1 < self.string_n and self.string(i + 1) <= new:
            raise PatchError(f'out of order: {self.string(i - 1)!r}, {new!r}, {self.string(i + 1)!r}')
        _, at = uleb(self.data, self.u32(self.string_at + 4 * i))
        self.data[at:at + len(new)] = new.encode()

    def finish(self):
        self.data[12:32] = hashlib.sha1(self.data[32:]).digest()
        struct.pack_into('<I', self.data, 8, zlib.adler32(self.data[12:]))
        return bytes(self.data)
