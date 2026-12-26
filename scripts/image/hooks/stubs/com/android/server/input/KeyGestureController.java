package com.android.server.input;
public class KeyGestureController {
    public native void handleKeyGesture(int device, int[] keys, int modifiers, int type, int action, int display, android.os.IBinder window,
            int flags, android.hardware.input.AppLaunchData launch);
}
