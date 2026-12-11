package com.thehosts.selection.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable

private val HudColorScheme = darkColorScheme(
    primary = HudColors.Emerald,
    onPrimary = HudColors.InkOnLight,
    secondary = HudColors.Coral,
    background = HudColors.StudioDeep,
    onBackground = HudColors.TextPrimary,
    surface = HudColors.Panel,
    onSurface = HudColors.TextPrimary,
    onSurfaceVariant = HudColors.TextMuted,
    outline = HudColors.PanelBorder,
    error = HudColors.Coral,
)

@Composable
fun HostsTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = HudColorScheme, typography = HudTypography, content = content)
}
