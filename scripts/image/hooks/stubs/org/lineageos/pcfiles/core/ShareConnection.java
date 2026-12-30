package org.lineageos.pcfiles.core;

public final class ShareConnection {
    public final String id, name, host, path, user, domain;
    public final ShareProtocol protocol;
    public final int port;
    public final boolean isGuest, autoConnect;

    public ShareConnection(String id, ShareProtocol protocol, String name, String host, int port, String path, String user, String domain, boolean isGuest,
            boolean autoConnect) {
        throw new RuntimeException();
    }
}
