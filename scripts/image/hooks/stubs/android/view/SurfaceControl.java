package android.view;

public final class SurfaceControl {
    public SurfaceControl(SurfaceControl other, String callsite) {}
    public boolean isValid() { return true; }
    public void release() {}

    public static class Transaction {
        public Transaction setSkipScreenshot(SurfaceControl surface, boolean skip) { return this; }
        public Transaction setPosition(SurfaceControl surface, float x, float y) { return this; }
        public Transaction setWindowCrop(SurfaceControl surface, int width, int height) { return this; }
        public void apply(boolean sync) {}
        public void apply() {}
        public void close() {}
    }
}
