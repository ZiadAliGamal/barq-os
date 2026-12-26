package com.android.wm.shell.common;
import android.graphics.PointF;
public class DisplayLayout {
    public native PointF localPxToGlobalDp(Number x, Number y);
    public native PointF globalDpToLocalPx(Number x, Number y);
}
