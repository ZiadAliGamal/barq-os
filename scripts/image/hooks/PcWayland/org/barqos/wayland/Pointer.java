package org.barqos.wayland;

import android.view.MotionEvent;
import android.view.View;

import org.lineageos.pcwayland.NativeCompositor;

/**
 * packages/apps/PcWayland 0009: the whole way of the mouse. Android gives a window all that the mouse did between two pictures as one
 * event with several steps, of which programs got the last one only: a mouse that reports often turned the view in a game by a fraction
 * of its way. And a button that was pressed in a window belongs to it until it is let go: outside of the window its scroll bar stopped
 * to follow, and it never heard of the release.
 */
public final class Pointer {
    /** The buttons that are down, as the last event told. */
    static int held;

    private Pointer() {
    }

    /** The steps before the last one, while a game has the pointer for itself. */
    public static void captured(int window, MotionEvent event) {
        held = event.getButtonState();
        for (int i = 0; i < event.getHistorySize(); i++) {
            float x = event.getHistoricalX(i), y = event.getHistoricalY(i);
            relative(window, event, i, x, y, x, y);
        }
    }

    /** The same everywhere else. Gives the event to go on with: kept inside of the window, as only one with a button down is outside. */
    public static MotionEvent moved(View view, int window, MotionEvent event) {
        held = event.getButtonState();
        for (int i = 0; i < event.getHistorySize(); i++) {
            NativeCompositor.nativeMotion(window, inside(event.getHistoricalX(i), view.getWidth(), view), inside(event.getHistoricalY(i), view.getHeight(), view),
                    event.getHistoricalEventTime(i));
            relative(window, event, i, 0, 0, 0, 0);
        }
        float x = inside(event.getX(), view.getWidth(), view), y = inside(event.getY(), view.getHeight(), view);
        if (x == event.getX() && y == event.getY()) return event;
        MotionEvent kept = MotionEvent.obtainNoHistory(event);
        kept.offsetLocation(x - event.getX(), y - event.getY());
        return kept;
    }

    /** Whether the last button was let go outside of the window: the pointer is over another one now. */
    public static boolean isGone(View view, MotionEvent event) {
        return event.getButtonState() == 0 && (inside(event.getX(), view.getWidth(), view) != event.getX() || inside(event.getY(), view.getHeight(), view) != event.getY());
    }

    /** The last point that still is on the program, whose own points may be larger than those of the screen. */
    private static float inside(float at, int size, View view) {
        float point = Math.max(1, view.getResources().getDisplayMetrics().density);
        return Math.max(0, Math.min(at, size - point));
    }

    private static void relative(int window, MotionEvent event, int step, float x, float y, float otherX, float otherY) {
        float dx = event.getHistoricalAxisValue(MotionEvent.AXIS_RELATIVE_X, step), dy = event.getHistoricalAxisValue(MotionEvent.AXIS_RELATIVE_Y, step);
        if (dx == 0) dx = otherX;
        if (dy == 0) dy = otherY;
        if (dx == 0 && dy == 0) return;
        NativeCompositor.nativeRelative(window, x == 0 ? dx : x, y == 0 ? dy : y, dx, dy, event.getHistoricalEventTimeNanos(step) / 1000);
    }
}
