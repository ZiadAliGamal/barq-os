package org.barqos.wayland;

import android.content.Context;
import android.graphics.PixelFormat;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewTreeObserver;
import android.view.WindowManager;

import java.util.HashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.lineageos.pcwayland.TaskBounds;
import org.lineageos.pcwayland.WaylandView;
import org.lineageos.pcwayland.WindowActivity;
import org.lineageos.pcwayland.WindowHub;
import org.lineageos.pcwayland.core.Bounds;

/**
 * packages/apps/PcWayland 0014: a menu that reaches over the edge of its window. Menus are layers of their window, and Android cuts
 * them where the window ends: in a small window the last entries of a long menu could not be seen. The bridge for X11 programs, which
 * Windows programs use, gives such a menu a window of its own, named `org.barqos.popup/X,Y/CLASS`: where it is, counted from the corner
 * of its window or of the menu that it came out of. It is shown over all windows and takes no focus, and as long as its window has the
 * focus. Everything runs on the main thread.
 */
public final class Overlays {
    private static final String TAG = "PcWayland";
    private static final Pattern NAME = Pattern.compile("org\\.barqos\\.popup/(-?\\d{1,5}),(-?\\d{1,5})/.*", Pattern.DOTALL);
    private static final Map<Integer, Overlay> SHOWN = new HashMap<>();

    private Overlays() {
    }

    /** Whether the new window is one of these. WIDTH and HEIGHT are logical. */
    public static boolean mapped(WindowHub hub, int window, String title, String name, int parent, int width, int height) {
        int[] place = placeIn(name);
        if (place == null) return false;
        Overlay owner = SHOWN.get(parent);
        WindowHub.Record record = owner == null ? hub.recordOf(parent) : null;
        WindowActivity activity = owner != null ? owner.activity : record != null ? record.getActivity() : null;
        if (activity == null || activity.isDestroyed() || activity.getView() == null) return false;
        float density = activity.getResources().getDisplayMetrics().density;
        try {
            Overlay overlay = new Overlay(window, activity, owner, place, Math.round(width * density), Math.round(height * density));
            overlay.show();
            SHOWN.put(window, overlay);
        } catch (RuntimeException e) {
            Log.w(TAG, "overlay " + name + ": " + e);
            return false;
        }
        return true;
    }

    public static boolean changed(int window, String name) {
        Overlay overlay = SHOWN.get(window);
        if (overlay == null) return false;
        int[] place = placeIn(name);
        if (place != null) overlay.move(place);
        return true;
    }

    /** WIDTH and HEIGHT are pixels. */
    public static boolean sized(int window, int width, int height) {
        Overlay overlay = SHOWN.get(window);
        if (overlay == null) return false;
        overlay.resize(width, height);
        return true;
    }

    public static boolean cursor(int window, int[] pixels, int width, int height, int surfaceWidth, int surfaceHeight, int hotX, int hotY, int shape) {
        Overlay overlay = SHOWN.get(window);
        if (overlay == null) return false;
        overlay.view.setCursor(pixels, width, height, surfaceWidth, surfaceHeight, hotX, hotY, shape);
        return true;
    }

    public static boolean unmapped(int window) {
        Overlay overlay = SHOWN.remove(window);
        if (overlay == null) return false;
        overlay.remove();
        return true;
    }

    static int[] placeIn(String name) {
        Matcher matcher = NAME.matcher(name);
        return matcher.matches() ? new int[] {Integer.parseInt(matcher.group(1)), Integer.parseInt(matcher.group(2))} : null;
    }

    /** Where something of SIZE that wants to start at AT lies between FROM and TO, from its start on when it is longer. */
    static int inside(int at, int size, int from, int to) {
        return Math.max(from, Math.min(at, to - size));
    }

    private static final class Overlay implements ViewTreeObserver.OnWindowFocusChangeListener {
        final WindowActivity activity;
        final WaylandView view;
        private final Overlay owner;
        private final WindowManager manager;
        private final WindowManager.LayoutParams params;
        private int[] place;

        Overlay(int window, WindowActivity activity, Overlay owner, int[] place, int width, int height) {
            this.activity = activity;
            this.owner = owner;
            this.place = place;
            Context context = activity.getApplicationContext().createDisplayContext(activity.getDisplay())
                    .createWindowContext(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, null);
            manager = context.getSystemService(WindowManager.class);
            view = new WaylandView(context, window);
            view.getHolder().setFormat(PixelFormat.TRANSLUCENT);
            params = new WindowManager.LayoutParams(width, height, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS
                            | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED, PixelFormat.TRANSLUCENT);
            params.gravity = Gravity.TOP | Gravity.LEFT;
            params.setFitInsetsTypes(0);
            params.windowAnimations = 0;
            params.setTitle("Barq menu");
        }

        void show() {
            put();
            manager.addView(view, params);
            activity.getWindow().getDecorView().getViewTreeObserver().addOnWindowFocusChangeListener(this);
        }

        void move(int[] to) {
            place = to;
            put();
            update();
        }

        void resize(int width, int height) {
            if (params.width == width && params.height == height) return;
            params.width = width;
            params.height = height;
            put();
            update();
        }

        void remove() {
            ViewTreeObserver observer = activity.getWindow().getDecorView().getViewTreeObserver();
            if (observer.isAlive()) observer.removeOnWindowFocusChangeListener(this);
            try {
                manager.removeViewImmediate(view);
            } catch (RuntimeException e) {
                Log.w(TAG, "overlay: " + e);
            }
        }

        /** On the part of the screen without its bars: a program knows where its window is on the screen as little as any Linux program. */
        private void put() {
            int[] corner = new int[2];
            if (owner != null) {
                corner[0] = owner.params.x;
                corner[1] = owner.params.y;
            } else if (activity.getView() != null) {
                activity.getView().getLocationOnScreen(corner);
            }
            float density = activity.getResources().getDisplayMetrics().density;
            Bounds area = new TaskBounds(activity).stable();
            params.x = inside(corner[0] + Math.round(place[0] * density), params.width, area.getLeft(), area.getRight());
            params.y = inside(corner[1] + Math.round(place[1] * density), params.height, area.getTop(), area.getBottom());
        }

        private void update() {
            if (view.isAttachedToWindow()) manager.updateViewLayout(view, params);
        }

        @Override
        public void onWindowFocusChanged(boolean hasFocus) {
            view.setVisibility(hasFocus ? View.VISIBLE : View.GONE);
        }
    }
}
