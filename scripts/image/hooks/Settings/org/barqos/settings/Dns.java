package org.barqos.settings;

import android.content.Context;
import android.net.ConnectivitySettingsManager;

import com.android.settings.R;

/**
 * packages/apps/Settings 0003: the system has room for one name of a private DNS provider. The person's own waits here while
 * Cloudflare's is there.
 */
public final class Dns {
    private static final String PREFERENCES = "private_dns", KEY_OWN_HOSTNAME = "own_hostname";

    private Dns() {
    }

    /** The name that the person entered, also while Cloudflare's is in use. */
    public static String own(Context context) {
        String hostname = ConnectivitySettingsManager.getPrivateDnsHostname(context);
        if (!context.getString(R.string.private_dns_hostname_cloudflare).equals(hostname)) {
            return hostname;
        }
        return context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE).getString(KEY_OWN_HOSTNAME, "");
    }

    /** Before Cloudflare's name takes its place. */
    public static void keep(Context context) {
        context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE).edit().putString(KEY_OWN_HOSTNAME, own(context)).apply();
    }
}
