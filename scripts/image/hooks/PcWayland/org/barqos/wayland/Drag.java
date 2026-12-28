package org.barqos.wayland;

import android.app.Activity;
import android.content.Context;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;

import java.lang.reflect.Field;
import java.util.List;

import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import org.lineageos.pcwayland.TaskBounds;
import org.lineageos.pcwayland.TaskDrag;
import org.lineageos.pcwayland.core.Bounds;
import org.lineageos.pcwayland.core.DisplayLayout;
import org.lineageos.pcwayland.core.DisplaySpot;
import org.lineageos.pcwayland.core.Landing;

/**
 * packages/apps/PcWayland 0007: a window that draws its own title bar, as browsers do, moves like all others. It could not go over the
 * edge of the screen, so one as wide as the screen did not move at all; a maximized one stayed where it was; and every step was a
 * change of the desktop with an animation. Now only the first and the last step are such a change, and between them the shell slides the
 * window (Slider). Pulled to the top of the screen it gets maximized, to a side it takes that half. Everything runs on the main thread.
 */
public final class Drag {
    private static final String TAG = "PcWayland";
    private static final int SLOP_DP = 6;
    /** How much of a window stays on the screen, to take hold of it again. */
    private static final int KEPT_DP = 64;
    private static Drag sNow;
    private static Context sWindow;

    private final TaskDrag owner;
    private final TaskBounds task;
    private final Context context;
    private final Function1 onMaximize;
    private final float startX, startY;
    private final int slop, kept, displayId;
    private final Bounds before, start, display, stable;
    private boolean isMoving, isSending, isSliding, isOver, isToMaximize;
    private Bounds wanted;
    private Landing landing;

    private Drag(TaskDrag owner, TaskBounds task, float x, float y, float density, Context context, Function1 onMaximize) {
        this.owner = owner;
        this.task = task;
        this.context = context;
        this.onMaximize = onMaximize;
        startX = x;
        startY = y;
        slop = Math.round(SLOP_DP * density);
        kept = Math.round(KEPT_DP * density);
        displayId = task.displayId();
        display = task.display();
        stable = task.stable();
        before = task.current();
        start = fills(before) ? underPointer(restored()) : before;
    }

    /** The window that the next {@link #begin} is for. */
    public static void of(View view) {
        sWindow = view.getContext();
    }

    /**
     * The title bar of a window asked for it. EDGES: the borders that move, none for the whole window. ON_MAXIMIZE takes the bounds
     * that the window has to go back to, and the program hears that it is maximized.
     */
    public static void begin(TaskDrag owner, TaskBounds task, int edges, float x, float y, float density, Function1 onMaximize) {
        sNow = edges == 0 ? new Drag(owner, task, x, y, density, sWindow, onMaximize) : null;
        if (sNow != null) Slider.find(sWindow);
        sWindow = null;
    }

    /** Whether the event was for a window that moves. */
    public static boolean onEvent(TaskDrag owner, MotionEvent event) {
        Drag drag = sNow;
        if (drag == null || drag.owner != owner) return false;
        int action = event.getActionMasked();
        boolean isEnd = action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL;
        if (isEnd) sNow = null;
        drag.follow(event.getRawX(), event.getRawY(), isEnd, action == MotionEvent.ACTION_UP);
        return true;
    }

    private void follow(float x, float y, boolean isEnd, boolean isReleased) {
        if (!isMoving && Math.abs(x - startX) < slop && Math.abs(y - startY) < slop) return;
        isMoving = true;
        Bounds bounds = moved(x, y);
        if (!isEnd) {
            want(bounds);
            return;
        }
        isOver = true;
        landing = isReleased ? onOtherDisplay(x, y) : null;
        if (landing != null) {
            // Nothing of the display that it leaves may come after it: the answer to the step before would have sent the next one there.
            wanted = null;
            if (!isSending) land();
            return;
        }
        if (isReleased && y <= display.getTop() + 1) {
            // The last step must land first: what maximizes reads where the window is.
            wanted = null;
            isToMaximize = true;
            if (!isSending) maximize();
            return;
        }
        Bounds half = isReleased ? halfAt(x) : null;
        want(half == null ? bounds : half);
    }

