package com.thehosts.selection.ui

import androidx.compose.runtime.Immutable
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.thehosts.selection.model.HostNpc
import com.thehosts.selection.model.HostRoster
import com.thehosts.selection.model.SquadMind
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.time.LocalDateTime

@Immutable
data class HostSelectionUiState(
    val mind: SquadMind,
    val bodies: List<HostNpc>,
    val selectedIndex: Int,
    /**
     * Unbounded carousel position. Each step left/right adds ±1, so the 3D ring always turns the
     * short way and never "rewinds" when wrapping from the last body to the first.
     * `selectedIndex == carouselStep.mod(bodies.size)` always holds.
     */
    val carouselStep: Int,
    val walletUsd: Int,
    val location: String,
    val inWorldTime: LocalDateTime,
    val caption: String,
) {
    val selected: HostNpc get() = bodies[selectedIndex]
    val remainingUsd: Int get() = walletUsd - selected.leaseUsd
    val canAfford: Boolean get() = remainingUsd >= 0
}

sealed interface HostSelectionEvent {
    data class GearRequested(val host: HostNpc) : HostSelectionEvent
    data object SquadRequested : HostSelectionEvent
    data class CannotAfford(val host: HostNpc, val shortByUsd: Int) : HostSelectionEvent
}

class HostSelectionViewModel(
    mind: SquadMind = HostRoster.mind,
    bodies: List<HostNpc> = HostRoster.bodies,
    walletUsd: Int = HostRoster.WALLET_USD,
    initialIndex: Int = 1,
    /** Real milliseconds per in-world minute. 0 disables the clock (tests, screenshots). */
    private val clockTickMs: Long = 15_000L,
) : ViewModel() {

    init {
        require(bodies.isNotEmpty()) { "Need at least one body" }
    }

    private val _state = MutableStateFlow(
        HostSelectionUiState(
            mind = mind,
            bodies = bodies,
            selectedIndex = initialIndex.mod(bodies.size),
            carouselStep = initialIndex.mod(bodies.size),
            walletUsd = walletUsd,
            location = HostRoster.LOCATION,
            inWorldTime = HostRoster.inWorldStart,
            caption = HostRoster.CAPTION,
        )
    )
    val state: StateFlow<HostSelectionUiState> = _state.asStateFlow()

    private val _events = MutableSharedFlow<HostSelectionEvent>(extraBufferCapacity = 4)
    val events: SharedFlow<HostSelectionEvent> = _events.asSharedFlow()

    init {
        if (clockTickMs > 0) {
            viewModelScope.launch {
                while (isActive) {
                    delay(clockTickMs)
                    _state.update { it.copy(inWorldTime = it.inWorldTime.plusMinutes(1)) }
                }
            }
        }
    }

    /** Step the carousel by [delta] bodies (negative = previous). */
    fun step(delta: Int) {
        if (delta == 0) return
        _state.update { s ->
            val newStep = s.carouselStep + delta
            s.copy(carouselStep = newStep, selectedIndex = newStep.mod(s.bodies.size))
        }
    }

    fun next() = step(+1)
    fun previous() = step(-1)

    /** Jump to [index], turning the ring the shortest way round. */
    fun select(index: Int) {
        val s = _state.value
        step(shortestDelta(from = s.selectedIndex, to = index, size = s.bodies.size))
    }

    fun pickGear() {
        val s = _state.value
        val event = if (s.canAfford) {
            HostSelectionEvent.GearRequested(s.selected)
        } else {
            HostSelectionEvent.CannotAfford(s.selected, shortByUsd = -s.remainingUsd)
        }
        _events.tryEmit(event)
    }

    fun backToSquad() {
        _events.tryEmit(HostSelectionEvent.SquadRequested)
    }

    companion object {
        /** Signed shortest distance around a ring of [size] items; ties go forward. */
        fun shortestDelta(from: Int, to: Int, size: Int): Int {
            val raw = (to - from).mod(size)
            return if (raw > size / 2) raw - size else raw
        }
    }
}
