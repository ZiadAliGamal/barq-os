package org.lineageos.pcinstaller.core;
public interface FlowEvent {
    final class InstallFailed implements FlowEvent { public InstallError error; }
}
