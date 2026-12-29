package org.barqos.wayland;

import org.lineageos.pcwayland.TaskBounds;
import org.lineageos.pcwayland.core.Bounds;

/**
 * packages/apps/PcWayland 0016: a window that its program makes larger, as a player does for the film that it opens, grows to the right and
 * down. What would be outside of the screen then moves back to where it is seen.
 */
public final class Room {
    private Room() {
    }

    public static Bounds of(TaskBounds task, Bounds from, Bounds to) {
        Bounds free = task.stable();
        int width = to.getRight() - to.getLeft(), height = to.getBottom() - to.getTop();
        int left = to.getLeft(), top = to.getTop();
        // Only where it grew: a window that the person moved half out of the screen stays there.
        if (width > from.getRight() - from.getLeft()) left = Math.max(free.getLeft(), Math.min(left, free.getRight() - width));
        if (height > from.getBottom() - from.getTop()) top = Math.max(free.getTop(), Math.min(top, free.getBottom() - height));
        return new Bounds(left, top, left + width, top + height);
    }
}
