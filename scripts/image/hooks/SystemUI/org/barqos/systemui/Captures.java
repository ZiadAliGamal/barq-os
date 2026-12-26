package org.barqos.systemui;

import android.view.SurfaceControl;
import android.view.View;
import android.view.ViewRootImpl;
import android.view.WindowManager;
import android.view.inspector.WindowInspector;

/**
 * The tool for screenshots stays out of its own screenshots. It takes its buttons away and gives the screen a fifth of a
 * second to follow; where that takes longer, "Take a screenshot of the selected area" was in the middle of the picture.
 */
public final class Captures {
    private static final String WINDOW = "ScreenCaptureUi";

    private Captures() {}

    /** Called when the tool hides, right before the picture is taken. */
    public static void leaveOut() {
        SurfaceControl.Transaction change = new SurfaceControl.Transaction();
        for (View root : WindowInspector.getGlobalWindowViews()) {
            if (!(root.getLayoutParams() instanceof WindowManager.LayoutParams)) continue;
            CharSequence title = ((WindowManager.LayoutParams) root.getLayoutParams()).getTitle();
            if (!WINDOW.contentEquals(title) || !(root.getRootSurfaceControl() instanceof ViewRootImpl)) continue;
            SurfaceControl surface = ((ViewRootImpl) root.getRootSurfaceControl()).getSurfaceControl();
            if (surface.isValid()) change.setSkipScreenshot(surface, true);
        }
        change.apply(true);
    }
}
