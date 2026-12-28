package org.barqos.wayland;

import android.os.SystemClock;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.window.BackEvent;
import android.window.OnBackAnimationCallback;
import android.window.OnBackInvokedDispatcher;

import org.lineageos.pcwayland.WaylandView;
import org.lineageos.pcwayland.WindowActivity;

/**
 * packages/apps/PcWayland 0010: the side buttons of a mouse. While no other button is down Android tells a window of them as the keys Back
 * and Forward only, so that Back did nothing in programs, and games never heard of the two. Back never even comes as a key, Android gives
 * it to a listener. And the key of a keyboard for a menu, which Android takes for its own, is for the program.
 */
public final class Keys {
    private static final int SIDE_BUTTONS = MotionEvent.BUTTON_BACK | MotionEvent.BUTTON_FORWARD;

    private Keys() {
    }

    /** A key that is a button of the mouse. */
    public static boolean isOfMouse(WindowActivity activity, KeyEvent event) {
        if (!event.isFromSource(InputDevice.SOURCE_MOUSE) && !event.isFromSource(InputDevice.SOURCE_MOUSE_RELATIVE)) return false;
        if (event.getKeyCode() == KeyEvent.KEYCODE_FORWARD) press(activity.getView(), MotionEvent.BUTTON_FORWARD, event.getAction() == KeyEvent.ACTION_DOWN);
        return true;
    }

    public static boolean isForSystem(KeyEvent event) {
        return event.isSystem() && event.getKeyCode() != KeyEvent.KEYCODE_MENU;
    }

    /** Back, from the mouse, a keyboard or the taskbar. */
    public static void listen(final WindowActivity activity) {
        activity.getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, new OnBackAnimationCallback() {
            @Override
            public void onBackStarted(BackEvent event) {
                press(activity.getView(), MotionEvent.BUTTON_BACK, true);
            }

            @Override
            public void onBackInvoked() {
                press(activity.getView(), MotionEvent.BUTTON_BACK, true);
                press(activity.getView(), MotionEvent.BUTTON_BACK, false);
            }

            @Override
            public void onBackCancelled() {
                press(activity.getView(), MotionEvent.BUTTON_BACK, false);
            }
        });
    }

    /** With the pointer captured or another button down, the button comes as itself, to the view. */
    private static void press(WaylandView view, int button, boolean isPressed) {
        if (view == null || view.hasPointerCapture() || (Pointer.held & ~SIDE_BUTTONS) != 0) return;
        Pointer.held = isPressed ? Pointer.held | button : Pointer.held & ~button;
        long now = SystemClock.uptimeMillis();
        MotionEvent.PointerProperties mouse = new MotionEvent.PointerProperties();
        mouse.toolType = MotionEvent.TOOL_TYPE_MOUSE;
        MotionEvent event = MotionEvent.obtain(now, now, MotionEvent.ACTION_HOVER_MOVE, 1, new MotionEvent.PointerProperties[] {mouse},
                new MotionEvent.PointerCoords[] {new MotionEvent.PointerCoords()}, 0, Pointer.held, 1, 1, 0, 0, InputDevice.SOURCE_MOUSE, 0);
        WaylandView.access$onButtons(view, event);
        event.recycle();
    }
}
