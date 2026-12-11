package com.thehosts.selection

import com.thehosts.selection.model.HostRoster
import com.thehosts.selection.stage.CarouselMath
import com.thehosts.selection.ui.HostSelectionViewModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class HostSelectionLogicTest {

    @Test
    fun leasePricesMatchTheReferenceSheet() {
        val prices = HostRoster.bodies.map { it.leaseUsd }
        assertEquals(listOf(2_250, 2_050, 300), prices)
        assertEquals(17_950, HostRoster.WALLET_USD - HostRoster.bodies[1].leaseUsd)
    }

    @Test
    fun shortestDeltaWrapsTheShortWay() {
        assertEquals(1, HostSelectionViewModel.shortestDelta(from = 2, to = 0, size = 3))
        assertEquals(-1, HostSelectionViewModel.shortestDelta(from = 0, to = 2, size = 3))
        assertEquals(0, HostSelectionViewModel.shortestDelta(from = 1, to = 1, size = 3))
    }

    @Test
    fun activeBodyStandsAtTheOriginFacingCamera() {
        val p = CarouselMath.placement(index = 1, carouselPosition = 1f, count = 3)
        assertEquals(0f, p.x, 1e-4f)
        assertEquals(0f, p.z, 1e-4f)
        assertEquals(0f, p.yawDegrees, 1e-4f)
        assertEquals(1f, p.focus, 1e-4f)
    }

    @Test
    fun inactiveBodiesSitBehindAndToTheSides() {
        val right = CarouselMath.placement(index = 2, carouselPosition = 1f, count = 3)
        val left = CarouselMath.placement(index = 0, carouselPosition = 1f, count = 3)
        assertTrue(right.x > 0.5f && right.z < -1f)
        assertTrue(left.x < -0.5f && left.z < -1f)
    }
}
