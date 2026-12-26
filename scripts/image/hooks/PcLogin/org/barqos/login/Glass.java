package org.barqos.login;

import androidx.compose.runtime.State;

import kotlin.jvm.functions.Function0;

/**
 * How much of the glass its surroundings leave to see. The system draws the blur behind the glass, so the opacity of a
 * layer around it does not reach the blur: when a sign-in panel opened, the empty panes of the accounts' cards stayed on
 * the screen. The glass asks here while it is drawn, and is drawn again when the answer changes.
 */
public final class Glass implements Function0<Float> {
    /** The glass of the accounts' cards, and that of the toolbar. */
    public static final Glass CARDS = new Glass(), TOOLBAR = new Glass();

    private State<Float> mHidden;

    private Glass() {}

    /** The layer around the cards fades with this: 0 all to see, 1 nothing. */
    public static void cards(State<Float> hidden) {
        CARDS.mHidden = hidden;
    }

    public static void toolbar(State<Float> hidden) {
        TOOLBAR.mHidden = hidden;
    }

    @Override
    public Float invoke() {
        return mHidden == null ? 1f : 1f - mHidden.getValue();
    }
}
