package org.lineageos.pcwayland;

public final class NativeCompositor {
    public static native void nativeMotion(int window, float x, float y, long timeMs);
    public static native void nativeRelative(int window, float x, float y, float rawX, float rawY, long timeMicros);
    public static native void nativeSetDisplay(int id, int width, int height, float density, int refresh, int x, int y, int workWidth, int workHeight);
    public static native void nativeRemoveDisplay(int id);
    public static native void nativeKey(int window, int evdevCode, boolean isPressed, long timeMs);
}
