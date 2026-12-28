package android.app;
public interface IActivityManager {
    void setProcessImportant(android.os.IBinder token, int pid, boolean isImportant, String reason) throws android.os.RemoteException;
}