    private Bounds moved(float x, float y) {
        int width = start.getRight() - start.getLeft(), height = start.getBottom() - start.getTop();
        int left = start.getLeft() + Math.round(x - startX), top = start.getTop() + Math.round(y - startY);
        left = Math.max(display.getLeft() - width + kept, Math.min(left, display.getRight() - kept));
        top = Math.max(stable.getTop(), Math.min(top, stable.getBottom() - kept));
        return new Bounds(left, top, left + width, top + height);
    }

    private void land() {
        Landing there = landing;
        landing = null;
        task.moveTo(there.getBounds(), there.getDisplayId(), new Function0<Object>() {
            @Override
            public Object invoke() {
                return null;
            }
        });
    }

    @SuppressWarnings("unchecked")
    private void maximize() {
        isToMaximize = false;
        onMaximize.invoke(start);
    }

    /** A side of the screen gives its half. */
    private Bounds halfAt(float x) {
        int middle = (stable.getLeft() + stable.getRight()) / 2;
        if (x <= display.getLeft() + 1) return new Bounds(stable.getLeft(), stable.getTop(), middle, stable.getBottom());
        if (x >= display.getRight() - 2) return new Bounds(middle, stable.getTop(), stable.getRight(), stable.getBottom());
        return null;
    }

    private Landing onOtherDisplay(float x, float y) {
        List<DisplaySpot> displays = task.displaySpots();
        for (DisplaySpot from : displays) {
            if (from.getId() == displayId) return DisplayLayout.INSTANCE.landing(moved(x, y), x, y, from, displays);
        }
        return null;
    }

    private void want(Bounds bounds) {
        wanted = bounds;
        send();
    }

    private void send() {
        Bounds next = wanted;
        if (next == null || isSending) return;
        wanted = null;
        if (isSliding && !isOver && Slider.slide(((Activity) context).getTaskId(), next.getLeft(), next.getTop())) return;
        isSending = true;
        task.moveTo(next, displayId, new Function0<Object>() {
            @Override
            public Object invoke() {
                isSending = false;
                // The shell knows the window from now on.
                isSliding = Slider.isThere();
                if (!isSliding) Slider.find(context);
                if (landing != null) land();
                else if (isToMaximize) maximize();
                else send();
                return null;
            }
        });
    }

    // ---- a maximized window that is pulled off its place ----

    private boolean fills(Bounds bounds) {
        return bounds.getRight() - bounds.getLeft() >= stable.getRight() - stable.getLeft()
                && bounds.getBottom() - bounds.getTop() >= stable.getBottom() - stable.getTop()
                && bounds.getLeft() == stable.getLeft() && bounds.getTop() == stable.getTop();
    }

    /** Its size before, or two thirds of the screen. */
    private Bounds restored() {
        try {
            Bounds bounds = (Bounds) memory().get(context);
            if (bounds != null && !fills(bounds)) return bounds;
        } catch (ReflectiveOperationException e) {
            Log.w(TAG, "size of a maximized window: " + e);
        }
        int width = stable.getRight() - stable.getLeft(), height = stable.getBottom() - stable.getTop();
        return new Bounds(width / 6, height / 6, width / 6 + width * 2 / 3, height / 6 + height * 2 / 3);
    }

    /** The pointer stays on the same part of the title bar. */
    private Bounds underPointer(Bounds bounds) {
        int width = bounds.getRight() - bounds.getLeft(), height = bounds.getBottom() - bounds.getTop();
        float part = (startX - before.getLeft()) / Math.max(1, before.getRight() - before.getLeft());
        int left = Math.round(startX - part * width), top = before.getTop();
        return new Bounds(left, top, left + width, top + height);
    }

    private static Field memory() throws ReflectiveOperationException {
        Field field = Class.forName("org.lineageos.pcwayland.WindowActivity").getDeclaredField("boundsBeforeMaximize");
        field.setAccessible(true);
        return field;
    }
}
