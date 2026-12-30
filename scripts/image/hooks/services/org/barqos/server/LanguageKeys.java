package org.barqos.server;

import android.os.IBinder;
import android.view.KeyEvent;

import com.android.server.input.KeyGestureController;

/** frameworks/base 0008: the left Alt and Shift, pressed and let go without another key, change to the next language of the keyboard.
 * When both are up: with one still down a program would get it up under the new layout, which never saw it down. */
public final class LanguageKeys {
    private static final int NEXT_LANGUAGE = 23, COMPLETE = 2;
    private static final int OTHERS = KeyEvent.META_CTRL_MASK | KeyEvent.META_META_MASK | KeyEvent.META_ALT_RIGHT_ON | KeyEvent.META_FUNCTION_ON;

    private static boolean isPressed;

    private LanguageKeys() {
    }

    /** Every key, before an app gets it; always on the thread that hands them out. */
    public static void see(KeyGestureController keys, IBinder window, KeyEvent event, int display) {
        int key = event.getKeyCode(), state = event.getMetaState();
        boolean isOurs = key == KeyEvent.KEYCODE_ALT_LEFT || key == KeyEvent.KEYCODE_SHIFT_LEFT || key == KeyEvent.KEYCODE_SHIFT_RIGHT;
        if (event.getAction() == KeyEvent.ACTION_DOWN) {
            if (event.getRepeatCount() == 0 || !isOurs) {
                isPressed = isOurs && (state & KeyEvent.META_ALT_LEFT_ON) != 0 && (state & KeyEvent.META_SHIFT_ON) != 0 && (state & OTHERS) == 0;
            }
        } else if (isPressed && isOurs && (state & (KeyEvent.META_ALT_MASK | KeyEvent.META_SHIFT_MASK)) == 0) {
            isPressed = false;
            if (!event.isCanceled()) {
                keys.handleKeyGesture(event.getDeviceId(), new int[] {KeyEvent.KEYCODE_ALT_LEFT, KeyEvent.KEYCODE_SHIFT_LEFT}, 0, NEXT_LANGUAGE,
                        COMPLETE, display, window, 0, null);
            }
        }
    }
}
