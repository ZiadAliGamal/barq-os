package org.barqos.wayland;

import java.util.HashSet;
import java.util.Set;

import org.lineageos.pcwayland.WindowHub;

/**
 * packages/apps/PcWayland 0015: "not responding" is said only of a program that does not respond. A window that was still there eight
 * seconds after a click on X was taken for one, also when the program had asked whether to save long before, or does not let itself be
 * closed. The bridge for X11 programs asks with the close whether the program takes its messages, and tells the answer with a name that
 * the window has for a moment, `org.barqos.answers/CLASS`. Everything runs on the main thread.
 */
public final class Answers {
    private static final String NAME = "org.barqos.answers/";
    private static final Set<Integer> CAME = new HashSet<>();

    private Answers() {
    }

    public static void asked(int window) {
        CAME.remove(window);
    }

    /** Whether the name of a window is no name but the answer of its program. */
    public static boolean is(int window, String name) {
        if (!name.startsWith(NAME)) return false;
        CAME.add(window);
        return true;
    }

    /** Whether the program of a window that is still there has answered. */
    public static boolean came(int window, WindowHub.Record record) {
        if (!CAME.remove(window)) return false;
        record.setCloseWatch(null);
        return true;
    }
}
