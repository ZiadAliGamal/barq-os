package org.barqos.wayland;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.List;

import org.lineageos.pcwayland.core.CatalogJson;

/** packages/apps/PcWayland 0011: the list of all programs is read once, and again when it has changed. */
public final class Catalog {
    private static String sState;
    private static List<?> sList;

    private Catalog() {
    }

    public static synchronized List<?> read(File file) {
        String state = file.getPath() + " " + file.lastModified() + " " + file.length();
        if (state.equals(sState)) return sList;
        String text = "";
        try {
            text = new String(Files.readAllBytes(file.toPath()), "UTF-8");
        } catch (IOException e) {
            // Not there before the first program is. One that is there and cannot be read now is asked for again.
            if (file.exists()) state = null;
        }
        sList = CatalogJson.INSTANCE.read(text);
        sState = state;
        return sList;
    }
}
