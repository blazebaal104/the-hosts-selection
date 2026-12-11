package com.thehosts.selection.input

import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEvent
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.type

/** Abstract intents the screen understands, independent of the input device. */
enum class HostIntent { PREVIOUS, NEXT, PICK_GEAR, SQUAD }

/**
 * Maps keyboard, D-pad and gamepad keys to [HostIntent]s.
 *
 * | Intent    | Keyboard                    | D-pad / remote   | Gamepad        |
 * |-----------|-----------------------------|------------------|----------------|
 * | PREVIOUS  | ← ↑ A W                     | LEFT / UP        | L1, L2         |
 * | NEXT      | → ↓ D S                     | RIGHT / DOWN     | R1, R2         |
 * | PICK_GEAR | G, Enter                    | CENTER           | A, Y           |
 * | SQUAD     | Esc, Backspace              | BACK             | B              |
 *
 * Only key-down events produce an intent, so holding a key auto-repeats like a menu should.
 */
fun intentFor(event: KeyEvent): HostIntent? {
    if (event.type != KeyEventType.KeyDown) return null
    return when (event.key) {
        Key.DirectionLeft, Key.DirectionUp, Key.A, Key.W,
        Key.ButtonL1, Key.ButtonL2 -> HostIntent.PREVIOUS

        Key.DirectionRight, Key.DirectionDown, Key.D, Key.S,
        Key.ButtonR1, Key.ButtonR2 -> HostIntent.NEXT

        Key.G, Key.Enter, Key.NumPadEnter, Key.DirectionCenter,
        Key.ButtonA, Key.ButtonY -> HostIntent.PICK_GEAR

        Key.Escape, Key.Back, Key.Backspace, Key.ButtonB -> HostIntent.SQUAD

        else -> null
    }
}

/** Builds an `onPreviewKeyEvent` lambda that dispatches intents and consumes handled keys. */
fun hostKeyHandler(dispatch: (HostIntent) -> Unit): (KeyEvent) -> Boolean = { event ->
    val intent = intentFor(event)
    if (intent != null) dispatch(intent)
    // Also swallow the matching key-up so it doesn't leak to the system (e.g. Back closing the app).
    intent != null || (event.type == KeyEventType.KeyUp && intentForKeyUp(event))
}

private fun intentForKeyUp(event: KeyEvent): Boolean = when (event.key) {
    Key.Escape, Key.Back, Key.Backspace, Key.ButtonB -> true
    else -> false
}
