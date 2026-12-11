package com.thehosts.selection.ui.hud

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.thehosts.selection.ui.theme.HudColors
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

private val dateFormat = DateTimeFormatter.ofPattern("yyyy · dd MMM · HH:mm", Locale.US)

/** "2037 · 11 NOV · 02:10" */
fun formatInWorld(time: LocalDateTime): String = dateFormat.format(time).uppercase(Locale.US)

@Composable
fun HeaderBar(
    walletUsd: Int,
    location: String,
    inWorldTime: LocalDateTime,
    modifier: Modifier = Modifier,
) {
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.Top) {
        Column {
            Text("THE HOSTS", style = MaterialTheme.typography.displaySmall, color = HudColors.TextPrimary)
            Spacer(Modifier.height(10.dp))
            Text(
                "HOST SELECTION · CREATOR'S STUDIO",
                style = MaterialTheme.typography.labelLarge,
                color = HudColors.TextSecondary,
            )
        }
        Spacer(Modifier.weight(1f))
        StatusStrip(walletUsd, location, inWorldTime, Modifier.padding(top = 8.dp))
    }
}

@Composable
private fun StatusStrip(walletUsd: Int, location: String, time: LocalDateTime, modifier: Modifier) {
    Row(
        modifier,
        horizontalArrangement = Arrangement.spacedBy(16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            formatUsd(walletUsd),
            style = MaterialTheme.typography.titleLarge.copy(fontWeight = FontWeight.SemiBold, fontSize = 19.sp),
            color = HudColors.TextPrimary,
        )
        VerticalHairline()
        Text(location, style = MaterialTheme.typography.titleSmall, color = HudColors.TextSecondary)
        VerticalHairline()
        Text(
            formatInWorld(time),
            style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium, fontSize = 15.sp),
            color = HudColors.TextSecondary,
        )
    }
}
