package com.thehosts.selection.ui.hud

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.thehosts.selection.ui.theme.HudColors

private val KeycapFill = Color(0xFFD9DBDA)
private val KeycapInk = Color(0xFF2A2B2B)

sealed interface Keycap {
    data class Letter(val text: String) : Keycap
    /** The ← → pill used for the "BODY" prompt. Tapping its halves steps left / right. */
    data object Arrows : Keycap
}

/**
 * Bottom-right prompts: `[G] PICK THE GEAR`, `[↔] BODY`, `[ESC] THE SQUAD`.
 * They are real touch targets; hardware keys are routed to the same callbacks by
 * [com.thehosts.selection.input.hostKeyHandler].
 */
@Composable
fun ControlPrompts(
    onPickGear: () -> Unit,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
    onSquad: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(18.dp), verticalAlignment = Alignment.CenterVertically) {
        Prompt(Keycap.Letter("G"), "PICK THE GEAR", onClick = onPickGear)
        ArrowsPrompt("BODY", onPrevious, onNext)
        Prompt(Keycap.Letter("ESC"), "THE SQUAD", onClick = onSquad)
    }
}

@Composable
private fun Prompt(cap: Keycap.Letter, label: String, onClick: () -> Unit) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val k by animateFloatAsState(if (pressed) 0.92f else 1f, tween(90), label = "press")
    Row(
        Modifier
            .graphicsLayer { scaleX = k; scaleY = k }
            .clickable(interaction, indication = null, role = Role.Button, onClick = onClick)
            .padding(vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(22.dp)
                .background(if (pressed) HudColors.Emerald else KeycapFill, CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                cap.text,
                style = MaterialTheme.typography.labelSmall.copy(
                    fontSize = if (cap.text.length > 1) 7.sp else 10.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 0.sp,
                ),
                color = KeycapInk,
            )
        }
        Spacer(Modifier.width(8.dp))
        PromptLabel(label)
    }
}

@Composable
private fun ArrowsPrompt(label: String, onPrevious: () -> Unit, onNext: () -> Unit) {
    Row(Modifier.padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier
                .height(22.dp)
                .widthIn(min = 40.dp)
                .background(KeycapFill, RoundedCornerShape(11.dp))
                // Left half = previous, right half = next.
                .pointerInput(Unit) {
                    detectTapGestures { pos -> if (pos.x < size.width / 2f) onPrevious() else onNext() }
                },
            contentAlignment = Alignment.Center,
        ) {
            Canvas(Modifier.size(width = 26.dp, height = 10.dp)) {
                val h = size.height
                val w = size.width
                val head = h * 0.5f
                fun arrow(fromX: Float, toX: Float) {
                    drawLine(KeycapInk, Offset(fromX, h / 2), Offset(toX, h / 2), 1.6.dp.toPx())
                    val dir = if (toX > fromX) -1f else 1f
                    drawPath(Path().apply {
                        moveTo(toX, h / 2)
                        lineTo(toX + dir * head, 0f)
                        lineTo(toX + dir * head, h)
                        close()
                    }, KeycapInk)
                }
                arrow(w * 0.42f, 0f)
                arrow(w * 0.58f, w)
            }
        }
        Spacer(Modifier.width(8.dp))
        PromptLabel(label)
    }
}

@Composable
private fun PromptLabel(text: String) {
    Text(
        text,
        style = MaterialTheme.typography.titleSmall.copy(fontSize = 17.sp, fontWeight = FontWeight.Medium, letterSpacing = 0.06.sp),
        color = HudColors.TextSecondary,
    )
}
