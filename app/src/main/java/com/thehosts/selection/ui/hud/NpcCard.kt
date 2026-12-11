package com.thehosts.selection.ui.hud

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateIntAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.thehosts.selection.model.HostNpc
import com.thehosts.selection.model.NpcStats
import com.thehosts.selection.model.NpcTrait
import com.thehosts.selection.model.SquadMind
import com.thehosts.selection.model.TraitKind
import com.thehosts.selection.model.TraitModifier
import com.thehosts.selection.ui.theme.HudColors

/**
 * Centre-left detail column: header box, 4-up stat grid, perk/flaw stack and cost footer.
 * The body-specific blocks cross-fade when the selection changes; the money in the footer
 * counts to its new value.
 */
@Composable
fun NpcDetailCard(
    mind: SquadMind,
    host: HostNpc,
    bodyCount: Int,
    walletUsd: Int,
    modifier: Modifier = Modifier,
) {
    Column(modifier) {
        AnimatedContent(
            targetState = host,
            transitionSpec = {
                (fadeIn(tween(260, delayMillis = 60)) + slideInVertically(tween(320, easing = FastOutSlowInEasing)) { it / 24 })
                    .togetherWith(fadeOut(tween(140)))
            },
            contentKey = { it.id },
            label = "npcCard",
        ) { h ->
            Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                HeaderBox(mind, h, bodyCount)
                StatsGrid(h.stats)
                h.traits.sortedBy { it.kind }.forEach { TraitCard(it) }
            }
        }
        Spacer(Modifier.height(5.dp))
        CostFooter(host = host, walletUsd = walletUsd)
    }
}

@Composable
private fun HeaderBox(mind: SquadMind, host: HostNpc, bodyCount: Int) {
    Row(
        Modifier
            .fillMaxWidth()
            .background(HudColors.EmeraldPanel)
            .border(1.dp, HudColors.EmeraldBorder)
            .padding(start = 11.dp, top = 10.dp, bottom = 9.dp, end = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(
                "${mind.name}'S BODY · ${twoDigits(host.slot)} / ${twoDigits(bodyCount)}",
                style = MaterialTheme.typography.labelMedium,
                color = HudColors.TextSecondary,
            )
            Spacer(Modifier.height(5.dp))
            Text(host.title, style = MaterialTheme.typography.headlineMedium, color = HudColors.TextPrimary)
            Spacer(Modifier.height(6.dp))
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Text(
                    "${host.heightCm} CM",
                    style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
                    color = HudColors.TextSecondary,
                )
                host.tags.forEach { TagPill(it) }
            }
        }
        Portrait(host.portraitAsset, Modifier.size(width = 64.dp, height = 68.dp))
    }
}

@Composable
private fun StatsGrid(stats: NpcStats) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        StatCell("HP", twoDigits(stats.hp), Modifier.weight(1f)) { HpPips(stats.hp) }
        StatCell("AP", stats.ap.toString(), Modifier.weight(1f)) { ApDiamonds(stats.ap) }
        StatCell("AIM", stats.aim.toString(), Modifier.weight(1f))
        StatCell("MOVE", stats.move.toString(), Modifier.weight(1f))
    }
}

@Composable
private fun StatCell(
    label: String,
    value: String,
    modifier: Modifier,
    indicator: (@Composable () -> Unit)? = null,
) {
    Column(
        modifier
            .height(76.dp)
            .background(HudColors.Panel)
            .border(1.dp, HudColors.PanelBorder)
            .padding(start = 11.dp, top = 10.dp, end = 6.dp, bottom = 9.dp),
    ) {
        Text(label, style = MaterialTheme.typography.labelMedium, color = HudColors.TextSecondary)
        Spacer(Modifier.height(6.dp))
        Text(value, style = MaterialTheme.typography.headlineSmall, color = HudColors.TextPrimary)
        Spacer(Modifier.weight(1f))
        indicator?.invoke()
    }
}

@Composable
private fun TraitCard(trait: NpcTrait) {
    val flaw = trait.kind == TraitKind.FLAW
    val accent = if (flaw) HudColors.Coral else HudColors.Emerald
    Row(
        Modifier
            .fillMaxWidth()
            .background(HudColors.Panel)
            .then(if (flaw) Modifier.hazardStripes() else Modifier)
            .border(1.dp, HudColors.PanelBorder)
            .padding(start = 10.dp, top = 9.dp, end = 10.dp, bottom = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        TraitGlyph(trait.icon, color = accent, size = 28.dp)
        Spacer(Modifier.width(12.dp))
        Column {
            Text(trait.name, style = MaterialTheme.typography.titleMedium, color = accent)
            Spacer(Modifier.height(2.dp))
            Text(trait.description, style = MaterialTheme.typography.bodyMedium, color = HudColors.TextSecondary)
            if (trait.modifiers.isNotEmpty()) {
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                    // Severity first, then lease / xp — the order the reference uses.
                    trait.modifiers
                        .sortedBy { if (it is TraitModifier.Severity) 0 else 1 }
                        .forEach { ModifierBadge(it) }
                }
            }
        }
    }
}

@Composable
private fun CostFooter(host: HostNpc, walletUsd: Int) {
    val price by animateIntAsState(host.leaseUsd, tween(420, easing = FastOutSlowInEasing), label = "price")
    val remaining = walletUsd - price
    val remainingColor = if (walletUsd - host.leaseUsd < 0) HudColors.Coral else HudColors.TextSecondary
    Row(
        Modifier
            .fillMaxWidth()
            .height(44.dp)
            .background(HudColors.Panel)
            .border(1.dp, HudColors.PanelBorder)
            .padding(horizontal = 11.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            "LEASE · ${host.leaseHours} H",
            style = MaterialTheme.typography.labelLarge,
            color = HudColors.TextSecondary,
            modifier = Modifier.padding(top = 3.dp),
        )
        Spacer(Modifier.width(9.dp))
        Text(
            formatUsd(price),
            style = MaterialTheme.typography.titleLarge.copy(fontSize = 22.sp, fontWeight = FontWeight.Bold),
            color = HudColors.TextPrimary,
        )
        Spacer(Modifier.weight(1f))
        Box(Modifier.padding(top = 3.dp)) {
            Text(
                "${formatUsd(remaining)} LEFT",
                style = MaterialTheme.typography.labelLarge,
                color = remainingColor,
            )
        }
    }
}
