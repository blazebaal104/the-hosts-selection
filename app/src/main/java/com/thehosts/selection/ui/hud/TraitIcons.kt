package com.thehosts.selection.ui.hud

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.thehosts.selection.model.TraitIcon

/**
 * Hand-drawn trait glyphs. Every icon is authored on a 24 × 24 grid and scaled to the
 * composable's size, so they stay crisp at any density without vector XML.
 */
@Composable
fun TraitGlyph(icon: TraitIcon, color: Color, modifier: Modifier = Modifier, size: Dp = 30.dp) {
    Canvas(modifier.size(size)) {
        val s = this.size.minDimension / 24f
        scale(s, pivot = Offset.Zero) {
            val g = Glyph(this, color)
            when (icon) {
                TraitIcon.FLAME_FIGURE -> g.flameFigure()
                TraitIcon.CHARGE_RUNNER -> g.chargeRunner()
                TraitIcon.HOTHEAD -> g.hothead()
                TraitIcon.STEADY_HANDS -> g.crosshair()
                TraitIcon.IRON_PLATE -> g.shield()
                TraitIcon.SMOKE -> g.smoke()
                TraitIcon.MEDIC_CROSS -> g.medic()
                TraitIcon.EYE -> g.eye()
                TraitIcon.HEART_CRACK -> g.heartCrack()
            }
        }
    }
}

private class Glyph(private val d: DrawScope, private val c: Color) {
    private val stroke = Stroke(width = 1.6f, cap = StrokeCap.Round, join = StrokeJoin.Round)
    private val thin = Stroke(width = 1.1f, cap = StrokeCap.Round, join = StrokeJoin.Round)

    private fun path(block: Path.() -> Unit) = Path().apply(block)
    private fun fill(p: Path) = d.drawPath(p, c)
    private fun line(p: Path, s: Stroke = stroke) = d.drawPath(p, c, style = s)
    private fun dot(x: Float, y: Float, r: Float) = d.drawCircle(c, r, Offset(x, y))

    /** Upright figure standing in three tongues of flame. */
    fun flameFigure() {
        dot(12f, 4f, 2.1f)
        fill(path { // torso + legs as one silhouette
            moveTo(9.4f, 7.2f); lineTo(14.6f, 7.2f); lineTo(15.4f, 13.5f); lineTo(13.8f, 13.5f)
            lineTo(13.4f, 18.5f); lineTo(10.6f, 18.5f); lineTo(10.2f, 13.5f); lineTo(8.6f, 13.5f); close()
        })
        listOf(4.5f, 12f, 19.5f).forEachIndexed { i, x ->
            val h = if (i == 1) 6.5f else 5f
            fill(path {
                moveTo(x - 2.6f, 23f)
                cubicTo(x - 2.8f, 23f - h * 0.6f, x - 0.6f, 23f - h * 0.7f, x, 23f - h)
                cubicTo(x + 0.4f, 23f - h * 0.55f, x + 2.8f, 23f - h * 0.5f, x + 2.6f, 23f)
                close()
            })
        }
    }

    /** Figure lunging forward with speed chevrons. */
    fun chargeRunner() {
        dot(10.5f, 4.3f, 2f)
        line(path {
            moveTo(9.6f, 7f); lineTo(7.4f, 12.4f)           // spine, leaning
            moveTo(9f, 8.6f); lineTo(13.2f, 9.6f)           // front arm
            moveTo(8.8f, 8.8f); lineTo(5.2f, 11f)           // back arm
            moveTo(7.4f, 12.4f); lineTo(11.4f, 15f); lineTo(11f, 20.5f) // front leg
            moveTo(7.4f, 12.4f); lineTo(4.4f, 16.4f); lineTo(1.6f, 17.2f) // back leg
        })
        line(path {
            moveTo(15.5f, 10f); lineTo(18f, 12.5f); lineTo(15.5f, 15f)
            moveTo(19f, 10f); lineTo(21.5f, 12.5f); lineTo(19f, 15f)
        }, thin)
        line(path { moveTo(22.8f, 9.5f); lineTo(22.8f, 15.5f) }, thin)
    }

