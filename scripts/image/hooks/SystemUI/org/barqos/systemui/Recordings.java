package org.barqos.systemui;

import android.content.Context;

import java.io.File;

/** frameworks/base 0020: a recording of the screen is written to the first folder that is there. The usual one was gone for a user until the
 * next start of the computer ("Failed to ensure /data/user_de/10/com.android.systemui/cache"), and no recording began. */
public final class Recordings {
    private Recordings() {}

    public static File folder(Context context) {
        File usual = context.getCacheDir();
        if (isGood(usual)) return usual;
        try {
            File own = ((Context) Context.class.getMethod("createCredentialProtectedStorageContext").invoke(context)).getCacheDir();
            if (isGood(own)) return own;
        } catch (ReflectiveOperationException e) {
            android.util.Log.w("BarqRecordings", "no other folder", e);
        }
        File shared = context.getExternalCacheDir();
        return isGood(shared) ? shared : usual;
    }

    private static boolean isGood(File folder) {
        return folder != null && (folder.isDirectory() || folder.mkdirs()) && folder.canWrite();
    }
}
