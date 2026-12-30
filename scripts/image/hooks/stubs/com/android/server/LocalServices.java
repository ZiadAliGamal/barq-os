package com.android.server;
public final class LocalServices {
    public static native <T> T getService(Class<T> type);
}
