package com.thehosts.selection.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import com.thehosts.selection.R

/** Condensed industrial display face for headers, indices and numbers. */
val Industrial = FontFamily(
    Font(R.font.barlow_condensed_medium, FontWeight.Medium),
    Font(R.font.barlow_condensed_semibold, FontWeight.SemiBold),
    Font(R.font.barlow_condensed_bold, FontWeight.Bold),
)

/** Crisp semi-condensed UI face for descriptions and captions. */
val UiBody = FontFamily(
    Font(R.font.barlow_semi_condensed_regular, FontWeight.Normal),
    Font(R.font.barlow_semi_condensed_medium, FontWeight.Medium),
    Font(R.font.barlow_semi_condensed_semibold, FontWeight.SemiBold),
)

/**
 * Material3 [Typography] slots mapped onto the HUD's roles, so composables read
 * `MaterialTheme.typography.x` and the whole look can be retuned here.
 */
val HudTypography = Typography(
    // "THE HOSTS"
    displaySmall = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.SemiBold, fontSize = 40.sp, letterSpacing = 0.02.em, lineHeight = 42.sp),
    // "24 · WOMAN" in the header card
    headlineMedium = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.Bold, fontSize = 30.sp, letterSpacing = 0.02.em, lineHeight = 32.sp),
    // Stat values "08", "70"; selected row title
    headlineSmall = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.Medium, fontSize = 26.sp, lineHeight = 28.sp),
    // List row titles "37 · MAN"; footer price
    titleLarge = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.SemiBold, fontSize = 20.sp, letterSpacing = 0.03.em, lineHeight = 22.sp),
    // Trait names "SCORCHED"
    titleMedium = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, letterSpacing = 0.06.em, lineHeight = 19.sp),
    // Tab "01 RAY", status strip
    titleSmall = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, letterSpacing = 0.08.em, lineHeight = 16.sp),
    // Trait descriptions, caption
    bodyMedium = TextStyle(fontFamily = UiBody, fontWeight = FontWeight.Normal, fontSize = 14.sp, lineHeight = 19.sp),
    bodySmall = TextStyle(fontFamily = UiBody, fontWeight = FontWeight.Normal, fontSize = 12.sp, lineHeight = 16.sp),
    // Uppercase micro labels: "HP", "THE JOB'S THREE BODIES", "RAY'S BODY · 02 / 03"
    labelLarge = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.SemiBold, fontSize = 13.sp, letterSpacing = 0.12.em, lineHeight = 15.sp),
    labelMedium = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, letterSpacing = 0.14.em, lineHeight = 13.sp),
    labelSmall = TextStyle(fontFamily = Industrial, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 0.12.em, lineHeight = 12.sp),
)
