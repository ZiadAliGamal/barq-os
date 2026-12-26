package com.android.server.net;
public class NetworkPolicyManagerService {
    public native int getUidPolicy(int uid);
    public native void addUidPolicy(int uid, int policy);
    public native void removeUidPolicy(int uid, int policy);
}
