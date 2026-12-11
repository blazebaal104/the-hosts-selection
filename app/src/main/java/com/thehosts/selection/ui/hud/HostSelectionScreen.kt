package com.thehosts.selection.ui.hud

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.focusable
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.thehosts.selection.input.HostIntent
import com.thehosts.selection.input.hostKeyHandler
import com.thehosts.selection.stage.HostStage
import com.thehosts.selection.ui.HostSelectionEvent
import com.thehosts.selection.ui.HostSelectionViewModel
import com.thehosts.selection.ui.theme.HudColors
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.abs
import kotlin.math.roundToInt
import kotlin.math.sign

/** The HUD is authored on a 1280 × 720 dp canvas and scaled uniformly to the device. */
private const val DESIGN_W = 1280f
private const val DESIGN_H = 720f

/** Fraction of the screen width a drag must travel to turn the ring by one body. */
private const val DRAG_WIDTH_PER_BODY = 0.32f

@Composable
fun HostSelectionScreen(
    viewModel: HostSelectionViewModel,
    onGearRequested: (HostSelectionEvent.GearRequested) -> Unit = {},
    onSquadRequested: () -> Unit = {},
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val scope = rememberCoroutineScope()

    // ── One animated value drives both the 3D ring and the HUD progress bar ───────────────
    val carousel = remember { Animatable(state.carouselStep.toFloat()) }
    var dragging by remember { mutableStateOf(false) }
    LaunchedEffect(state.carouselStep, dragging) {
        if (!dragging) {
            carousel.animateTo(
                state.carouselStep.toFloat(),
                spring(dampingRatio = 0.82f, stiffness = Spring.StiffnessLow),
            )
        }
    }

    // ── Transient HUD toast for events (gear / squad / can't afford) ─────────────────────
    var toast by remember { mutableStateOf("") }
    var toastSerial by remember { mutableStateOf(0) }
    var toastVisible by remember { mutableStateOf(false) }
    fun showToast(text: String) { toast = text; toastSerial++; toastVisible = true }
    LaunchedEffect(viewModel) {
        viewModel.events.collect { e ->
            when (e) {
                is HostSelectionEvent.GearRequested -> {
                    showToast("GEAR LOCKER · ${e.host.title} · ${formatUsd(e.host.leaseUsd)}")
                    onGearRequested(e)
                }
                is HostSelectionEvent.CannotAfford ->
                    showToast("NOT ENOUGH FUNDS · SHORT ${formatUsd(e.shortByUsd)}")
                HostSelectionEvent.SquadRequested -> {
                    showToast("BACK TO THE SQUAD")
                    onSquadRequested()
                }
            }
        }
    }
    LaunchedEffect(toastSerial) { if (toastVisible) { delay(1_800); toastVisible = false } }

    val dispatch: (HostIntent) -> Unit = { intent ->
        when (intent) {
            HostIntent.PREVIOUS -> viewModel.previous()
            HostIntent.NEXT -> viewModel.next()
            HostIntent.PICK_GEAR -> viewModel.pickGear()
            HostIntent.SQUAD -> viewModel.backToSquad()
        }
    }
    // System back / predictive-back gesture behaves like [ESC].
    BackHandler { viewModel.backToSquad() }

    val focus = remember { FocusRequester() }
    LaunchedEffect(Unit) { focus.requestFocus() }

    BoxWithConstraints(
        Modifier
            .fillMaxSize()
            .background(HudColors.StudioDeep)
            .focusRequester(focus)
            .focusable()
            .onPreviewKeyEvent(hostKeyHandler(dispatch)),
    ) {
        val screenWidthPx = constraints.maxWidth.toFloat()

        // 1 ── 3D stage (Filament), full-bleed behind everything.
        HostStage(
            hosts = state.bodies,
            carouselPosition = carousel.value,
            modifier = Modifier.fillMaxSize(),
        )

        // 2 ── Swipe layer over the viewport: scrubs the ring live, snaps on release.
        Box(
            Modifier
                .fillMaxSize()
                .pointerInput(state.bodies.size, screenWidthPx) {
                    var start = 0f
                    var accumulated = 0f
                    detectHorizontalDragGestures(
                        onDragStart = {
                            dragging = true
                            start = carousel.value
                            accumulated = 0f
                        },
                        onHorizontalDrag = { change, dx ->
                            change.consume()
                            accumulated += dx
                            // Drag left → next body comes in from the right.
                            val target = start - accumulated / (screenWidthPx * DRAG_WIDTH_PER_BODY)
                            scope.launch { carousel.snapTo(target) }
                        },
                        onDragEnd = {
                            val travelled = start - carousel.value
                            var steps = -travelled.roundToInt()
                            // A short flick still counts as one step.
                            if (steps == 0 && abs(accumulated) > 48.dp.toPx()) steps = -sign(accumulated).toInt()
                            viewModel.step(steps)
                            dragging = false
                        },
                        onDragCancel = { dragging = false },
                    )
                },
        )

        // 3 ── Atmosphere: left legibility gradient + soft edge vignette (drawn over the 3D).
        StudioVignettes()

        // 4 ── HUD, authored at 1280 × 720 dp and uniformly scaled.
        val base = LocalDensity.current
        val scale = minOf(maxWidth.value / DESIGN_W, maxHeight.value / DESIGN_H).coerceIn(0.5f, 1.6f)
        CompositionLocalProvider(
            LocalDensity provides Density(base.density * scale, base.fontScale.coerceAtMost(1.15f)),
        ) {
            Box(Modifier.fillMaxSize()) {
                HeaderBar(
                    walletUsd = state.walletUsd,
                    location = state.location,
                    inWorldTime = state.inWorldTime,
                    modifier = Modifier.padding(start = 36.dp, top = 26.dp, end = 40.dp),
                )
                BodyList(
                    mind = state.mind,
                    bodies = state.bodies,
                    selectedIndex = state.selectedIndex,
                    carouselPosition = carousel.value,
                    caption = state.caption,
                    onSelect = viewModel::select,
                    modifier = Modifier.offset(x = 26.dp, y = 100.dp).width(222.dp),
                )
                NpcDetailCard(
                    mind = state.mind,
                    host = state.selected,
                    bodyCount = state.bodies.size,
                    walletUsd = state.walletUsd,
                    modifier = Modifier.offset(x = 259.dp, y = 100.dp).width(280.dp),
                )
                ControlPrompts(
                    onPickGear = viewModel::pickGear,
                    onPrevious = viewModel::previous,
                    onNext = viewModel::next,
                    onSquad = viewModel::backToSquad,
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(end = 40.dp, bottom = 26.dp),
                )
                HudToast(
                    message = toast,
                    visible = toastVisible,
                    modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 80.dp),
                )
            }
        }
    }
}

