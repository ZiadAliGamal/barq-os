package org.barqos.wayland;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.IBinder;
import android.os.Parcel;
import android.os.RemoteException;
import android.os.UserHandle;

/** The part of the shell that slides a window under the pointer (hooks/SystemUI, Slide). It answers a broadcast with its binder. */
final class Slider {
    private static final String ACTION = "org.barqos.systemui.action.SLIDE", KEY = "slide", SHELL = "com.android.systemui";
    private static final int SLIDE = IBinder.FIRST_CALL_TRANSACTION;
    private static final int SYSTEM = 1000;
    private static IBinder sShell;

    private Slider() {
    }

    static boolean isThere() {
        return sShell != null && sShell.isBinderAlive();
    }

    static void find(Context context) {
        if (isThere()) return;
        Intent question = new Intent(ACTION).setPackage(SHELL).addFlags(Intent.FLAG_RECEIVER_FOREGROUND | Intent.FLAG_RECEIVER_REGISTERED_ONLY);
        BroadcastReceiver answer = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                Bundle extras = getResultExtras(false);
                if (extras != null) sShell = extras.getBinder(KEY);
            }
        };
        context.getApplicationContext().sendOrderedBroadcastAsUser(question, UserHandle.getUserHandleForUid(SYSTEM), null, answer, null, Activity.RESULT_OK, null, null);
    }

    static boolean slide(int task, int left, int top) {
        if (!isThere()) return false;
        Parcel data = Parcel.obtain();
        try {
            data.writeInt(task);
            data.writeInt(left);
            data.writeInt(top);
            return sShell.transact(SLIDE, data, null, IBinder.FLAG_ONEWAY);
        } catch (RemoteException e) {
            return false;
        } finally {
            data.recycle();
        }
    }
}
