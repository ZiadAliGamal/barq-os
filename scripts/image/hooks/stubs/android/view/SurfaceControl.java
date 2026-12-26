package android.view;

public final class SurfaceControl {
    public boolean isValid() { return true; }

    public static class Transaction {
        public Transaction setSkipScreenshot(SurfaceControl surface, boolean skip) { return this; }
        public void apply(boolean sync) {}
    }
}
