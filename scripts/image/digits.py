"""Puts barq_vendor_pc_ui/digits in front of the place where Android's text library gives a word its glyphs.

libminikin.so calls minikin::LayoutPiece's constructor through its table of functions of other libraries, as it does with all that it
shows to others. This turns that one entry to barq_layout_piece() of libbarqdigits.so, which calls the constructor in its turn. Nothing
moves: the two new names take the place of the name of a function that only prints a layout for its developers and that nobody calls,
and the line that asks for the new library takes the place of one that is there twice.
"""
import struct

LIBRARY, FUNCTION = b'libbarqdigits.so', b'barq_layout_piece'
CONSTRUCTOR = b'_ZN7minikin11LayoutPieceC1ERKNS_14U16StringPieceERKNS_5RangeEbRKNS_12MinikinPaintENS_15StartHyphenEditENS_13EndHyphenEditEPNS_13LayoutContextE'
UNUSED = b'_ZN7minikin5debug8toStringERKNS_11LayoutPieceE'
NEEDED, STRTAB, SYMTAB, RELA, JMPREL, PLTRELSZ, FLAGS, VERSYM, FLAGS_1 = 1, 5, 6, 7, 23, 2, 30, 0x6ffffff0, 0x6ffffffb
BIND_NOW, NOW = 8, 1
GLOBAL_FUNCTION = 1 << 4 | 2


class Elf:
    def __init__(self, data):
        self.data = bytearray(data)
        assert data[:4] == b'\x7fELF' and data[5] == 1
        self.is_64 = data[4] == 2
        self.word = '<Q' if self.is_64 else '<I'
        self.symbol = struct.Struct('<IBBHQQ' if self.is_64 else '<IIIBBH')
        at, size, count = (struct.unpack_from('<Q', data, 32)[0], 56, struct.unpack_from('<H', data, 56)[0]) if self.is_64 else \
            (struct.unpack_from('<I', data, 28)[0], 32, struct.unpack_from('<H', data, 44)[0])
        self.segments = []
        for i in range(count):
            if self.is_64:
                kind, _, offset, address, _, length = struct.unpack_from('<IIQQQQ', data, at + i * size)
            else:
                kind, offset, address, _, length = struct.unpack_from('<IIIII', data, at + i * size)
            self.segments.append((kind, offset, address, length))
        _, offset, _, length = next(s for s in self.segments if s[0] == 2)
        width = 16 if self.is_64 else 8
        pair = '<qQ' if self.is_64 else '<iI'
        self.lines = []  # of the dynamic section: (where, tag, value)
        for where in range(offset, offset + length, width):
            tag, value = struct.unpack_from(pair, data, where)
            self.lines.append((where, tag & 0xffffffff, value))
            if not tag:
                break

    def value(self, tag):
        return next(v for _, t, v in self.lines if t == tag)

    def place(self, address):
        return next(o + address - a for kind, o, a, length in self.segments if kind == 1 and a <= address < a + length)

    def text(self, offset):
        at = self.place(self.value(STRTAB)) + offset
        return bytes(self.data[at:self.data.index(0, at)])

    def symbols(self):
        # They end where the next table begins.
        start = self.place(self.value(SYMTAB))
        others = [self.place(v) for _, t, v in self.lines if t in (STRTAB, VERSYM, 0x6ffffef5, RELA, JMPREL, 17, 0x60000011)]
        end = min(o for o in others if o > start)
        return [(at, self.symbol.unpack_from(self.data, at)) for at in range(start, end - self.symbol.size + 1, self.symbol.size)]


def patch(data):
    elf = Elf(data)
    symbols = elf.symbols()
    names = {}
    for number, (at, entry) in enumerate(symbols):
        names.setdefault(elf.text(entry[0]), []).append((number, at, entry))
    (number, at, unused), = names[UNUSED]
    constructor, = {n for n, _, _ in names[CONSTRUCTOR]}

    # Another name could be the end of this one, and use its letters.
    start = unused[0]
    end = start + len(UNUSED) + 1
    used = [e[0] for n, (_, e) in enumerate(symbols) if n != number] + [v for _, t, v in elf.lines if t in (NEEDED, 14)]
    assert not any(start <= u < end for u in used)
    letters = (FUNCTION + b'\0' + LIBRARY + b'\0').ljust(end - start, b'\0')
    assert len(letters) == end - start
    where = elf.place(elf.value(STRTAB)) + start
    elf.data[where:where + len(letters)] = letters

    # It becomes a function of another library.
    entry = (start, GLOBAL_FUNCTION, 0, 0, 0, 0) if elf.is_64 else (start, 0, 0, GLOBAL_FUNCTION, 0, 0)
    elf.symbol.pack_into(elf.data, at, *entry)
    versions = [v for _, t, v in elf.lines if t == VERSYM]
    if versions:
        struct.pack_into('<H', elf.data, elf.place(versions[0]) + 2 * number, 1)

    # The entry in the table of functions.
    table, size = elf.place(elf.value(JMPREL)), elf.value(PLTRELSZ)
    form, shift = (struct.Struct('<QQq'), 32) if elf.is_64 else (struct.Struct('<II'), 8)
    turned = 0
    for at in range(table, table + size, form.size):
        fields = list(form.unpack_from(elf.data, at))
        if fields[1] >> shift == constructor:
            fields[1] = number << shift | fields[1] & ((1 << shift) - 1)
            form.pack_into(elf.data, at, *fields)
            turned += 1
    assert turned == 1

    # "Look up everything at the start" is there in the old form and in the new one, and Android does it anyway.
    assert elf.value(FLAGS) == BIND_NOW and elf.value(FLAGS_1) == NOW
    line = next(w for w, t, _ in elf.lines if t == FLAGS)
    struct.pack_into('<QQ' if elf.is_64 else '<II', elf.data, line, NEEDED, start + len(FUNCTION) + 1)
    return bytes(elf.data)
