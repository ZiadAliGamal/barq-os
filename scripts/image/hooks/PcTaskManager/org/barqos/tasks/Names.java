package org.barqos.tasks;

/** packages/apps/PcTaskManager 0001: the system's own parts by the system's name. Their package names are older than it. */
public final class Names {
    private static final String[][] WORDS = {
        {"lineageos", "barqos"}, {"LineageOS", "BarqOS"}, {"lineage", "barq"}, {"Lineage", "Barq"}};

    private Names() {
    }

    /** A process, service or wakelock as the pages show it. */
    public static String shown(String name) {
        if (name == null) {
            return null;
        }
        for (String[] word : WORDS) {
            name = name.replace(word[0], word[1]);
        }
        return name;
    }

    /** The line under an app's name: whose app it is, for the system's own. */
    public static String maker(String name) {
        return name != null && name.matches("org\\.lineageos\\.[\\w.]+") ? "Barq OS" : shown(name);
    }
}
