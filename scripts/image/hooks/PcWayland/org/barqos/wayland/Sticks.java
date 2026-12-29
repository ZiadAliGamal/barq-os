package org.barqos.wayland;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * packages/apps/PcWayland 0017: a file on a USB drive or a memory card opens in Linux, Windows and Mac programs where it is. The container
 * has the drive in its /media, by the name that Android has for it; until now the file was copied into the storage first, a film of
 * gigabytes as well.
 */
public final class Sticks {
    private static final Pattern PLACE = Pattern.compile("/storage/([0-9A-Fa-f]+(?:-[0-9A-Fa-f]+)+|[0-9A-Fa-f]{16})/(.+)");

    private Sticks() {
    }

    /** Where the container has PATH, or null for a file that is not on such a drive. */
    public static String inside(String path) {
        Matcher place = PLACE.matcher(path);
        if (!place.matches() || ("/" + place.group(2) + "/").contains("/../")) return null;
        return "/media/" + place.group(1) + "/" + place.group(2);
    }
}
