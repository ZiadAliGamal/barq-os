package org.barqos.server;

import android.Manifest;
import android.app.AppGlobals;
import android.content.pm.IPackageManager;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.os.RemoteException;
import android.util.Slog;

import com.android.server.net.NetworkPolicyManagerService;

import java.util.Arrays;

/**
 * frameworks/base 0008: an app that does not ask for the internet is kept from all networks when it is installed. During an update,
 * for an app without its code, or from a drive that is not there yet, the answer can be "no" for one that does ask, and the
 * ban stayed for good. It is only put on what the app itself says, is marked as ours, and goes when the permission is there.
 */
public final class Networks {
    private static final int REJECT_ALL = 0x40000, OURS = 0x40000000;
    private static final int UIDS_OF_A_USER = 100000;

    private Networks() {
    }

    /** An app was installed or updated. */
    public static void check(NetworkPolicyManagerService service, int uid, boolean hasInternet) {
        int policy = service.getUidPolicy(uid);
        if (hasInternet) {
            if ((policy & OURS) != 0) {
                Slog.i("NetworkPolicy", "uid " + uid + " asks for INTERNET now");
                service.removeUidPolicy(uid, REJECT_ALL | OURS);
            }
        } else if ((policy & REJECT_ALL) == 0 && neverAsks(uid)) {
            Slog.i("NetworkPolicy", "uid " + uid + " does not ask for INTERNET");
            service.addUidPolicy(uid, REJECT_ALL | OURS);
        }
    }

    /** What a person allows or forbids afterwards is theirs: the mark does not stay alone. */
    public static int tidy(int policy) {
        return (policy & REJECT_ALL) == 0 ? policy & ~OURS : policy;
    }

    /** True only when every package of the app is there and says so. */
    private static boolean neverAsks(int uid) {
        IPackageManager packages = AppGlobals.getPackageManager();
        try {
            String[] names = packages.getPackagesForUid(uid);
            if (names == null || names.length == 0) {
                return false;
            }
            for (String name : names) {
                PackageInfo info = packages.getPackageInfo(name, PackageManager.GET_PERMISSIONS, uid / UIDS_OF_A_USER);
                if (info == null || info.applicationInfo == null || info.applicationInfo.isArchived) {
                    return false;
                }
                if (info.requestedPermissions != null && Arrays.asList(info.requestedPermissions).contains(Manifest.permission.INTERNET)) {
                    return false;
                }
            }
            return true;
        } catch (RemoteException gone) {
            return false;
        }
    }
}
