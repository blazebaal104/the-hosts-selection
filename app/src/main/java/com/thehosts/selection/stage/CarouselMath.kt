package com.thehosts.selection.stage

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.pow
import kotlin.math.sin

/**
 * Pure ring math for the body carousel, kept free of SceneView types so it is unit-testable.
 *
 * Bodies stand on a ring of radius [RING_RADIUS] whose front point is the world origin (where the
 * camera is focused). Ring centre = (0, 0, -R). A body at ring angle θ stands at
 * (R·sinθ, 0, -R·(1 - cosθ)) and turns by θ, so as the ring rotates each body swings round
 * into the key light and comes to face the camera exactly when it reaches the front.
 */
object CarouselMath {

    const val RING_RADIUS = 1.8f

    data class Placement(
        val x: Float,
        val z: Float,
        val yawDegrees: Float,
        /** 1 at the front of the ring, 0 directly behind. Used for light / exposure falloff. */
        val focus: Float,
    )

    /**
     * @param carouselPosition continuous (animated) carousel step; `index == position` means front.
     */
    fun placement(index: Int, carouselPosition: Float, count: Int): Placement {
        val offset = index - carouselPosition
        val angleDeg = offset * (360f / count)
        val rad = angleDeg * (PI.toFloat() / 180f)
        val c = cos(rad)
        return Placement(
            x = RING_RADIUS * sin(rad),
            z = -RING_RADIUS * (1f - c),
            yawDegrees = angleDeg,
            focus = ((c + 1f) / 2f).pow(3),
        )
    }
}
