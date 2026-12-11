package com.thehosts.selection.ui.theme

import androidx.compose.ui.graphics.Color

/** Palette sampled from the reference frame. */
object HudColors {
    // Studio / background
    val StudioDeep = Color(0xFF121212)
    val StudioMid = Color(0xFF1B1B1B)
    val StudioLight = Color(0xFF262626)
    val Vignette = Color(0xFF0A0A0A)

    // Panels
    val Panel = Color(0xE01C1D1D)          // stat + trait cards
    val PanelRaised = Color(0xF0212322)
    val PanelBorder = Color(0xFF2E3130)
    val Hairline = Color(0x4DFFFFFF)       // 30 % white, 1 dp dividers

    // Emerald accent
    val Emerald = Color(0xFF5BD98A)        // titles, pips, indices
    val EmeraldBright = Color(0xFF7CF0A6)
    val EmeraldDeep = Color(0xFF1E3A29)    // selected-row gradient start
    val EmeraldRow = Color(0xFF2F6B45)     // selected-row gradient, brighter left edge
    val EmeraldBorder = Color(0xFF3F8A5C)  // header card border
    val EmeraldPanel = Color(0xF0182A1F)   // header card fill

    // Flaw / danger
    val Coral = Color(0xFFF08463)
    val CoralDeep = Color(0xFFE2704E)
    val HazardStripe = Color(0x14FFFFFF)

    // Text
    val TextPrimary = Color(0xFFF2F2F0)
    val TextSecondary = Color(0xFFC9CCCA)
    val TextMuted = Color(0xFF8E9290)
    val TextDim = Color(0xFF6A6E6C)
    val InkOnLight = Color(0xFF141414)
}
