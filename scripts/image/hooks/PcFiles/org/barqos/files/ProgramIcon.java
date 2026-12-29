package org.barqos.files;

import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * packages/apps/PcFiles 0006: the picture that a Windows program has inside. A program keeps it in its resources, a tree of kinds, names and
 * languages: kind 14 lists the sizes of a picture, kind 3 has each of them. Files come from anywhere, so every place in one is checked.
 */
public final class ProgramIcon {
    private static final int ICON = 3, GROUP = 14, MOST = 4 << 20;
    private final RandomAccessFile file;
    private final long length;
    private final int[][] sections;
    private final long resources;

    private ProgramIcon(RandomAccessFile file) throws IOException {
        this.file = file;
        length = file.length();
        ByteBuffer dos = read(0, 64);
        if (dos.getShort(0) != 0x5a4d) throw new IOException("no program");
        long at = dos.getInt(60) & 0xffffffffL;
        ByteBuffer head = read(at, 24);
        if (head.getInt(0) != 0x4550) throw new IOException("no program for Windows");
        int count = head.getShort(6) & 0xffff, optional = head.getShort(20) & 0xffff;
        if (count > 96) throw new IOException("sections");
        ByteBuffer more = read(at + 24, optional);
        int folders = more.getShort(0) == 0x20b ? 112 : 96;
        if (optional < folders + 24) throw new IOException("no resources");
        int place = more.getInt(folders + 16);
        ByteBuffer table = read(at + 24 + optional, count * 40);
        sections = new int[count][];
        for (int i = 0; i < count; i++) sections[i] = new int[] {table.getInt(i * 40 + 12), table.getInt(i * 40 + 16), table.getInt(i * 40 + 20)};
        if (place == 0) throw new IOException("no resources");
        resources = offset(place);
    }

    /** An .ico with the one size that fits SIZE best, or null. */
    public static byte[] of(RandomAccessFile file, int size) throws IOException {
        ProgramIcon program = new ProgramIcon(file);
        ByteBuffer group = program.resource(GROUP, -1);
        if (group == null || group.limit() < 6) return null;
        int count = Math.min(group.getShort(4) & 0xffff, (group.limit() - 6) / 14), best = -1;
        long rank = Long.MAX_VALUE;
        for (int i = 0; i < count; i++) {
            int at = 6 + i * 14, width = group.get(at) & 0xff, bits = group.getShort(at + 6) & 0xffff;
            if (width == 0) width = 256;
            // The next larger one, else the largest; of one size the one with the most colors.
            long its = (width >= size ? width - size : 100000L - width) * 64 - Math.min(bits, 32);
            if (its < rank) {
                rank = its;
                best = at;
            }
        }
        if (best < 0) return null;
        ByteBuffer image = program.resource(ICON, group.getShort(best + 12) & 0xffff);
        if (image == null) return null;
        ByteBuffer ico = ByteBuffer.allocate(22 + image.limit()).order(ByteOrder.LITTLE_ENDIAN);
        ico.putShort((short) 0).putShort((short) 1).putShort((short) 1);
        for (int i = 0; i < 8; i++) ico.put(group.get(best + i));
        ico.putInt(image.limit()).putInt(22).put(image.array());
        return ico.array();
    }

    private ByteBuffer resource(int kind, int name) throws IOException {
        long at = entry(resources, kind);
        if (at >= 0) at = entry(at, name);
        if (at >= 0) at = entry(at, -1);
        if (at < 0) return null;
        ByteBuffer place = read(at, 8);
        return read(offset(place.getInt(0)), place.getInt(4));
    }

    /** What stands under ID in the folder at AT, or the first there is for -1. */
    private long entry(long at, int id) throws IOException {
        ByteBuffer head = read(at, 16);
        int count = (head.getShort(12) & 0xffff) + (head.getShort(14) & 0xffff);
        ByteBuffer all = read(at + 16, Math.min(count, 4096) * 8);
        for (int i = 0; i + 8 <= all.limit(); i += 8) {
            if (id == -1 || all.getInt(i) == id) return resources + (all.getInt(i + 4) & 0x7fffffffL);
        }
        return -1;
    }

    private long offset(int address) throws IOException {
        for (int[] section : sections) {
            long inside = (address & 0xffffffffL) - (section[0] & 0xffffffffL);
            if (inside >= 0 && inside < (section[1] & 0xffffffffL)) return (section[2] & 0xffffffffL) + inside;
        }
        throw new IOException("outside");
    }

    private ByteBuffer read(long at, int size) throws IOException {
        if (size < 0 || size > MOST || at < 0 || at + size > length) throw new IOException("cut off");
        byte[] bytes = new byte[size];
        file.seek(at);
        file.readFully(bytes);
        return ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
    }
}
