package android.window;

import android.app.ActivityManager.RunningTaskInfo;
import android.graphics.Point;
import android.graphics.Rect;
import android.view.SurfaceControl;

import java.util.List;

public final class TransitionInfo {
    public List<Change> getChanges() { return null; }

    public static final class Change {
        public int getMode() { return 0; }
        public SurfaceControl getLeash() { return null; }
        public Rect getEndAbsBounds() { return null; }
        public Point getEndRelOffset() { return null; }
        public RunningTaskInfo getTaskInfo() { return null; }
    }
}
