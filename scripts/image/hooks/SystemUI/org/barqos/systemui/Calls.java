package org.barqos.systemui;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executor;
import java.util.concurrent.TimeUnit;

/**
 * What another app asks the part of the system that manages the windows, and waits for. The taskbar asks for the open windows; the
 * answer had two seconds, and on a slow computer that is still opening one there was none: every open program left the taskbar.
 */
public final class Calls {
    private static final int MOST_SECONDS = 10;

    private Calls() {}

    public static void run(Executor windows, Runnable question) throws InterruptedException {
        CountDownLatch answered = new CountDownLatch(1);
        windows.execute(new Runnable() {
            @Override
            public void run() {
                question.run();
                answered.countDown();
            }
        });
        answered.await(MOST_SECONDS, TimeUnit.SECONDS);
    }
}
