package com.android.launcher3;
import com.android.launcher3.model.*;
public class LauncherModel {
    public native void enqueueModelUpdateTask(ModelUpdateTask task);
    public native java.util.concurrent.CompletionStage<?> forceReload(String reason);
    public interface ModelUpdateTask { void execute(ModelTaskController controller, BgDataModel model, AllAppsList apps); }
}
