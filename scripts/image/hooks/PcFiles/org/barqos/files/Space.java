package org.barqos.files;

import android.app.ActivityThread;
import android.content.Context;
import android.content.res.Resources;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.system.ErrnoException;
import android.system.Os;
import android.system.OsConstants;
import android.text.format.Formatter;
import android.util.Log;
import android.widget.Toast;

import org.lineageos.pcfiles.core.TransferError;
import org.lineageos.pcfiles.core.TransferFailure;
import org.lineageos.pcfiles.core.TransferKind;
import org.lineageos.pcfiles.core.TransferRequest;
import org.lineageos.pcfiles.core.TransferResult;

import java.io.BufferedReader;
import java.io.Closeable;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Enumeration;
import java.util.List;
import java.util.Locale;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/**
 * packages/apps/PcFiles 0008: a copy, a move or an archive that does not fit is refused before anything is written, with the reason. It
 * began, stopped in the middle, and said only that a file was not copied. And a file is only taken away from its old place when the new
 * one is on the disk whole: a disk that is full, or a stick that is pulled out, may say so as late as that.
 */
public final class Space {
    private static final String TAG = "BarqSpace";
    /** One byte more is no file for FAT32. */
    private static final long FAT_LIMIT = 0xffffffffL;
    /** The system itself needs some of its disk. */
    private static final long RESERVE = 200L << 20;
    /** Smaller ones are written so soon that waiting for each would only make many of them slow. */
    private static final long WORTH_WAITING = 1L << 20;
    private static final long TELL_AGAIN_MS = 10_000;

    private static long lastTold;

    private Space() {
    }

    // ---- before ----

    /** The end of a transfer that cannot work, or null. */
    public static TransferResult refuse(TransferRequest request) {
        try {
            String reason = reasonAgainst(request);
            if (reason == null) return null;
            tell(reason);
            List<Object> errors = new ArrayList<>();
            for (Object source : request.sources) errors.add(new TransferError((String) source, TransferFailure.IO, reason));
            return new TransferResult(new ArrayList<Object>(), errors, false);
        } catch (RuntimeException e) {
            Log.w(TAG, "not known", e);
            return null;
        }
    }

    private static String reasonAgainst(TransferRequest request) {
        File to = new File(request.targetDir);
        boolean isFat = isFat(to);
        Sum sum = new Sum();
        for (Object source : request.sources) {
            File from = new File((String) source);
            // On the same disk it only gets another place.
            if (request.kind == TransferKind.MOVE && isSameDisk(from, to)) continue;
            // In its own folder it gets another name, and replaces nothing.
            sum.add(from, to.equals(from.getParentFile()) ? null : new File(to, from.getName()));
        }
        if (isFat && sum.largest > FAT_LIMIT) return tooLarge(sum.nameOfLargest, sum.largest);
        return missing(to, sum.bytes + sum.largestReplaced);
    }

    /** What it takes, where a file that is there already is replaced by one that is written beside it first. */
    private static final class Sum {
        long bytes, largest, largestReplaced;
        String nameOfLargest = "";

        void add(File from, File to) {
            if (Files.isSymbolicLink(from.toPath())) return;
            if (from.isDirectory()) {
                File[] inside = from.listFiles();
                if (inside != null) for (File each : inside) add(each, to == null ? null : new File(to, each.getName()));
                return;
            }
            long size = from.length();
            if (size > largest) {
                largest = size;
                nameOfLargest = from.getName();
            }
            if (to != null && to.isFile()) {
                bytes += Math.max(0, size - to.length());
                largestReplaced = Math.max(largestReplaced, Math.min(size, to.length()));
            } else {
                bytes += size;
            }
        }
    }

    /** Before an archive is unpacked. */
    public static void beforeUnpacking(File archive, File to) throws IOException {
        String reason;
        try (ZipFile zip = new ZipFile(archive, java.nio.charset.StandardCharsets.ISO_8859_1)) {
            long bytes = 0, largest = 0;
            String name = "";
            for (Enumeration<? extends ZipEntry> all = zip.entries(); all.hasMoreElements(); ) {
                ZipEntry entry = all.nextElement();
                long size = Math.max(0, entry.getSize());
                bytes += size;
                if (size > largest) {
                    largest = size;
                    name = entry.getName();
                }
            }
            reason = largest > FAT_LIMIT && isFat(to) ? tooLarge(name.substring(name.lastIndexOf('/') + 1), largest) : missing(to, bytes);
        } catch (IOException | RuntimeException e) {
            // Whoever unpacks it says what is wrong with it.
            return;
        }
        if (reason == null) return;
        tell(reason);
        throw new IOException(reason);
    }

    private static String missing(File to, long needed) {
        // A network folder that does not say how large it is.
        if (needed <= 0 || to.getTotalSpace() <= 0) return null;
        long free = to.getUsableSpace() - (to.getPath().startsWith("/storage/emulated/") ? RESERVE : 0);
        if (needed <= free) return null;
        Context context = ActivityThread.currentApplication();
        return noSpace(context) + "\n" + own(context, "property_free_space", "Free space") + ": " + size(Math.max(0, free)) + " (" + size(needed) + ")";
    }

