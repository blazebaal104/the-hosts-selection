package com.thehosts.selection.ui.hud

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.thehosts.selection.model.BodyTag
import com.thehosts.selection.model.TagStyle
import com.thehosts.selection.model.TraitModifier
import com.thehosts.selection.ui.theme.HudColors
import java.text.NumberFormat
import java.util.Locale

private val usd = NumberFormat.getIntegerInstance(Locale.US)

/** "$20,000". Negative values render as "-$450". */
fun formatUsd(value: Int): String = if (value < 0) "-$" + usd.format(-value) else "$" + usd.format(value)

/** "08" style two-digit numbers used by HP and the list indices. */
fun twoDigits(value: Int): String = value.toString().padStart(2, '0')

/** Vertical 1 dp hairline used between the status-strip items. */
@Composable
fun VerticalHairline(height: Dp = 22.dp, color: Color = HudColors.Hairline) {
    Box(Modifier.width(1.dp).height(height).background(color))
}

/** Horizontal 1 dp hairline. */
@Composable
fun HorizontalHairline(modifier: Modifier = Modifier, color: Color = HudColors.Hairline) {
    Box(modifier.height(1.dp).background(color))
}

/** "YOUNG" (emerald outline) / "THIN" (solid white) descriptor pills. */
@Composable
fun TagPill(tag: BodyTag) {
    val shape = RoundedCornerShape(1.dp)
    val (bg, fg, border) = when (tag.style) {
        TagStyle.OUTLINE -> Triple(Color.Transparent, HudColors.Emerald, HudColors.Emerald)
        TagStyle.SOLID -> Triple(HudColors.TextPrimary, HudColors.InkOnLight, HudColors.TextPrimary)
    }
    Box(
        Modifier
            .background(bg, shape)
            .border(1.dp, border, shape)
            .padding(horizontal = 6.dp, vertical = 2.dp),
    ) {
        Text(tag.label, style = MaterialTheme.typography.labelSmall, color = fg)
    }
}

/** "HARSH" (solid coral), "LEASE -30%" / "XP +25%" (emerald outline). */
@Composable
fun ModifierBadge(modifier: TraitModifier) {
    val shape = RoundedCornerShape(1.dp)
    val solid = modifier is TraitModifier.Severity
    Box(
        Modifier
            .then(if (solid) Modifier.background(HudColors.CoralDeep, shape) else Modifier)
            .border(1.dp, if (solid) HudColors.CoralDeep else HudColors.Emerald, shape)
            .padding(horizontal = 6.dp, vertical = 2.dp),
    ) {
        Text(
            modifier.label,
            style = MaterialTheme.typography.labelSmall,
            color = if (solid) HudColors.InkOnLight else HudColors.Emerald,
        )
    }
}

/**
 * Subtle diagonal hazard stripes drawn behind a flaw card. Stripes run bottom-left → top-right
 * at 45°, [stripeWidth] wide every [spacing]; clipped to the composable's bounds.
 */
fun Modifier.hazardStripes(
    color: Color = HudColors.HazardStripe,
    stripeWidth: Dp = 7.dp,
    spacing: Dp = 16.dp,
): Modifier = drawBehind {
    val w = stripeWidth.toPx()
    val step = spacing.toPx()
    clipRect {
        // Draw vertical bars on a canvas rotated 45° around the centre; the bar run is long
        // enough (the diagonal) to cover every corner after rotation.
        val diag = size.width + size.height
        rotate(degrees = 45f, pivot = center) {
            var x = center.x - diag
            while (x < center.x + diag) {
                drawRect(color, topLeft = Offset(x, center.y - diag), size = Size(w, diag * 2))
                x += step
            }
        }
    }
}

/** Segmented HP bar: one small block per hit point. */
@Composable
fun HpPips(hp: Int, modifier: Modifier = Modifier, color: Color = HudColors.Emerald) {
    Row(modifier.height(5.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
        repeat(hp) {
            Box(Modifier.width(5.dp).fillMaxHeight().background(color))
        }
    }
}

/** Action points as rotated diamonds ("◆◆"). */
@Composable
fun ApDiamonds(ap: Int, modifier: Modifier = Modifier, color: Color = HudColors.TextPrimary) {
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(1.dp), verticalAlignment = Alignment.CenterVertically) {
        repeat(ap) {
            Box(
                Modifier
                    .size(9.dp)
                    .drawBehind {
                        val path = Path().apply {
                            moveTo(size.width / 2, 0f)
                            lineTo(size.width, size.height / 2)
                            lineTo(size.width / 2, size.height)
                            lineTo(0f, size.height / 2)
                            close()
                        }
                        drawPath(path, color)
                    },
            )
        }
    }
}
