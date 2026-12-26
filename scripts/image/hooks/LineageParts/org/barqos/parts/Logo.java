package org.barqos.parts;

import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.os.SystemProperties;
import android.view.MotionEvent;
import android.view.View;

import java.util.Random;

/**
 * packages/apps/LineageParts 0002: the page behind three taps on the version in Settings > About. Our sign and the version, and
 * lightning, which is what "barq" means, down to where one taps.
 */
public final class Logo {
    private Logo() {
    }

    public static void show(Activity page) {
        page.setContentView(new Sky(page));
    }

    private static final class Sky extends View {
        private static final int NIGHT = 0xff0f172a, INK = 0xff1e293b, ROYAL = 0xff2563eb, SKY = 0xff38bdf8, PALE = 0xffcbd5e1;
        private static final int FADE = 500, STEPS = 14;

        private final Paint back = new Paint(), glow = new Paint(), text = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path bolt = new Path();
        private final Random random = new Random();
        private final Drawable sign;
        private final String version = SystemProperties.get("ro.barq.version", "");
        private final float dp;
        private long struck = -FADE;

        Sky(Context context) {
            super(context);
            dp = getResources().getDisplayMetrics().density;
            int id = getResources().getIdentifier("logo_lineage", "drawable", context.getPackageName());
            sign = id == 0 ? null : context.getDrawable(id);
            text.setTextAlign(Paint.Align.CENTER);
            line.setStyle(Paint.Style.STROKE);
            line.setStrokeJoin(Paint.Join.ROUND);
            line.setStrokeCap(Paint.Cap.ROUND);
            setContentDescription("Barq OS " + version);
        }

        @Override
        protected void onSizeChanged(int width, int height, int oldWidth, int oldHeight) {
            back.setShader(new LinearGradient(0, 0, 0, height, NIGHT, INK, Shader.TileMode.CLAMP));
            glow.setShader(new RadialGradient(width / 2f, height * .42f, Math.max(1, Math.min(width, height) * .6f),
                    Color.argb(120, Color.red(ROYAL), Color.green(ROYAL), Color.blue(ROYAL)), 0, Shader.TileMode.CLAMP));
        }

        @Override
        protected void onDraw(Canvas canvas) {
            int width = getWidth(), height = getHeight(), size = Math.min(width, height);
            float light = Math.max(0f, 1f - (SystemClock.uptimeMillis() - struck) / (float) FADE);
            canvas.drawRect(0, 0, width, height, back);
            glow.setAlpha((int) (150 + 105 * light));
            canvas.drawRect(0, 0, width, height, glow);
            if (light > 0) {
                stroke(canvas, 16, SKY, .18f * light);
                stroke(canvas, 7, SKY, .45f * light);
                stroke(canvas, 2.5f, Color.WHITE, light);
                postInvalidateOnAnimation();
            }
            if (sign != null) {
                int half = size / 4;
                sign.setBounds(width / 2 - half, (int) (height * .42f) - half, width / 2 + half, (int) (height * .42f) + half);
                sign.draw(canvas);
            }
            write(canvas, "Barq OS", height * .42f + size * .27f, 30, Color.WHITE, Typeface.BOLD);
            write(canvas, version, height * .42f + size * .27f + 32 * dp, 16, PALE, Typeface.NORMAL);
        }

        private void stroke(Canvas canvas, float width, int color, float alpha) {
            line.setStrokeWidth(width * dp);
            line.setColor(color);
            line.setAlpha((int) (255 * alpha));
            canvas.drawPath(bolt, line);
        }

        private void write(Canvas canvas, String words, float y, int size, int color, int style) {
            text.setTypeface(Typeface.create(Typeface.DEFAULT, style));
            text.setTextSize(size * dp);
            text.setColor(color);
            canvas.drawText(words, getWidth() / 2f, y, text);
        }

        @Override
        public boolean onTouchEvent(MotionEvent event) {
            if (event.getActionMasked() == MotionEvent.ACTION_DOWN && SystemClock.uptimeMillis() - struck >= FADE) {
                float x = event.getX(), y = event.getY(), from = x + (random.nextFloat() - .5f) * getWidth() * .3f;
                bolt.reset();
                bolt.moveTo(from, 0);
                for (int i = 1; i <= STEPS; i++) {
                    float part = i / (float) STEPS, aside = i == STEPS ? 0 : (random.nextFloat() - .5f) * getWidth() * .06f;
                    bolt.lineTo(from + (x - from) * part + aside, y * part);
                }
                struck = SystemClock.uptimeMillis();
                invalidate();
                performClick();
            }
            return true;
        }

        @Override
        public boolean performClick() {
            return super.performClick();
        }
    }
}
