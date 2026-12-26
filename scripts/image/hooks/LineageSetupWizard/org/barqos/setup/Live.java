package org.barqos.setup;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;

import org.lineageos.setupwizard.pc.LiveSession;

/** The USB stick starts on the desktop, without the setup. */
public final class Live {
    private Live() {}

    /**
     * Skipping the setup turns its home screen off, but does not find it while the person's storage is still locked. On a
     * slow computer or stick that is when it runs, and the setup showed anyway, at every press of the home key.
     */
    public static boolean leave(Activity setup) {
        if (!LiveSession.INSTANCE.skipSetup(setup)) return false;
        setup.getPackageManager().setComponentEnabledSetting(setup.getComponentName(),
                PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
        setup.startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        setup.finish();
        return true;
    }
}
