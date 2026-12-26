package android.app;
public class WallpaperManager {
    public static final int FLAG_SYSTEM = 1;
    public native WallpaperColors getWallpaperColors(int which, int userId);
}
