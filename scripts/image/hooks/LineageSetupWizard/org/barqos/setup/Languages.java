package org.barqos.setup;

import org.lineageos.setupwizard.pc.backend.LanguageRow;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** The list of languages on the setup's language page. */
public final class Languages {
    private static final String[] FIRST = {"ar-EG", "en-US"};

    private Languages() {}

    /**
     * Arabic and English first, and every language with its name in the language on the screen beside its own, so a
     * search finds "Arabic" as well as "العربية".
     */
    public static List<LanguageRow> arrange(List<LanguageRow> rows) {
        List<LanguageRow> arranged = new ArrayList<>(rows.size());
        for (String tag : FIRST) {
            for (LanguageRow row : rows) if (tag.equals(row.getTag())) arranged.add(withName(row));
        }
        for (LanguageRow row : rows) {
            if (!tagIsFirst(row.getTag())) arranged.add(withName(row));
        }
        return arranged;
    }

    private static boolean tagIsFirst(String tag) {
        for (String first : FIRST) if (first.equals(tag)) return true;
        return false;
    }

    private static LanguageRow withName(LanguageRow row) {
        String here = Locale.forLanguageTag(row.getTag()).getDisplayName();
        if (here.isEmpty() || here.equalsIgnoreCase(row.getName())) return row;
        // Isolated, so that the row runs in the direction of the page and not of its first word.
        return new LanguageRow(row.getTag(), "\u2068" + row.getName() + "\u2069  \u00b7  " + here);
    }
}
