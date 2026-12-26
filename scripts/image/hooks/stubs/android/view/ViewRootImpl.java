package android.view;

public final class ViewRootImpl implements AttachedSurfaceControl {
    public SurfaceControl getSurfaceControl() { return null; }
    @Override public boolean applyTransactionOnDraw(SurfaceControl.Transaction change) { return false; }
    @Override public SurfaceControl.Transaction buildReparentTransaction(SurfaceControl child) { return null; }
}
