package org.barqos.launcher;

import android.view.View;
import android.view.ViewGroup;

import com.android.launcher3.model.data.ItemInfo;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * The pinned apps of the taskbar in a language from right to left: the first is beside the Start button there too, as on other
 * desktops, and dragging one to another place counts from there. The bar's views always run from left to right.
 */
public final class TaskbarOrder {
    public static ItemInfo[] ofViews(ItemInfo[] items, boolean isRtl) {
        if (!isRtl) return items;
        ItemInfo[] turned = items.clone();
        for (int i = 0; i < items.length; i++) turned[i] = items[items.length - 1 - i];
        return turned;
    }

    /** The apps that are left for the menu at the end of the bar, the nearest first. */
    public static List<?> ofMenu(List<?> items, boolean isRtl) {
        if (!isRtl) return items;
        List<Object> turned = new ArrayList<>(items);
        Collections.reverse(turned);
        return turned;
    }

    /** Where in [bar], from right to left, a view has to be put to be the app number [place], without the one that is being dragged. */
    public static int childAt(ViewGroup bar, int place, int dragged) {
        int end = -1;
        for (int i = bar.getChildCount() - 1, count = 0; i >= 0; i--) {
            View child = bar.getChildAt(i);
            if (!(child.getTag() instanceof ItemInfo)) continue;
            end = i;
            if (i != dragged && count++ == place) return i + 1;
        }
        return end >= 0 ? end : bar.getChildCount() - 1;
    }

    private TaskbarOrder() {}
}
