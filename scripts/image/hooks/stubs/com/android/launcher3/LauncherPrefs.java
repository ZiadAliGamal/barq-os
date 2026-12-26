package com.android.launcher3;
public class LauncherPrefs {
    public static native LauncherPrefs get(android.content.Context context);
    public static native ConstantItem nonRestorableItem(String name, Object fallback, EncryptionType where);
    public native boolean has(Item... items);
    public native void put(Item item, Object value);
}
