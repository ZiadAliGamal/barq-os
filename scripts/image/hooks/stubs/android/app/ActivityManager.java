package android.app;
public class ActivityManager {
    public static IActivityManager getService() { return null; }
    public static class RunningTaskInfo { public int taskId, displayId; public android.content.ComponentName baseActivity; public android.content.res.Configuration configuration; public TaskDescription taskDescription; }
    public static class TaskDescription { public android.graphics.Bitmap getIcon() { return null; } public void setBackgroundColor(int color) { } }
    public java.util.List<RunningTaskInfo> getRunningTasks(int most) { return null; }
}
