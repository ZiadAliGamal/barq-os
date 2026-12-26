package org.barqos.launcher;

import android.content.ComponentName;

import com.android.launcher3.EncryptionType;
import com.android.launcher3.Item;
import com.android.launcher3.Launcher;
import com.android.launcher3.LauncherModel.ModelUpdateTask;
import com.android.launcher3.LauncherPrefs;
import com.android.launcher3.Utilities;
import com.android.launcher3.model.AddToDesktopTask;
import com.android.launcher3.model.AllAppsList;
import com.android.launcher3.model.BgDataModel;
import com.android.launcher3.model.DesktopAppsCleanup;
import com.android.launcher3.model.ModelTaskController;
import com.android.launcher3.model.data.AppInfo;

import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Arrays;

/** The icons on a new desktop. */
public final class DesktopIcons implements ModelUpdateTask {
    private static final ComponentName INSTALL =
            new ComponentName("org.lineageos.pcinstaller", "org.lineageos.pcinstaller.InstallEntry");
    private static final Item ADDED =
            LauncherPrefs.nonRestorableItem("pc_desktop_install_added", false, EncryptionType.DEVICE_PROTECTED);

    private static String spoken;

    /** The desktop was just made with its first icons: the clean-up after earlier versions would take them away again. */
    public static void keepFirst(LauncherPrefs prefs) {
        prefs.put(DesktopAppsCleanup.PREF_DESKTOP_APPS_CLEARED, true);
    }

    /** Started from the USB stick, the desktop gets the installer's icon, once. */
    public static void addInstaller(Launcher launcher) {
        if (Utilities.isDesktopFormFactor(launcher) && isLive()) {
            launcher.mModel.enqueueModelUpdateTask(new DesktopIcons());
        }
    }

    /**
     * packages/apps/Launcher3 0007: the names under the icons in the language that the system speaks now. The launcher makes them again
     * when it hears that the language has changed, but on a busy computer that comes before its own texts have.
     */
    public static void speakTheLanguage(Launcher launcher) {
        String now = launcher.getResources().getConfiguration().getLocales().toLanguageTags();
        String before = spoken;
        spoken = now;
        if (before != null && !before.equals(now)) launcher.mModel.forceReload("language");
    }

    /** The start menu of the USB stick passes pc.live=1. */
    private static boolean isLive() {
        try {
            String line = new String(Files.readAllBytes(Paths.get("/proc/cmdline")));
            return Arrays.asList(line.trim().split("\\s+")).contains("pc.live=1");
        } catch (Exception e) {
            return false;
        }
    }

    @Override
    public void execute(ModelTaskController controller, BgDataModel model, AllAppsList apps) {
        LauncherPrefs prefs = LauncherPrefs.get(controller.getContext());
        if (prefs.has(ADDED)) return;
        for (Object app : apps.data) {
            if (!INSTALL.equals(((AppInfo) app).componentName)) continue;
            new AddToDesktopTask((AppInfo) app).execute(controller, model, apps);
            prefs.put(ADDED, true);
            return;
        }
    }
}
