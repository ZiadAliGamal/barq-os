package org.barqos.files;

import android.graphics.Bitmap;
import android.graphics.Matrix;
import android.graphics.Rect;
import android.media.Image;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.util.Size;

import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * One picture of a film without the graphics card: a decoder that runs on the processor writes it, and it is read from the same memory.
 * It was drawn with OpenGL first, and that took the whole app down now and then: its own window is drawn with OpenGL at the same time.
 */
final class FilmPicture {
    private static final long WAIT_US = 10_000, LATEST_MS = 5_000;
    /** ImageFormat.YCBCR_P010: two bytes for each value, the low one first. */
    private static final int TEN_BITS = 54;

    private FilmPicture() {
    }

    /** Null when it has none. One at a time: a folder full of films must not take the whole computer. */
    static synchronized Bitmap of(File film, Size box) throws IOException {
        MediaExtractor reader = new MediaExtractor();
        try {
            reader.setDataSource(film.getPath());
            for (int i = 0; i < reader.getTrackCount(); i++) {
                MediaFormat format = reader.getTrackFormat(i);
                String kind = format.getString(MediaFormat.KEY_MIME, "");
                if (!kind.startsWith("video/")) continue;
                String decoder = decoder(kind);
                if (decoder == null) return null;
                reader.selectTrack(i);
                // Not the first one, which is often black.
                reader.seekTo(format.getLong(MediaFormat.KEY_DURATION, 0) / 3, MediaExtractor.SEEK_TO_PREVIOUS_SYNC);
                return decoded(reader, format, decoder, box);
            }
            return null;
        } finally {
            reader.release();
        }
    }

    private static String decoder(String kind) {
        for (MediaCodecInfo each : new MediaCodecList(MediaCodecList.REGULAR_CODECS).getCodecInfos()) {
            if (each.isEncoder() || !each.isSoftwareOnly()) continue;
            for (String type : each.getSupportedTypes()) if (type.equalsIgnoreCase(kind)) return each.getName();
        }
        return null;
    }

    private static Bitmap decoded(MediaExtractor reader, MediaFormat format, String decoder, Size box) throws IOException {
        int turned = format.getInteger(MediaFormat.KEY_ROTATION, 0);
        format.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
        MediaCodec codec = MediaCodec.createByCodecName(decoder);
        try {
            codec.configure(format, null, null, 0);
            codec.start();
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            long latest = System.nanoTime() + LATEST_MS * 1_000_000;
            boolean isEnd = false;
            while (System.nanoTime() < latest) {
                int in = isEnd ? -1 : codec.dequeueInputBuffer(WAIT_US);
                if (in >= 0) {
                    int length = reader.readSampleData(codec.getInputBuffer(in), 0);
                    isEnd = length < 0;
                    codec.queueInputBuffer(in, 0, Math.max(0, length), Math.max(0, reader.getSampleTime()), isEnd ? MediaCodec.BUFFER_FLAG_END_OF_STREAM : 0);
                    reader.advance();
                }
                int out = codec.dequeueOutputBuffer(info, WAIT_US);
                if (out < 0) continue;
                if (info.size > 0) {
                    try (Image image = codec.getOutputImage(out)) {
                        return image == null ? null : read(image, turned, box, isWide(codec.getOutputFormat()));
                    }
                }
                codec.releaseOutputBuffer(out, false);
                if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) return null;
            }
            return null;
        } finally {
            codec.release();
        }
    }

    /** Films of today use the colors of BT.709, small old ones those of BT.601. */
    private static boolean isWide(MediaFormat format) {
        int standard = format.getInteger(MediaFormat.KEY_COLOR_STANDARD, 0);
        if (standard != 0) return standard != MediaFormat.COLOR_STANDARD_BT601_PAL && standard != MediaFormat.COLOR_STANDARD_BT601_NTSC;
        return format.getInteger(MediaFormat.KEY_HEIGHT, 0) >= 720;
    }

    private static Bitmap read(Image image, int turned, Size box, boolean isWide) {
        Rect part = image.getCropRect();
        boolean isOnItsSide = turned % 180 != 0;
        float scale = Math.min(1, Math.min((float) (isOnItsSide ? box.getHeight() : box.getWidth()) / part.width(),
                (float) (isOnItsSide ? box.getWidth() : box.getHeight()) / part.height()));
        int width = Math.max(1, Math.round(part.width() * scale)), height = Math.max(1, Math.round(part.height() * scale));
        Image.Plane[] planes = image.getPlanes();
        ByteBuffer[] all = new ByteBuffer[3];
        for (int i = 0; i < 3; i++) all[i] = planes[i].getBuffer().order(ByteOrder.nativeOrder());
        int high = image.getFormat() == TEN_BITS ? 1 : 0;
        // The average of a few points for each one, or thin lines would look torn.
        int points = Math.max(1, Math.min(4, Math.round(1 / scale)));
        int[] colors = new int[width * height];
        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {
                int[] sum = new int[3];
                for (int p = 0; p < points * points; p++) {
                    int fromX = part.left + Math.min(part.width() - 1, (int) ((x + (p % points + .5f) / points) / scale));
                    int fromY = part.top + Math.min(part.height() - 1, (int) ((y + (p / points + .5f) / points) / scale));
                    for (int i = 0; i < 3; i++) {
                        int half = i == 0 ? 0 : 1;
                        sum[i] += all[i].get((fromY >> half) * planes[i].getRowStride() + (fromX >> half) * planes[i].getPixelStride() + high) & 255;
                    }
                }
                float count = points * points;
                colors[y * width + x] = color(sum[0] / count, sum[1] / count, sum[2] / count, isWide);
            }
        }
        Bitmap picture = Bitmap.createBitmap(colors, width, height, Bitmap.Config.ARGB_8888);
        if (turned % 360 == 0) return picture;
        Matrix turn = new Matrix();
        turn.postRotate(turned);
        return Bitmap.createBitmap(picture, 0, 0, width, height, turn, true);
    }

    private static int color(float light, float blue, float red, boolean isWide) {
        float y = 1.164f * (light - 16), u = blue - 128, v = red - 128;
        return 0xff000000 | whole(y + (isWide ? 1.793f : 1.596f) * v) << 16
                | whole(y - (isWide ? .213f : .392f) * u - (isWide ? .533f : .813f) * v) << 8
                | whole(y + (isWide ? 2.112f : 2.017f) * u);
    }

    private static int whole(float value) {
        return Math.max(0, Math.min(255, Math.round(value)));
    }
}