@Composable
private fun StudioVignettes() {
    Box(Modifier.fillMaxSize()) {
        // Left: dark band so the HUD reads over any body that drifts behind it.
        Box(
            Modifier
                .fillMaxHeight()
                .fillMaxWidth(0.62f)
                .background(
                    Brush.horizontalGradient(
                        0f to HudColors.Vignette.copy(alpha = 0.92f),
                        0.55f to HudColors.Vignette.copy(alpha = 0.6f),
                        1f to Color.Transparent,
                    ),
                ),
        )
        // Top + bottom falloff, like light dying off a cyclorama.
        Box(
            Modifier
                .fillMaxSize()
                .background(
                    Brush.verticalGradient(
                        0f to HudColors.Vignette.copy(alpha = 0.45f),
                        0.18f to Color.Transparent,
                        0.8f to Color.Transparent,
                        1f to HudColors.Vignette.copy(alpha = 0.55f),
                    ),
                ),
        )
        // Right edge darkening.
        Box(
            Modifier
                .fillMaxHeight()
                .fillMaxWidth()
                .background(
                    Brush.horizontalGradient(
                        0.85f to Color.Transparent,
                        1f to HudColors.Vignette.copy(alpha = 0.4f),
                    ),
                ),
        )
    }
}

@Composable
private fun HudToast(message: String, visible: Boolean, modifier: Modifier) {
    AnimatedVisibility(
        visible = visible,
        modifier = modifier,
        enter = fadeIn() + slideInVertically { it / 2 },
        exit = fadeOut() + slideOutVertically { it / 2 },
    ) {
        Box(
            Modifier
                .background(HudColors.PanelRaised)
                .border(1.dp, HudColors.EmeraldBorder)
                .padding(horizontal = 16.dp, vertical = 9.dp),
        ) {
            Text(message, style = MaterialTheme.typography.titleSmall, color = HudColors.TextPrimary)
        }
    }
}