    /** Head in profile with a tangled scribble burst and a falling drop. */
    fun hothead() {
        line(path {
            moveTo(7f, 19f); cubicTo(5f, 15.5f, 5.5f, 10f, 10.5f, 9f)
            cubicTo(14.5f, 8.2f, 17f, 10.8f, 16.6f, 13.6f)
            lineTo(18f, 15.6f); lineTo(16.4f, 16.2f); lineTo(16f, 18.4f); lineTo(13f, 18.6f)
            lineTo(12.6f, 21.5f)
        })
        line(path { // scribble above the head
            moveTo(6f, 6.5f); cubicTo(9f, 2f, 13f, 9f, 15.5f, 4f)
            cubicTo(17.5f, 0.5f, 20.5f, 6f, 17f, 7.5f)
            cubicTo(13f, 9f, 10.5f, 3.5f, 13.5f, 2.5f)
        }, thin)
        fill(path { // drop
            moveTo(20.5f, 10f); cubicTo(21.8f, 12.4f, 22.4f, 13.4f, 21.8f, 14.4f)
            cubicTo(21.2f, 15.3f, 19.8f, 15.3f, 19.2f, 14.4f)
            cubicTo(18.6f, 13.4f, 19.2f, 12.4f, 20.5f, 10f); close()
        })
    }

    fun crosshair() {
        d.drawCircle(c, 7.5f, Offset(12f, 12f), style = stroke)
        line(path {
            moveTo(12f, 1.5f); lineTo(12f, 7f); moveTo(12f, 17f); lineTo(12f, 22.5f)
            moveTo(1.5f, 12f); lineTo(7f, 12f); moveTo(17f, 12f); lineTo(22.5f, 12f)
        })
        dot(12f, 12f, 1.4f)
    }

    fun shield() {
        line(path {
            moveTo(12f, 2f); lineTo(20f, 5f); lineTo(19.4f, 12.5f)
            cubicTo(18.8f, 17f, 15.5f, 20f, 12f, 22f)
            cubicTo(8.5f, 20f, 5.2f, 17f, 4.6f, 12.5f); lineTo(4f, 5f); close()
        })
        line(path { moveTo(8f, 11f); lineTo(16f, 11f); moveTo(8f, 14.5f); lineTo(16f, 14.5f) }, thin)
    }

    fun smoke() {
        d.drawRect(c, topLeft = Offset(2.5f, 17f), size = Size(15f, 3.2f))
        d.drawRect(c.copy(alpha = c.alpha * 0.55f), topLeft = Offset(17.8f, 17f), size = Size(3.6f, 3.2f))
        line(path {
            moveTo(19.5f, 14.5f); cubicTo(17f, 12f, 22f, 10f, 19.5f, 7.5f)
            cubicTo(17.5f, 5.5f, 21f, 3.5f, 19.5f, 1.5f)
        }, thin)
        line(path { moveTo(15.5f, 13.5f); cubicTo(13.8f, 11.5f, 17f, 9.8f, 15.2f, 7.8f) }, thin)
    }

    fun medic() {
        d.drawCircle(c, 9.5f, Offset(12f, 12f), style = stroke)
        fill(path {
            moveTo(10.2f, 6.5f); lineTo(13.8f, 6.5f); lineTo(13.8f, 10.2f); lineTo(17.5f, 10.2f)
            lineTo(17.5f, 13.8f); lineTo(13.8f, 13.8f); lineTo(13.8f, 17.5f); lineTo(10.2f, 17.5f)
            lineTo(10.2f, 13.8f); lineTo(6.5f, 13.8f); lineTo(6.5f, 10.2f); lineTo(10.2f, 10.2f); close()
        })
    }

    fun eye() {
        line(path {
            moveTo(1.5f, 12f); cubicTo(5f, 5.5f, 19f, 5.5f, 22.5f, 12f)
            cubicTo(19f, 18.5f, 5f, 18.5f, 1.5f, 12f); close()
        })
        d.drawCircle(c, 3.6f, Offset(12f, 12f), style = stroke)
        dot(12f, 12f, 1.5f)
    }

    fun heartCrack() {
        line(path {
            moveTo(12f, 21f); cubicTo(5f, 16f, 1.5f, 12f, 2.5f, 7.5f)
            cubicTo(3.5f, 3f, 9.5f, 2.5f, 12f, 6.5f)
            cubicTo(14.5f, 2.5f, 20.5f, 3f, 21.5f, 7.5f)
            cubicTo(22.5f, 12f, 19f, 16f, 12f, 21f); close()
        })
        line(path { moveTo(12f, 6.5f); lineTo(10.2f, 10.5f); lineTo(13.6f, 12.6f); lineTo(11f, 17.5f) }, thin)
    }
}
