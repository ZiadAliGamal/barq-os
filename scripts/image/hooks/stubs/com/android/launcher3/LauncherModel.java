package com.android.launcher3;
import com.android.launcher3.model.*;
public class LauncherModel {
    public native void enqueueModelUpdateTask(ModelUpdateTask task);
    public interface ModelUpdateTask { void execute(ModelTaskController controller, BgDataModel model, AllAppsList apps); }
}
