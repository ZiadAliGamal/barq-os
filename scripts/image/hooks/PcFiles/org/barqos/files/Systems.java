package org.barqos.files;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.util.Log;

import org.lineageos.pcfiles.core.Place;
import org.lineageos.pcfiles.core.PlaceKind;
import org.lineageos.pcfiles.core.ShareConnection;
import org.lineageos.pcfiles.shares.ShareManager;

import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * packages/apps/PcFiles 0007: the files of Windows, Ubuntu and Mac beside those of Android. The App center says in the settings which of
 * them are on (its Systems.kt), and has a server for their files; here they are network folders that nobody has to set up, among the devices.
 */
public final class Systems {
    private static final String TAG = "BarqSystems", SETTING = "barq_systems", ID = "barq-", USER = "barq", HOST = "127.0.0.1";
    private static final Uri APP_CENTER = Uri.parse("content://org.barqos.apps.systems");
    private static final String[] SYSTEMS = {"windows", "Windows", "ubuntu", "Ubuntu", "mac", "Mac"};

    private Systems() {
    }

    /** The saved network folders, read once when the app starts, with those of now. */
    public static SharedPreferences shares(Context context, String name, int mode) {
        SharedPreferences saved = context.getSharedPreferences(name, mode);
        try {
            String setting = Settings.Secure.getString(context.getContentResolver(), SETTING);
            List<String> there = Arrays.asList(setting == null ? new String[0] : setting.split(" "));
            String before = saved.getString("connections", "");
            StringBuilder now = new StringBuilder();
            for (int i = 0; i < SYSTEMS.length; i += 2) {
                if (!there.contains(SYSTEMS[i])) continue;
                String line = lineOf(before, ID + SYSTEMS[i]);
                add(now, line != null ? line : String.join("\t", ID + SYSTEMS[i], "WEBDAV", SYSTEMS[i + 1], HOST, "0", "/" + SYSTEMS[i], USER, "", "0", "0"));
            }
            for (String line : before.split("\n")) {
                if (!line.isEmpty() && !line.startsWith(ID)) add(now, line);
            }
            if (!now.toString().equals(before)) saved.edit().putString("connections", now.toString()).commit();
        } catch (RuntimeException e) {
            Log.w(TAG, "the systems", e);
        }
        return saved;
    }

    private static String lineOf(String lines, String id) {
        for (String line : lines.split("\n")) {
            if (line.startsWith(id + "\t")) return line;
        }
        return null;
    }

    private static void add(StringBuilder lines, String line) {
        if (lines.length() > 0) lines.append('\n');
        lines.append(line);
    }

    /** Before one is opened: its server runs, and this is the way to it. Not on the main thread. */
    public static ShareConnection ready(ShareManager shares, ShareConnection to) {
        if (!to.id.startsWith(ID)) return to;
        try {
            // Ubuntu may have to start first: the row turns until then, and what comes after this takes it back.
            Set<Object> working = new HashSet<>((Set<?>) shares.working.getValue());
            working.add(to.id);
            shares.working.setValue(working);
            Bundle way = shares.app.getContentResolver().call(APP_CENTER, "way", null, null);
            if (way == null) return to;
            String password = way.getString("password");
            ShareConnection now = new ShareConnection(to.id, to.protocol, to.name, HOST, way.getInt("port"), to.path, USER, "", false, false);
            shares.repository.save(now, password);
            return now;
        } catch (RuntimeException e) {
            Log.w(TAG, to.id, e);
            return to;
        }
    }

    /** Whether a place belongs into a section of the side bar, which goes by kinds. */
    public static boolean isIn(Set<?> kinds, Object place) {
        Place it = (Place) place;
        return kinds.contains(it.share != null && it.share.id.startsWith(ID) ? PlaceKind.VOLUME : it.kind);
    }
}
