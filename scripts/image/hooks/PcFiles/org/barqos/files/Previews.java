package org.barqos.files;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Size;

import kotlin.jvm.functions.Function2;

import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.util.Locale;
import java.util.Map;

/** packages/apps/PcFiles 0006: programs for Windows show their own picture, as they do on Windows. */
public final class Previews implements Function2<File, Size, Bitmap> {
    private static final Previews PROGRAMS = new Previews();

    private Previews() {
    }

    /** What makes the picture of a file of KIND at PATH, or null for one without. */
    public static Object maker(Map<?, ?> known, Object kind, String path) {
        String name = path.toLowerCase(Locale.ROOT);
        return name.endsWith(".exe") || name.endsWith(".scr") ? PROGRAMS : known.get(kind);
    }

    @Override
    public Bitmap invoke(File file, Size size) {
        try (RandomAccessFile open = new RandomAccessFile(file, "r")) {
            byte[] ico = ProgramIcon.of(open, size.getWidth());
            return ico == null ? null : BitmapFactory.decodeByteArray(ico, 0, ico.length);
        } catch (IOException | RuntimeException none) {
            return null;
        }
    }
}
