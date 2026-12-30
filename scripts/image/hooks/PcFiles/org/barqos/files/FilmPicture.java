package org.barqos.files;

import android.graphics.Bitmap;
import android.graphics.SurfaceTexture;
import android.media.MediaCodec;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES11Ext;
import android.opengl.GLES20;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Size;
import android.view.Surface;

import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** One picture of a film, on the way that the films on the screen take: decoder, graphics card, and back from there when it has its colors. */
final class FilmPicture {
    private static final long WAIT_US = 10_000, LATEST_MS = 5_000;
    private static final String VERTEX = "attribute vec2 at; uniform mat4 turn; varying vec2 from;"
            + "void main() { gl_Position = vec4(at * 2.0 - 1.0, 0.0, 1.0); from = (turn * vec4(at, 0.0, 1.0)).xy; }";
    private static final String FRAGMENT = "#extension GL_OES_EGL_image_external : require\nprecision mediump float;"
            + "uniform samplerExternalOES film; varying vec2 from; void main() { gl_FragColor = texture2D(film, from); }";

    private FilmPicture() {
    }

    /** Null when it has none. */
    static Bitmap of(File film, Size box) throws IOException, InterruptedException {
        MediaExtractor reader = new MediaExtractor();
        try {
            reader.setDataSource(film.getPath());
            for (int i = 0; i < reader.getTrackCount(); i++) {
                MediaFormat format = reader.getTrackFormat(i);
                if (!format.getString(MediaFormat.KEY_MIME, "").startsWith("video/")) continue;
                reader.selectTrack(i);
                // Not the first one, which is often black.
                reader.seekTo(format.getLong(MediaFormat.KEY_DURATION, 0) / 3, MediaExtractor.SEEK_TO_PREVIOUS_SYNC);
                int width = format.getInteger(MediaFormat.KEY_WIDTH), height = format.getInteger(MediaFormat.KEY_HEIGHT);
                boolean isTurned = format.getInteger(MediaFormat.KEY_ROTATION, 0) % 180 != 0;
                float shown = isTurned ? (float) height / width : (float) width / height;
                Size size = shown > (float) box.getWidth() / box.getHeight() ? new Size(box.getWidth(), Math.max(1, Math.round(box.getWidth() / shown)))
                        : new Size(Math.max(1, Math.round(box.getHeight() * shown)), box.getHeight());
                return drawn(reader, format, size);
            }
            return null;
        } finally {
            reader.release();
        }
    }

    private static Bitmap drawn(MediaExtractor reader, MediaFormat format, Size size) throws IOException, InterruptedException {
        EGLDisplay display = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
        int[] version = new int[2], count = new int[1], names = new int[1];
        EGLConfig[] configs = new EGLConfig[1];
        EGL14.eglInitialize(display, version, 0, version, 1);
        EGL14.eglChooseConfig(display, new int[] {EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_ALPHA_SIZE, 8,
                EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_PBUFFER_BIT, EGL14.EGL_NONE}, 0, configs, 0, 1, count, 0);
        if (count[0] == 0) return null;
        EGLContext context = EGL14.eglCreateContext(display, configs[0], EGL14.EGL_NO_CONTEXT, new int[] {EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE}, 0);
        EGLSurface target = EGL14.eglCreatePbufferSurface(display, configs[0],
                new int[] {EGL14.EGL_WIDTH, size.getWidth(), EGL14.EGL_HEIGHT, size.getHeight(), EGL14.EGL_NONE}, 0);
        HandlerThread thread = new HandlerThread("film-picture");
        thread.start();
        SurfaceTexture texture = null;
        Surface surface = null;
        try {
            if (!EGL14.eglMakeCurrent(display, target, target, context)) return null;
            GLES20.glGenTextures(1, names, 0);
            texture = new SurfaceTexture(names[0]);
            final CountDownLatch isThere = new CountDownLatch(1);
            texture.setOnFrameAvailableListener(new SurfaceTexture.OnFrameAvailableListener() {
                @Override
                public void onFrameAvailable(SurfaceTexture it) {
                    isThere.countDown();
                }
            }, new Handler(thread.getLooper()));
            surface = new Surface(texture);
            if (!decode(reader, format, surface, isThere)) return null;
            texture.updateTexImage();
            float[] turn = new float[16];
            texture.getTransformMatrix(turn);
            return read(size, turn);
        } finally {
            if (surface != null) surface.release();
            if (texture != null) texture.release();
            EGL14.eglMakeCurrent(display, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
            EGL14.eglDestroySurface(display, target);
            EGL14.eglDestroyContext(display, context);
            EGL14.eglReleaseThread();
            thread.quitSafely();
        }
    }

    private static boolean decode(MediaExtractor reader, MediaFormat format, Surface to, CountDownLatch isThere) throws IOException, InterruptedException {
        MediaCodec codec = MediaCodec.createDecoderByType(format.getString(MediaFormat.KEY_MIME));
        try {
            codec.configure(format, to, null, 0);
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
                codec.releaseOutputBuffer(out, info.size > 0);
                if (info.size > 0) return isThere.await(LATEST_MS, TimeUnit.MILLISECONDS);
                if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) return false;
            }
            return false;
        } finally {
            codec.release();
        }
    }

    private static Bitmap read(Size size, float[] turn) {
        int program = GLES20.glCreateProgram();
        GLES20.glAttachShader(program, shader(GLES20.GL_VERTEX_SHADER, VERTEX));
        GLES20.glAttachShader(program, shader(GLES20.GL_FRAGMENT_SHADER, FRAGMENT));
        GLES20.glLinkProgram(program);
        GLES20.glUseProgram(program);
        GLES20.glViewport(0, 0, size.getWidth(), size.getHeight());
        GLES20.glTexParameteri(GLES11Ext.GL_TEXTURE_EXTERNAL_OES, GLES20.GL_TEXTURE_MIN_FILTER, GLES20.GL_LINEAR);
        // The first line that is read is the first one of the picture, so it is drawn upside down.
        FloatBuffer corners = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()).asFloatBuffer();
        corners.put(new float[] {0, 0, 1, 0, 0, 1, 1, 1}).position(0);
        turn = turn.clone();
        for (int i = 0; i < 4; i++) {
            turn[12 + i] += turn[4 + i];
            turn[4 + i] = -turn[4 + i];
        }
        GLES20.glUniformMatrix4fv(GLES20.glGetUniformLocation(program, "turn"), 1, false, turn, 0);
        int at = GLES20.glGetAttribLocation(program, "at");
        GLES20.glEnableVertexAttribArray(at);
        GLES20.glVertexAttribPointer(at, 2, GLES20.GL_FLOAT, false, 0, corners);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
        ByteBuffer pixels = ByteBuffer.allocateDirect(size.getWidth() * size.getHeight() * 4).order(ByteOrder.nativeOrder());
        GLES20.glReadPixels(0, 0, size.getWidth(), size.getHeight(), GLES20.GL_RGBA, GLES20.GL_UNSIGNED_BYTE, pixels);
        if (GLES20.glGetError() != GLES20.GL_NO_ERROR) return null;
        Bitmap picture = Bitmap.createBitmap(size.getWidth(), size.getHeight(), Bitmap.Config.ARGB_8888);
        picture.copyPixelsFromBuffer(pixels);
        return picture;
    }

    private static int shader(int kind, String text) {
        int shader = GLES20.glCreateShader(kind);
        GLES20.glShaderSource(shader, text);
        GLES20.glCompileShader(shader);
        return shader;
    }
}
