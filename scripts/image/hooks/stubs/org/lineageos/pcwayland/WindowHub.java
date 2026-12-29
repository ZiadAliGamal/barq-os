package org.lineageos.pcwayland;

public final class WindowHub {
    public final Record recordOf(int window) { return null; }

    public static final class Record {
        public String getTitle() { return null; }
        public String getAppId() { return null; }
        public WindowActivity getActivity() { return null; }
        public void setCloseWatch(Runnable watch) { }
    }
}
