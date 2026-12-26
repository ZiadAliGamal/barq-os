package org.barqos.wayland;

import android.content.Context;
import android.content.pm.PackageManager;
import android.content.res.Resources;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.util.Log;

import java.util.Locale;

/** packages/apps/PcWayland 0003: the picture of a window whose program has no place in the start menu, such as an installer for Windows. */
public final class Pictures {
    private static final String TAG = "Pictures";
    private static final String APP_CENTER = "org.barqos.apps";
    private static final int SIZE = 192, EDGE = 8, ROUND = 52, GLYPH = 44;
    private static final int TOP = 0xFF38BDF8, BOTTOM = 0xFF2563EB;

    private Pictures() {
    }

    /** The program's own picture, else the one of Windows programs for a window of one of them. */
    public static Bitmap of(Context context, Bitmap own, String program) {
        if (own != null || program == null || !program.toLowerCase(Locale.ROOT).endsWith(".exe")) return own;
        try {
            Resources resources = context.getPackageManager().getResourcesForApplication(APP_CENTER);
            Drawable glyph = resources.getDrawable(resources.getIdentifier("ic_windows", "drawable", APP_CENTER), null).mutate();
            Bitmap picture = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(picture);
            Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            paint.setShader(new LinearGradient(0, EDGE, 0, SIZE - EDGE, TOP, BOTTOM, Shader.TileMode.CLAMP));
            canvas.drawRoundRect(EDGE, EDGE, SIZE - EDGE, SIZE - EDGE, ROUND, ROUND, paint);
            glyph.setTint(Color.WHITE);
            glyph.setBounds(GLYPH, GLYPH, SIZE - GLYPH, SIZE - GLYPH);
            glyph.draw(canvas);
            return picture;
        } catch (PackageManager.NameNotFoundException | RuntimeException e) {
            Log.w(TAG, "no picture for a Windows program", e);
            return null;
        }
    }
}
