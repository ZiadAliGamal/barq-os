package org.barqos.installer;

import android.os.SystemClock;
import java.io.IOException;
import org.lineageos.pcinstaller.PackageDownload;

/**
 * packages/apps/PcInstaller 0010: a broken connection does not end the download of an update. After a rest it goes on where it
 * stopped.
 */
public final class Patience {
    /** So many breaks in a row that brought nothing, some minutes: then it gives up, and the button goes on with it. */
    private static final int IDLE_TRIES = 30;
    private static final long LONGEST_REST_MS = 10_000;
    private static final String NOT_THERE = "HTTP 404";

    private Patience() {
    }

    public static void fetch(PackageDownload download) throws IOException {
        int idle = 0;
        while (true) {
            long before = download.file.length();
            try {
                download.fetch();
                return;
            } catch (IOException e) {
                idle = download.file.length() > before ? 0 : idle + 1;
                if (download.cancel.isCancelled || idle == IDLE_TRIES || NOT_THERE.equals(e.getMessage())) {
                    throw e;
                }
            }
            rest(download, Math.min((idle + 1) * 1000L, LONGEST_REST_MS));
        }
    }

    /** Ends early when the person cancels. */
    private static void rest(PackageDownload download, long ms) {
        long end = SystemClock.elapsedRealtime() + ms;
        while (!download.cancel.isCancelled && SystemClock.elapsedRealtime() < end) {
            SystemClock.sleep(200);
        }
    }
}
