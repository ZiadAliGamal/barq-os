package org.barqos.server;

import android.util.Slog;

import java.lang.reflect.Field;

/**
 * With the numerals of Arabic, Persian and others, the system also wrote the number of a processor in them where it is a part
 * of a file's name (/sys/devices/system/cpu/cpu٧/...), and never found that file.
 */
public final class Digits {
    private Digits() {}

    /** For a KernelCpuSpeedReader that was just made. */
    public static void inPathOf(Object reader) {
        try {
            Field file = reader.getClass().getDeclaredField("mProcFile");
            file.setAccessible(true);
            StringBuilder path = new StringBuilder((String) file.get(reader));
            for (int i = 0; i < path.length(); i++) {
                int digit = Character.digit(path.charAt(i), 10);
                if (digit >= 0) path.setCharAt(i, (char) ('0' + digit));
            }
            file.set(reader, path.toString());
        } catch (ReflectiveOperationException e) {
            Slog.i("Digits", "The files with the speeds of the processor stay unread: " + e);
        }
    }
}
