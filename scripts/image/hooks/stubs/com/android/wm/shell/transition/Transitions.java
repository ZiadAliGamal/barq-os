package com.android.wm.shell.transition;

import android.window.WindowContainerTransaction;

public class Transitions {
    public interface TransitionFinishCallback { void onTransitionFinished(WindowContainerTransaction wct); }
}
