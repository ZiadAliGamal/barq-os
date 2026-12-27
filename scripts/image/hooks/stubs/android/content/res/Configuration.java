package android.content.res;
public class Configuration {
    public static final int UI_MODE_NIGHT_MASK = 0x30, UI_MODE_NIGHT_YES = 0x20;
    public int uiMode, densityDpi;
    public final android.app.WindowConfiguration windowConfiguration = null;
    public Configuration(Configuration other) {}
    public native void setLocale(java.util.Locale locale);
    public native android.os.LocaleList getLocales();
    public native int getLayoutDirection();
}
