package org.barqos.wayland;

import android.view.InputDevice;
import android.view.KeyCharacterMap;
import android.view.KeyEvent;

import org.lineageos.pcwayland.NativeCompositor;
import org.lineageos.pcwayland.WaylandApp;
import org.lineageos.pcwayland.WindowActivity;

/**
 * packages/apps/PcWayland 0020: a change of the language while a program is in front. The left Alt and Shift change it (LanguageKeys of the
 * system), but the program got the two as well, and an Alt that goes up opens its menu, when the Shift came first: what was typed after
 * that went into the menu, until the window lost the focus. With another key in between it is no Alt for a menu. And the new layout came
 * without the locks: Num Lock and Caps Lock were off in it, whatever the keyboard showed.
 */
public final class Typing {
    private static final int CTRL = 29, CAPS_LOCK = 58, NUM_LOCK = 69;
    private static final int OTHERS = KeyEvent.META_CTRL_MASK | KeyEvent.META_META_MASK | KeyEvent.META_ALT_RIGHT_ON;
    private static final int[] SAMPLES = {KeyEvent.KEYCODE_A, KeyEvent.KEYCODE_Q, KeyEvent.KEYCODE_J, KeyEvent.KEYCODE_SEMICOLON, KeyEvent.KEYCODE_2};

    private static volatile int keyboard = -1;
    private static int letters;
    /** What the programs were told of the locks, since the last layout. */
    private static boolean isCaps, isNum;
    private static boolean isPair;

    private Typing() {
    }

    /** The one that the person types on, of several. */
    public static InputDevice keyboard(InputDevice first) {
        isCaps = false;
        isNum = false;
        InputDevice last = keyboard < 0 ? null : InputDevice.getDevice(keyboard);
        return last != null ? last : first;
    }

    /** Before a key goes to a program. */
    public static void before(WindowActivity activity, int window, KeyEvent event, boolean isPressed) {
        InputDevice device = event.getDevice();
        if (device == null || device.isVirtual() || device.getKeyboardType() != InputDevice.KEYBOARD_TYPE_ALPHABETIC) return;
        long time = event.getEventTime();
        if (isPressed && event.getRepeatCount() == 0) followLayout(activity, device);
        int key = event.getKeyCode();
        if (key == KeyEvent.KEYCODE_CAPS_LOCK || key == KeyEvent.KEYCODE_NUM_LOCK) {
            if (isPressed && event.getRepeatCount() == 0) {
                if (key == KeyEvent.KEYCODE_CAPS_LOCK) isCaps = !isCaps;
                else isNum = !isNum;
            }
            return;
        }
        if (isPressed && event.getRepeatCount() == 0) {
            if (event.isCapsLockOn() != isCaps) {
                isCaps = !isCaps;
                tap(window, CAPS_LOCK, time);
            }
            if (event.isNumLockOn() != isNum) {
                isNum = !isNum;
                tap(window, NUM_LOCK, time);
            }
        }
        leaveMenuClosed(activity, window, event, isPressed, time);
    }

    private static void leaveMenuClosed(WindowActivity activity, int window, KeyEvent event, boolean isPressed, long time) {
        int key = event.getKeyCode(), state = event.getMetaState();
        boolean isOurs = key == KeyEvent.KEYCODE_ALT_LEFT || key == KeyEvent.KEYCODE_SHIFT_LEFT || key == KeyEvent.KEYCODE_SHIFT_RIGHT;
        if (isPressed) {
            if (event.getRepeatCount() == 0 || !isOurs) {
                isPair = isOurs && (state & KeyEvent.META_ALT_LEFT_ON) != 0 && (state & KeyEvent.META_SHIFT_ON) != 0 && (state & OTHERS) == 0;
            }
        } else if (isPair && isOurs) {
            isPair = false;
            // A game that has the mouse for itself uses the two for something else.
            if (activity.getView() == null || !activity.getView().hasPointerCapture()) tap(window, CTRL, time);
        }
    }

    private static void tap(int window, int key, long time) {
        NativeCompositor.nativeKey(window, key, true, time);
        NativeCompositor.nativeKey(window, key, false, time);
    }

    /** Android's word that the layout is another one may be late, or about another keyboard than this one. */
    private static void followLayout(WindowActivity activity, InputDevice device) {
        KeyCharacterMap map = device.getKeyCharacterMap();
        int now = device.getId();
        for (int sample : SAMPLES) now = now * 31 + map.get(device.getKeyCodeForKeyLocation(sample), 0);
        if (now == letters) return;
        letters = now;
        keyboard = device.getId();
        ((WaylandApp) activity.getApplication()).getKeyboards().onInputDeviceChanged(keyboard);
    }
}
