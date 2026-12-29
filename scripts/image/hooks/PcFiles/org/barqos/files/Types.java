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
                return more(extension);
        }
    }

    /** packages/apps/PcFiles 0005: kinds that Files does not know, so that "Open with" has the programs for them. */
    private static String more(String extension) {
        for (int i = 0; i < MORE.length; i += 2) {
            if ((" " + MORE[i] + " ").contains(" " + extension + " ")) return MORE[i + 1];
        }
        return null;
    }

    private static final String[] MORE = {
        "flv", "video/x-flv", "vob mpe", "video/mpeg", "mts m2ts", "video/mp2t", "ogv", "video/ogg", "rm rmvb", "application/vnd.rn-realmedia",
        "asf", "video/x-ms-asf", "divx", "video/x-msvideo", "3g2", "video/3gpp2", "f4v", "video/mp4",
        "ape", "audio/x-ape", "aif aiff", "audio/x-aiff", "mka", "audio/x-matroska", "m3u m3u8", "audio/x-mpegurl", "ac3", "audio/ac3",
        "psd", "image/vnd.adobe.photoshop", "xcf", "image/x-xcf", "djvu djv", "image/vnd.djvu", "eps ps ai", "application/postscript",
        "cr2 nef arw", "image/x-dcraw", "dwg", "image/vnd.dwg", "dxf", "image/vnd.dxf",
        "docm", "application/vnd.ms-word.document.macroenabled.12", "dotx", "application/vnd.openxmlformats-officedocument.wordprocessingml.template",
        "xlsm", "application/vnd.ms-excel.sheet.macroenabled.12", "xlsb", "application/vnd.ms-excel.sheet.binary.macroenabled.12",
        "ppsx", "application/vnd.openxmlformats-officedocument.presentationml.slideshow", "pps", "application/vnd.ms-powerpoint",
        "chm", "application/vnd.ms-htmlhelp", "mobi", "application/x-mobipocket-ebook", "cbz", "application/vnd.comicbook+zip",
        "cbr", "application/vnd.comicbook-rar", "torrent", "application/x-bittorrent", "ics", "text/calendar", "vcf", "text/x-vcard",
        "cab", "application/vnd.ms-cab-compressed", "lzh lha", "application/x-lha", "img", "application/x-raw-disk-image",
    };

    /**
     * packages/apps/PcFiles 0005: what "Open with" calls a program for Windows or Mac. Files knows them as programs of the Linux part, which
     * runs them; ID is that of their entry there.
     */
    public static String named(String shown, String id, String label) {
        String entry = id.substring(id.indexOf('/') + 1);
        if (entry.startsWith("windows-")) return label + " (Windows)";
        if (entry.startsWith("mac-")) return label + " (Mac)";
        return shown;
    }

    /**
     * packages/apps/PcFiles 0004: a double click on one of them does not ask which app opens it. Apps for all files of a computer, such as
     * those of the Linux part, are there too as soon as it is turned on. What the person chose for good stays.
     */
    public static void direct(Context context, Intent open) {
        String type = open.getType();
        if (open.getComponent() != null || type == null || !isProgram(type)) return;
        ResolveInfo now = context.getPackageManager().resolveActivity(open, PackageManager.MATCH_DEFAULT_ONLY);
        if (now != null && "android".equals(now.activityInfo.packageName)) open.setClassName("org.barqos.apps", "org.barqos.apps.OpenActivity");
    }

    private static boolean isProgram(String type) {
        for (String extension : new String[] {"exe", "msi", "deb", "dmg", "pkg"}) {
            if (type.equals(of(Map.of(), extension))) return true;
        }
        return false;
    }
}
