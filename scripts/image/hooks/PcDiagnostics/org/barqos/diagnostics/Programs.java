package org.barqos.diagnostics;

import android.app.ActivityThread;
import android.net.Uri;

import kotlin.jvm.functions.Function1;

import org.lineageos.pcdiagnostics.core.LogPart;

import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;

/**
 * packages/apps/PcDiagnostics 0004: the saved logs have what the Windows, Ubuntu and Mac programs left as well. They are in the container,
 * where only the App center gets (its Systems.kt). It goes through the same filter for private things as the rest.
 */
public final class Programs implements Function1<Object, Object> {
    private static final Uri LOG = Uri.parse("content://org.barqos.apps.systems/programs.txt");

    private Programs() {
    }

    public static List<Object> with(List<?> parts) {
        List<Object> all = new ArrayList<>(parts);
        all.add(new LogPart("programs.txt", false, new Programs()));
        return all;
    }

    @Override
    public Object invoke(Object out) {
        // What goes wrong is written into the file by who calls this.
        try (InputStream log = ActivityThread.currentApplication().getContentResolver().openInputStream(LOG)) {
            if (log == null) throw new FileNotFoundException(LOG.toString());
            byte[] part = new byte[1 << 16];
            int count;
            while ((count = log.read(part)) > 0) ((OutputStream) out).write(part, 0, count);
        } catch (IOException e) {
            throw Programs.<RuntimeException>as(e);
        }
        return null;
    }

    /** As it is: one of them says that the destination is full, and that ends all of it. */
    @SuppressWarnings("unchecked")
    private static <T extends Throwable> T as(Throwable e) throws T {
        throw (T) e;
    }
}
