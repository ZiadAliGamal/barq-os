package org.barqos.setup;

import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.icu.text.TimeZoneFormat;
import android.icu.text.TimeZoneNames;
import android.util.TimeUtils;

import org.lineageos.setupwizard.pc.PcSetupViewModel;
import org.lineageos.setupwizard.pc.backend.ZoneRow;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.TimeZone;

/** packages/apps/SetupWizard 0009: what goes with the country of a language, until the person chooses something else. */
public final class Places {
    private static final Set<String> NOWHERE = new HashSet<>(Arrays.asList("GMT", "UTC", "Etc/GMT", "Etc/UTC"));
    private static final Set<String> OWNERS = new HashSet<>();
    private static String followed = "";

    private Places() {
    }

    /** A language was chosen: the time zone of a country that has only one, and the word for the owner of the computer. */
    public static void follow(PcSetupViewModel setup, Context context, String tag) {
        Locale locale = Locale.forLanguageTag(tag);
        List<String> zones = zones(locale);
        if (zones.size() == 1 && (NOWHERE.contains(setup.getZoneId()) || followed.equals(setup.getZoneId()))) {
            followed = zones.get(0);
            setup.chooseZone(followed);
        }
        OWNERS.add(owner(context, Locale.ENGLISH));
        if (setup.getName().trim().isEmpty() || OWNERS.contains(setup.getName())) {
            String owner = owner(context, locale);
            OWNERS.add(owner);
            setup.setName(owner);
        }
        // Which numerals? The App center knows whether there is something to ask.
        try {
            context.startActivity(new Intent("org.barqos.apps.action.DIGITS").setPackage("org.barqos.apps").putExtra("language", tag)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK));
        } catch (ActivityNotFoundException e) {
            // It is asked when the language has changed.
        }
    }

    /** The zones of one's country first. The list has one for each time in the world, and not one of every country. */
    public static List<ZoneRow> nearFirst(List<ZoneRow> all) {
        Locale locale = Locale.getDefault();
        List<String> zones = zones(locale);
        List<ZoneRow> near = new ArrayList<>(), rest = new ArrayList<>();
        for (ZoneRow row : all) {
            (zones.contains(row.getId()) ? near : rest).add(row);
        }
        // By its city: the only zone of a country is in the list as "Eastern European Standard Time", if at all.
        if (zones.size() == 1 || near.isEmpty()) {
            near.clear();
            for (String id : zones) {
                int offset = TimeZone.getTimeZone(id).getOffset(System.currentTimeMillis());
                String name = TimeZoneNames.getInstance(locale).getExemplarLocationName(id);
                near.add(new ZoneRow(id, name == null ? id : name, TimeZoneFormat.getInstance(locale).formatOffsetLocalizedGMT(offset), offset));
            }
        }
        near.addAll(rest);
        return near;
    }

    private static List<String> zones(Locale locale) {
        List<String> zones = locale.getCountry().isEmpty() ? null : TimeUtils.getTimeZoneIdsForCountryCode(locale.getCountry());
        return zones == null ? Collections.emptyList() : zones;
    }

    private static String owner(Context context, Locale locale) {
        Configuration configuration = new Configuration(context.getResources().getConfiguration());
        configuration.setLocale(locale);
        Context there = context.createConfigurationContext(configuration);
        int id = there.getResources().getIdentifier("owner_name", "string", "android");
        return id == 0 ? "" : there.getString(id);
    }
}
