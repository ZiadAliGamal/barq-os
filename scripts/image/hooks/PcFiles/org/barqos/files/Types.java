package org.barqos.files;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;

import java.util.Map;

/** packages/apps/PcFiles 0003: programs for Windows, Linux and Mac have a type, so that a double click opens them in the App center. */
public final class Types {
    private Types() {
    }

    /** The type that Files knows for an extension, or ours. */
    public static String of(Map<?, ?> known, String extension) {
        Object type = known.get(extension);
        if (type != null) {
            return (String) type;
        }
        switch (extension) {
            case "exe":
                return "application/x-msdos-program";
            case "msi":
                return "application/x-msi";
            case "deb":
                return "application/vnd.debian.binary-package";
            case "dmg":
                return "application/x-apple-diskimage";
            case "pkg":
                return "application/vnd.apple.installer+xml";
            default:
                return null;
        }
    }

    /**
     * packages/apps/PcFiles 0004: a double click on one of them does not ask which app opens it. Apps for all files of a computer, such as
     * those of the Linux part, are there too as soon as it is turned on. What the person chose for good stays.
     */
    public static void direct(Context context, Intent open) {
        String type = open.getType();
        if (open.getComponent() != null || type == null || !isProgram(type)) return;
        ResolveInfo now = context.getPackageManager().resolveActivity(open, PackageManager.MATCH_DEFAULT_ONLY);
        if (now != null && "android".equals(now.activityInfo.packageName)) open.setPackage("org.barqos.apps");
    }

    private static boolean isProgram(String type) {
        for (String extension : new String[] {"exe", "msi", "deb", "dmg", "pkg"}) {
            if (type.equals(of(Map.of(), extension))) return true;
        }
        return false;
    }
}