    private static String size(long bytes) {
        return Formatter.formatFileSize(ActivityThread.currentApplication(), bytes);
    }

    private static boolean isSameDisk(File from, File to) {
        try {
            return Os.lstat(from.getPath()).st_dev == Os.stat(to.getPath()).st_dev;
        } catch (ErrnoException e) {
            return false;
        }
    }

    /** /storage/1234-ABCD is a view of /mnt/media_rw/1234-ABCD, and that one says how the disk is formatted. */
    private static boolean isFat(File to) {
        String[] parts = to.getPath().split("/");
        if (parts.length < 3 || !parts[1].equals("storage")) return false;
        String disk = "/mnt/media_rw/" + parts[2];
        try (BufferedReader mounts = new BufferedReader(new FileReader("/proc/self/mounts"))) {
            for (String line = mounts.readLine(); line != null; line = mounts.readLine()) {
                String[] words = line.split(" ");
                if (words.length > 2 && words[1].equals(disk)) return words[2].equals("vfat") || words[2].equals("msdos");
            }
        } catch (IOException e) {
            Log.w(TAG, "mounts", e);
        }
        return false;
    }

    // ---- after ----

    /** In the place of close() for the new file: it is whole, or there is an error, and then the old one stays. */
    public static void finish(Closeable file, File source) throws IOException {
        try (FileOutputStream out = (FileOutputStream) file) {
            long written = out.getChannel().position();
            if (written < source.length()) throw new IOException("Short read of " + source.getPath());
            if (written >= WORTH_WAITING) out.getFD().sync();
            if (out.getChannel().size() != written) throw new IOException("Short write of " + source.getPath());
        }
    }

    /** What another app gives, into a file that is new: half of one is none. */
    public static long copy(InputStream from, OutputStream to) throws IOException {
        long count = 0;
        try {
            byte[] part = new byte[1 << 16];
            for (int size = from.read(part); size >= 0; size = from.read(part)) {
                to.write(part, 0, size);
                count += size;
            }
            if (to instanceof FileOutputStream && count >= WORTH_WAITING) ((FileOutputStream) to).getFD().sync();
            return count;
        } catch (IOException | RuntimeException e) {
            if (to instanceof FileOutputStream) forget((FileOutputStream) to);
            throw e;
        }
    }

    private static void forget(FileOutputStream file) {
        try (ParcelFileDescriptor same = ParcelFileDescriptor.dup(file.getFD())) {
            String path = Os.readlink("/proc/self/fd/" + same.getFd());
            if (path.startsWith("/")) new File(path).delete();
        } catch (IOException | ErrnoException e) {
            Log.w(TAG, "a half file stays", e);
        }
    }

    // ---- the reason ----

    /** Every error of a file, as it is noted down. The usual message only counts them. */
    public static void onError(String path, String detail) {
        if (detail == null) return;
        Context context = ActivityThread.currentApplication();
        if (context == null) return;
        if (detail.contains("ENOSPC") || detail.contains("No space left") || detail.contains("EDQUOT")) tell(noSpace(context));
        else if (detail.contains("EFBIG") || detail.contains("File too large")) tell(tooLarge(new File(path).getName(), new File(path).length()));
    }

    private static String tooLarge(String name, long size) {
        String about = "“" + name + "” (" + size(size) + ")";
        switch (Locale.getDefault().getLanguage()) {
            case "ar": return about + ": هذا القرص بنظام FAT32، ولا يقبل ملفًا أكبر من 4 جيجابايت. يقبله exFAT.";
            case "en": return about + ": this drive is formatted as FAT32, which takes no file over 4 GB. exFAT does.";
            default: return about + ": FAT32 ≤ 4 GB";
        }
    }

    /** The App center has this sentence in all languages. */
    private static String noSpace(Context context) {
        try {
            Resources there = context.getPackageManager().getResourcesForApplication("org.barqos.apps");
            return there.getString(there.getIdentifier("failure_space", "string", "org.barqos.apps"));
        } catch (android.content.pm.PackageManager.NameNotFoundException | RuntimeException e) {
            return "There is not enough free space on the disk.";
        }
    }

    private static String own(Context context, String name, String otherwise) {
        int id = context.getResources().getIdentifier(name, "string", context.getPackageName());
        return id == 0 ? otherwise : context.getString(id);
    }

    private static synchronized void tell(final String reason) {
        long now = android.os.SystemClock.uptimeMillis();
        if (lastTold != 0 && now - lastTold < TELL_AGAIN_MS) return;
        lastTold = now;
        new Handler(Looper.getMainLooper()).post(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(ActivityThread.currentApplication(), reason, Toast.LENGTH_LONG).show();
            }
        });
    }
}
