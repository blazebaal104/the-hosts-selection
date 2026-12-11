package com.thehosts.selection.ui.hud

import android.graphics.BitmapFactory
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import com.thehosts.selection.ui.theme.HudColors
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * Square mugshot. Loads `assets/<portraitAsset>` off the main thread; until it exists (or if it
 * never does) a neutral studio silhouette is drawn so the card never shows a hole.
 *
 * Tip: render the portraits from the same .glb in Blender with the studio HDRI (see the asset
 * guide) so the thumbnail and the live 3D body match.
 */
@Composable
fun Portrait(assetPath: String?, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val bitmap by produceState<ImageBitmap?>(initialValue = null, assetPath) {
        value = assetPath?.let { path ->
            withContext(Dispatchers.IO) {
                runCatching {
                    context.assets.open(path).use { BitmapFactory.decodeStream(it)?.asImageBitmap() }
                }.getOrNull()
            }
        }
    }

    Box(
        modifier.background(
            Brush.verticalGradient(listOf(Color(0xFF3A3B3A), Color(0xFF232423))),
        ),
    ) {
        val image = bitmap
        if (image != null) {
            Image(image, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
        } else {
            SilhouettePlaceholder(Modifier.fillMaxSize())
        }
    }
}

@Composable
private fun SilhouettePlaceholder(modifier: Modifier) {
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        val c = HudColors.TextDim
        drawOval(c, topLeft = Offset(w * 0.33f, h * 0.16f), size = Size(w * 0.34f, h * 0.42f))
        val shoulders = Path().apply {
            moveTo(w * 0.08f, h)
            cubicTo(w * 0.1f, h * 0.72f, w * 0.3f, h * 0.66f, w * 0.5f, h * 0.66f)
            cubicTo(w * 0.7f, h * 0.66f, w * 0.9f, h * 0.72f, w * 0.92f, h)
            close()
        }
        drawPath(shoulders, c)
    }
}
