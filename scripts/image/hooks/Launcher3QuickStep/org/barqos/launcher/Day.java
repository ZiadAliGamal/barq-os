package org.barqos.launcher;

import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.graphics.drawable.AdaptiveIconDrawable;
import android.graphics.drawable.Drawable;
import android.icu.text.NumberFormat;
import android.icu.text.NumberingSystem;
import android.icu.util.ULocale;

import java.util.Calendar;

/**
 * frameworks/libs/systemui 0002: the day on the calendar's icon is a picture with 123 in it. With other digits (٢٦) it is written
 * here instead, in the same place.
 */
public final class Day extends Drawable {
    private static final float SIZE = 108f, MIDDLE = 63.3f, WIDTH = 44f;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final String day;
    private final boolean isColored;

    private Day(String day, boolean isColored) {
        this.day = day;
        this.isColored = isColored;
        paint.setTypeface(Typeface.create(Typeface.DEFAULT, 700, false));
        paint.setTextAlign(Paint.Align.CENTER);
    }

    public static Drawable withDigits(Drawable icon) {
        ULocale locale = ULocale.getDefault();
        NumberingSystem digits = NumberingSystem.getInstance(locale);
        if (!(icon instanceof AdaptiveIconDrawable) || digits.isAlgorithmic() || digits.getName().equals("latn")) return icon;
        String day = NumberFormat.getIntegerInstance(locale).format(Calendar.getInstance().get(Calendar.DAY_OF_MONTH));
        return new AdaptiveIconDrawable(((AdaptiveIconDrawable) icon).getBackground(), new Day(day, true), new Day(day, false));
    }

    @Override
    public void draw(Canvas canvas) {
        Rect bounds = getBounds();
        canvas.save();
        canvas.translate(bounds.left, bounds.top);
        canvas.scale(bounds.width() / SIZE, bounds.height() / SIZE);
        paint.setColor(0xFFFFFFFF);
        if (isColored) {
            canvas.drawCircle(44, 31.5f, 3, paint);
            canvas.drawCircle(64, 31.5f, 3, paint);
            paint.setColor(0xFF1E293B);
        }
        paint.setTextSize(42);
        float width = paint.measureText(day);
        if (width > WIDTH) paint.setTextSize(42 * WIDTH / width);
        Rect letters = new Rect();
        paint.getTextBounds(day, 0, day.length(), letters);
        canvas.drawText(day, SIZE / 2, MIDDLE - letters.exactCenterY(), paint);
        canvas.restore();
    }

    @Override
    public void setAlpha(int alpha) {
    }

    @Override
    public void setColorFilter(ColorFilter filter) {
        paint.setColorFilter(filter);
    }

    @Override
    @SuppressWarnings("deprecation")
    public int getOpacity() {
        return PixelFormat.TRANSLUCENT;
    }
}
