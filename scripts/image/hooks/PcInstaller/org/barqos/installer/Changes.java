package org.barqos.installer;

import android.app.ActivityThread;
import android.content.SharedPreferences;
import android.os.SystemProperties;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.lineageos.pcinstaller.core.FlowEvent;
import org.lineageos.pcinstaller.core.InstallError;

/**
 * packages/apps/PcInstaller 0012: an update brings only what changed. The list has, beside the whole system, a package for each of
 * the versions before it with the blocks that are new since then; the install service puts the system together from the installed
 * one and these, and checks all of it.
 */
public final class Changes {
    private static final String OFFERED = "offered";
    private static final String FAILED = "failed";

    private Changes() {
    }

    /** "system" of the list, with the package for the running version in the place of the whole one when there is one. */
    public static Object choose(Object system) {
        try {
            Map<Object, Object> all = system instanceof Map ? (Map<Object, Object>) system : null;
            Object changes = all == null ? null : all.get("changes");
            if (!(changes instanceof List)) {
                return system;
            }
            String running = SystemProperties.get("ro.system.build.date.utc", "");
            for (Object one : (List<?>) changes) {
                Map<?, ?> entry = (Map<?, ?>) one;
                String url = String.valueOf(entry.get("url"));
                if (!running.equals(String.valueOf(entry.get("from"))) || url.equals(kept().getString(FAILED, ""))) {
                    continue;
                }
                Map<Object, Object> chosen = new HashMap<>(all);
                for (String key : new String[] {"url", "size", "sha256"}) {
                    chosen.put(key, entry.get(key));
                }
                kept().edit().putString(OFFERED, url).apply();
                return chosen;
            }
            kept().edit().remove(OFFERED).apply();
        } catch (RuntimeException e) {
            // The whole system it is.
        }
        return system;
    }

    /** An update that could not be put together, for whatever reason but missing room: the next time all of it is downloaded. */
    public static void on(FlowEvent event) {
        if (event instanceof FlowEvent.InstallFailed && ((FlowEvent.InstallFailed) event).error != InstallError.NO_ROOM) {
            kept().edit().putString(FAILED, kept().getString(OFFERED, "")).apply();
        }
    }

    private static SharedPreferences kept() {
        return ActivityThread.currentApplication().getSharedPreferences("changes", 0);
    }
}
