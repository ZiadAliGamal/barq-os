package org.barqos.files;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.ExifInterface;
import android.util.Log;
import android.util.Size;

import kotlin.jvm.functions.Function2;

import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.util.Locale;
import java.util.Map;

/**
 * packages/apps/PcFiles 0006: programs for Windows show their own picture, as they do on Windows.
 *
 * 0009: pictures of films, and photos that are kept like a film (HEIC, AVIF), come from the system's media service, which gets them from the
 * decoder's memory. With some graphics cards it finds nothing there, and nothing is green in the colors of films. Such a picture is made
 * again on the way that the films on the screen take, and without one there is the sign of its kind, not a green field.
 */
public final class Previews implements Function2<File, Size, Bitmap> {
    private static final String TAG = "BarqPreviews";
    private static final Previews PROGRAMS = new Previews(null);
    private static final int GRID = 12;

    private final Function2<File, Size, Bitmap> usual;

    private Previews(Function2<File, Size, Bitmap> usual) {
        this.usual = usual;
    }

    /** What makes the picture of a file of KIND at PATH, or null for one without. */
    @SuppressWarnings("unchecked")
    public static Object maker(Map<?, ?> known, Object kind, String path) {
        String name = path.toLowerCase(Locale.ROOT);
        if (name.endsWith(".exe") || name.endsWith(".scr")) return PROGRAMS;
        Object usual = known.get(kind);
        return usual != null && isFromDecoder(kind.toString(), name) ? new Previews((Function2<File, Size, Bitmap>) usual) : usual;
    }

    private static boolean isFromDecoder(String kind, String name) {
        return kind.equals("VIDEO") || name.endsWith(".heic") || name.endsWith(".heif") || name.endsWith(".avif") || name.endsWith(".hif");
    }

    @Override
    public Bitmap invoke(File file, Size size) {
        return usual == null ? ofProgram(file, size) : ofDecoder(file, size);
    }

    private static Bitmap ofProgram(File file, Size size) {
        try (RandomAccessFile open = new RandomAccessFile(file, "r")) {
            byte[] ico = ProgramIcon.of(open, size.getWidth());
            return ico == null ? null : BitmapFactory.decodeByteArray(ico, 0, ico.length);
        } catch (IOException | RuntimeException none) {
            return null;
        }
    }

    private Bitmap ofDecoder(File file, Size size) {
        Bitmap picture = null;
        try {
            picture = usual.invoke(file, size);
            if (picture != null && !isNothing(picture)) return picture;
        } catch (Exception e) {
            // Kotlin's functions do not say that they throw this one: "no picture" is an IOException.
            Log.i(TAG, "none from the media service: " + e);
        }
        String kind = file.getName().substring(file.getName().lastIndexOf('.') + 1);
        try {
            Bitmap other = isPhoto(file) ? new ExifInterface(file.getPath()).getThumbnailBitmap() : FilmPicture.of(file, size);
            Log.w(TAG, kind + ": " + (picture == null ? "none" : "green") + " from the media service, " + (other == null ? "none" : isNothing(other) ? "green" : "good")
                    + " on the other way");
            return other == null || isNothing(other) ? null : other;
        } catch (Exception e) {
            Log.w(TAG, kind + ": no picture", e);
            return null;
        }
    }

    private static boolean isPhoto(File file) {
        String name = file.getName().toLowerCase(Locale.ROOT);
        return name.endsWith(".heic") || name.endsWith(".heif") || name.endsWith(".avif") || name.endsWith(".hif");
    }

    /** Zeros in the colors of films: no red, no blue, and some green, everywhere the same. */
    static boolean isNothing(Bitmap picture) {
        Bitmap seen = picture.getConfig() == Bitmap.Config.HARDWARE ? picture.copy(Bitmap.Config.ARGB_8888, false) : picture;
        if (seen == null) return false;
        int first = seen.getPixel(seen.getWidth() / 2, seen.getHeight() / 2);
        for (int y = 0; y < GRID; y++) {
            for (int x = 0; x < GRID; x++) {
                int color = seen.getPixel((2 * x + 1) * seen.getWidth() / (2 * GRID), (2 * y + 1) * seen.getHeight() / (2 * GRID));
                int red = color >> 16 & 255, green = color >> 8 & 255, blue = color & 255;
                if (red > 12 || blue > 12 || green < 50 || green > 170 || Math.abs(green - (first >> 8 & 255)) > 6) return false;
            }
        }
        return true;
    }
}
