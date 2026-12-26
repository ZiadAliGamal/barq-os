package android.app;
public class ActivityManager {
    public static class RunningTaskInfo { public int taskId, displayId; public TaskDescription taskDescription; }
    public static class TaskDescription { public android.graphics.Bitmap getIcon() { return null; } public void setBackgroundColor(int color) { } }
    public java.util.List<RunningTaskInfo> getRunningTasks(int most) { return null; }
}
