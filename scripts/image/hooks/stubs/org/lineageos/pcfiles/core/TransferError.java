package org.lineageos.pcfiles.core;

public final class TransferError {
    public TransferError(String path, TransferFailure failure, String detail) {
        throw new RuntimeException();
    }
}
