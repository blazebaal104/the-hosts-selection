package com.thehosts.selection.ui.hud

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.lerp
import androidx.compose.ui.unit.sp
import com.thehosts.selection.model.HostNpc
import com.thehosts.selection.model.SquadMind
import com.thehosts.selection.ui.theme.HudColors

/** Left column: mind tab, the three bodies, carousel progress and caption. */
@Composable
fun BodyList(
    mind: SquadMind,
    bodies: List<HostNpc>,
    selectedIndex: Int,
    carouselPosition: Float,
    caption: String,
    onSelect: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier) {
        MindTab(mind)
        Spacer(Modifier.height(30.dp))
        Text(
            "THE JOB'S ${numberWord(bodies.size)} BODIES",
            style = MaterialTheme.typography.labelMedium,
            color = HudColors.TextMuted,
            modifier = Modifier.padding(start = 12.dp),
        )
        Spacer(Modifier.height(14.dp))
        bodies.forEachIndexed { i, body ->
            BodyRow(body = body, selected = i == selectedIndex, onClick = { onSelect(i) })
        }
        Spacer(Modifier.height(16.dp))
        CarouselProgress(position = carouselPosition, count = bodies.size, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(14.dp))
        Text(
            caption,
            style = MaterialTheme.typography.bodyMedium,
            color = HudColors.TextSecondary,
            modifier = Modifier.padding(start = 12.dp),
        )
    }
}

@Composable
private fun MindTab(mind: SquadMind) {
    Column(Modifier.padding(start = 30.dp).width(IntrinsicSize.Max)) {
        Text(
            "${twoDigits(mind.slot)} ${mind.name}",
            style = MaterialTheme.typography.titleSmall.copy(fontSize = 15.sp),
            color = HudColors.TextPrimary,
        )
        Spacer(Modifier.height(6.dp))
        Box(Modifier.fillMaxWidth().height(2.dp).background(HudColors.Emerald))
    }
}

@Composable
private fun BodyRow(body: HostNpc, selected: Boolean, onClick: () -> Unit) {
    // One driver for every property, so height, colour and type size move in lock-step.
    val t by animateFloatAsState(
        targetValue = if (selected) 1f else 0f,
        animationSpec = tween(durationMillis = 320, easing = FastOutSlowInEasing),
        label = "rowSelection",
    )
    val rowHeight = lerp(46.dp, 60.dp, t)
    val indexColor = lerp(HudColors.TextMuted, HudColors.EmeraldBright, t)
    val titleColor = lerp(HudColors.TextPrimary, Color.White, t)
    val typo = MaterialTheme.typography

    Box(
        Modifier
            .fillMaxWidth()
            .height(rowHeight)
            .background(
                Brush.horizontalGradient(
                    0f to HudColors.EmeraldRow.copy(alpha = 0.95f * t),
                    0.55f to HudColors.EmeraldDeep.copy(alpha = 0.85f * t),
                    1f to Color.Transparent,
                ),
            )
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                role = Role.Button,
                onClick = onClick,
            )
            .padding(horizontal = 12.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                twoDigits(body.slot),
                style = typo.headlineSmall.copy(
                    fontWeight = FontWeight.Medium,
                    fontSize = lerp(19.sp, 30.sp, t),
                    letterSpacing = 0.02.sp,
                ),
                color = indexColor,
                modifier = Modifier.widthIn(min = lerp(30.dp, 46.dp, t)),
            )
            Spacer(Modifier.width(lerp(10.dp, 14.dp, t)))
            Text(
                body.title,
                style = typo.titleLarge.copy(
                    fontWeight = FontWeight.Bold,
                    fontSize = lerp(18.sp, 22.sp, t),
                ),
                color = titleColor,
            )
            Spacer(Modifier.weight(1f))
            Box(contentAlignment = Alignment.CenterEnd) {
                Text(
                    formatUsd(body.leaseUsd),
                    style = typo.bodySmall.copy(fontSize = 13.sp),
                    color = HudColors.TextMuted,
                    modifier = Modifier.alpha(1f - t),
                )
                Chevron(
                    Modifier
                        .size(14.dp)
                        .graphicsLayer { alpha = t; translationX = (1f - t) * -12f },
                )
            }
        }
    }
}

@Composable
private fun Chevron(modifier: Modifier) {
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        val stroke = 2.dp.toPx()
        drawLine(HudColors.TextPrimary, Offset(w * 0.3f, h * 0.1f), Offset(w * 0.75f, h * 0.5f), stroke, StrokeCap.Square)
        drawLine(HudColors.TextPrimary, Offset(w * 0.75f, h * 0.5f), Offset(w * 0.3f, h * 0.9f), stroke, StrokeCap.Square)
    }
}

/**
 * Thin carousel indicator: a hairline track with a start dot and an emerald segment that slides
 * continuously with the 3D ring (it reads the same animated value the stage does).
 */
@Composable
private fun CarouselProgress(position: Float, count: Int, modifier: Modifier) {
    Canvas(modifier.height(6.dp)) {
        val y = size.height / 2
        val track = 1.dp.toPx()
        drawCircle(HudColors.TextSecondary, radius = 2.dp.toPx(), center = Offset(2.dp.toPx(), y))
        val x0 = 8.dp.toPx()
        val len = size.width - x0
        drawLine(HudColors.Hairline.copy(alpha = 0.18f), Offset(x0, y), Offset(size.width, y), track)

        val seg = len / count
        val start = (position.mod(count.toFloat()) / count) * len
        val end = start + seg
        val bar = 2.dp.toPx()
        drawLine(HudColors.Emerald, Offset(x0 + start, y), Offset(x0 + minOf(end, len), y), bar)
        if (end > len) { // wrap the overflow back to the start of the track
            drawLine(HudColors.Emerald, Offset(x0, y), Offset(x0 + (end - len), y), bar)
        }
    }
}

private fun numberWord(n: Int): String =
    listOf("NO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE").getOrElse(n) { n.toString() }
