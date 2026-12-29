package org.lineageos.pcwayland;

import java.util.List;
import kotlin.jvm.functions.Function0;
import org.lineageos.pcwayland.core.Bounds;
import org.lineageos.pcwayland.core.DisplaySpot;

public final class TaskBounds {
    public TaskBounds(android.app.Activity activity) { }
    public Bounds current() { return null; }
    public Bounds display() { return null; }
    public Bounds stable() { return null; }
    public int displayId() { return 0; }
    public boolean isMaximized() { return false; }
    public List<DisplaySpot> displaySpots() { return null; }
    public void moveTo(Bounds bounds, int displayId, Function0<Object> then) {}
}
