package com.android.wm.shell;
import android.window.DisplayAreaInfo;
public class RootTaskDisplayAreaOrganizer {
    public native void registerListener(int displayId, RootTaskDisplayAreaListener listener);
    public interface RootTaskDisplayAreaListener { default void onDisplayAreaInfoChanged(DisplayAreaInfo info) {} }
}
