package com.thehosts.selection.stage

import android.content.Context
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.withFrameNanos
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import com.google.android.filament.LightManager
import com.thehosts.selection.model.HostNpc
import io.github.sceneview.FrameRatePolicy
import io.github.sceneview.ModelLoadState
import io.github.sceneview.RenderQuality
import io.github.sceneview.SceneScope
import io.github.sceneview.SceneView
import io.github.sceneview.createEnvironment
import io.github.sceneview.loaders.MaterialLoader
import io.github.sceneview.loaders.ModelLoader
import io.github.sceneview.math.Position
import io.github.sceneview.math.Rotation
import io.github.sceneview.math.Scale
import io.github.sceneview.math.Size
import io.github.sceneview.model.ModelInstance
import io.github.sceneview.rememberCameraNode
import io.github.sceneview.rememberEngine
import io.github.sceneview.rememberEnvironment
import io.github.sceneview.rememberEnvironmentLoader
import io.github.sceneview.rememberFillLightNode
import io.github.sceneview.rememberMainLightNode
import io.github.sceneview.rememberMaterialLoader
import io.github.sceneview.rememberModelLoadState
import io.github.sceneview.rememberModelLoader
import io.github.sceneview.rememberRenderInvalidator
import io.github.sceneview.rememberView
import kotlin.math.PI
import kotlin.math.sin

/**
 * Full-screen 3D stage behind the HUD.
 *
 * The bodies stand on a turntable ring ([CarouselMath]); [carouselPosition] is the *animated*
 * carousel step coming from Compose, so every frame of the HUD transition is also a frame of the
 * ring turning. The camera is scripted (no orbit manipulator): it re-frames for the height of the
 * body coming to the front and keeps the focal plane on its face, so Filament's depth of field
 * blurs whoever is on the back of the ring.
 */
@Composable
fun HostStage(
    hosts: List<HostNpc>,
    carouselPosition: Float,
    modifier: Modifier = Modifier,
    // MSAA 4× + FXAA: the alpha-tested hair cards and thin eyelids shimmer without it.
    renderQuality: RenderQuality = RenderQuality.Cinematic,
) {
    val context = LocalContext.current
    val engine = rememberEngine()
    val modelLoader = rememberModelLoader(engine)
    val materialLoader = rememberMaterialLoader(engine)
    val environmentLoader = rememberEnvironmentLoader(engine)
    val view = rememberView(engine)
    val invalidator = rememberRenderInvalidator()

    // ── Placements & framing for this frame ───────────────────────────────────────────────
    val placements = hosts.indices.map { CarouselMath.placement(it, carouselPosition, hosts.size) }
    // Height of "whoever is at the front", blended while the ring turns, so the camera glides.
    val frontHeight = run {
        var w = 0f
        var h = 0f
        placements.forEachIndexed { i, p -> w += p.focus; h += p.focus * hosts[i].heightMeters }
        if (w > 0f) h / w else hosts.first().heightMeters
    }

    // ── Camera: 60 mm portrait lens, physical exposure for bokeh ─────────────────────────
    val cameraNode = rememberCameraNode(engine) {
        focalLength = StudioRig.FOCAL_LENGTH_MM
        setExposure(StudioRig.APERTURE_F, StudioRig.SHUTTER_S, StudioRig.ISO)
        position = StudioRig.cameraEye(frontHeight)
        lookAt(StudioRig.cameraTarget(frontHeight))
        focusDistance = StudioRig.focusDistance(frontHeight)
    }
    // CameraNode mutators invalidate the frame themselves — no requestRender() needed.
    SideEffect {
        cameraNode.position = StudioRig.cameraEye(frontHeight)
        cameraNode.lookAt(StudioRig.cameraTarget(frontHeight))
        cameraNode.focusDistance = StudioRig.focusDistance(frontHeight)
    }

    // ── Depth of field: raw Filament View option → we must ask for the frame ourselves ────
    DisposableEffect(view) {
        view.depthOfFieldOptions = view.depthOfFieldOptions.apply {
            enabled = true
            cocScale = StudioRig.DOF_COC_SCALE
            maxApertureDiameter = StudioRig.DOF_MAX_APERTURE_M
        }
        invalidator.requestRender()
        onDispose { }
    }

    // ── Post-processing tuned for faces ─────────────────────────────────────────────────
    // SSAO darkens eye sockets, nostrils and hairlines into dirty smudges on human faces, so it
    // is switched off after SceneView applies the quality preset (that effect runs first).
    LaunchedEffect(view, renderQuality) {
        withFrameNanos { }
        view.ambientOcclusionOptions = view.ambientOcclusionOptions.apply { enabled = false }
        view.bloomOptions = view.bloomOptions.apply { strength = 0.06f }
        invalidator.requestRender()
    }

    // ── Image-based light: studio .ktx if shipped, SceneView's neutral IBL otherwise ──────
    // The factory is remembered explicitly: rememberEnvironment keys on the lambda instance.
    val environmentFactory = remember(environmentLoader, context) {
        {
            // No skybox in either case: the physical cyclorama below is the background, so it
            // catches the studio falloff and blurs with depth of field.
            when {
                // Pre-filtered cmgen output: fastest startup.
                context.hasAsset(StudioRig.STUDIO_IBL_ASSET) ->
                    environmentLoader.createKTX1Environment(iblAssetFile = StudioRig.STUDIO_IBL_ASSET, skyboxAssetFile = null)
                // Raw studio HDRI: pre-filtered on the GPU at startup (~100–200 ms).
                context.hasAsset(StudioRig.STUDIO_HDR_ASSET) ->
                    environmentLoader.createHDREnvironment(StudioRig.STUDIO_HDR_ASSET, createSkybox = false)
                        ?: createEnvironment(environmentLoader)
                else -> createEnvironment(environmentLoader)
            }
        }
    }
    val environment = rememberEnvironment(environmentLoader, environment = environmentFactory)
    SideEffect {
        val ibl = environment.indirectLight
        if (ibl != null && ibl.intensity != StudioRig.IBL_INTENSITY) {
            ibl.intensity = StudioRig.IBL_INTENSITY   // raw Filament write…
            invalidator.requestRender()               // …so request the frame.
        }
    }

    SceneView(
        modifier = modifier,
        engine = engine,
        modelLoader = modelLoader,
        materialLoader = materialLoader,
        environmentLoader = environmentLoader,
        view = view,
        renderInvalidator = invalidator,
        renderQuality = renderQuality,
        // Idle animations play continuously anyway; OnDemand still parks when nothing moves.
        frameRatePolicy = FrameRatePolicy.OnDemand(),
        autoCenterContent = false,          // authored world positions matter here
        autoFitContent = false,
        environment = environment,
        mainLightNode = rememberMainLightNode(engine) {
            intensity = StudioRig.KEY_LUX
            lightDirection = StudioRig.KEY_DIRECTION
        },
        fillLightNode = rememberFillLightNode(engine) {
            intensity = StudioRig.FILL_LUX
            lightDirection = StudioRig.FILL_DIRECTION
        },
        cameraNode = cameraNode,
        cameraManipulator = null,           // the script owns the camera; swipes go to the HUD
    ) {
        StudioSet(materialLoader)
        RimAndTopLights()

        hosts.forEachIndexed { i, host ->
            HostBody(host = host, placement = placements[i], modelLoader = modelLoader, materialLoader = materialLoader)
        }
    }
}

/** Matte charcoal floor + back wall. Thin boxes, so they render the same from any side. */
@Composable
private fun SceneScope.StudioSet(materialLoader: MaterialLoader) {
    val floorMat = remember(materialLoader) {
        materialLoader.createColorInstance(StudioRig.FLOOR_COLOR, metallic = 0f, roughness = 0.92f, reflectance = 0.3f)
    }
    val wallMat = remember(materialLoader) {
        materialLoader.createColorInstance(StudioRig.BACKDROP_COLOR, metallic = 0f, roughness = 1f, reflectance = 0.2f)
    }
    CubeNode(size = Size(20f, 0.02f, 16f), materialInstance = floorMat, position = Position(0f, -0.01f, -3f))
    CubeNode(size = Size(24f, 12f, 0.02f), materialInstance = wallMat, position = Position(0f, 5.5f, StudioRig.BACKDROP_Z))
}

@Composable
private fun SceneScope.RimAndTopLights() {
    val faceHeight = Position(0f, 1.45f, 0f)
    LightNode(
        type = LightManager.Type.FOCUSED_SPOT,
        position = StudioRig.RIM_RIGHT_POSITION,
        direction = directionTo(StudioRig.RIM_RIGHT_POSITION, faceHeight),
        color = StudioRig.RIM_COLOR,
        apply = {
            intensityCandela(StudioRig.RIM_CANDELA)
            spotLightCone(0.25f, 0.55f)
            falloff(6f)
            castShadows(false)
        },
    )
    LightNode(
        type = LightManager.Type.FOCUSED_SPOT,
        position = StudioRig.RIM_LEFT_POSITION,
        direction = directionTo(StudioRig.RIM_LEFT_POSITION, faceHeight),
        color = StudioRig.RIM_COLOR,
        apply = {
            intensityCandela(StudioRig.RIM_CANDELA * 0.7f)
            spotLightCone(0.25f, 0.55f)
            falloff(6f)
            castShadows(false)
        },
    )
    LightNode(
        type = LightManager.Type.FOCUSED_SPOT,
        position = StudioRig.TOP_POSITION,
        direction = directionTo(StudioRig.TOP_POSITION, Position(0f, 0f, 0f)),
        apply = {
            intensityCandela(StudioRig.TOP_CANDELA)
            spotLightCone(0.45f, 0.95f)
            falloff(7f)
            castShadows(false)
        },
    )
}

/**
 * One body on the ring. A parent node carries the ring transform; the glTF inside it is
 * scaled to the body's real height and its feet put on the floor, whatever the export units.
 */
@Composable
private fun SceneScope.HostBody(
    host: HostNpc,
    placement: CarouselMath.Placement,
    modelLoader: ModelLoader,
    materialLoader: MaterialLoader,
) {
    val loadState = rememberModelLoadState(modelLoader, host.modelAsset)
    val instance = (loadState as? ModelLoadState.Ready)?.instance
    val clips = remember(instance) { instance?.let(::animationNames).orEmpty() }
    val idleClip = remember(clips, host.idleAnimation) {
        clips.firstOrNull { it.equals(host.idleAnimation, ignoreCase = true) }
            ?: clips.firstOrNull { it.contains("idle", ignoreCase = true) }
            ?: clips.firstOrNull()
    }

    // Procedural breathing / weight shift for models that ship without an idle clip
    // (and for the placeholder mannequin). Phase is offset per body so they don't sync.
    val needsProcedural = idleClip == null
    val phase = host.slot * 1.7f
    val t by if (needsProcedural) {
        rememberInfiniteTransition(label = "idle-${host.id}").animateFloat(
            initialValue = 0f,
            targetValue = 1f,
            animationSpec = infiniteRepeatable(tween(4_200, easing = LinearEasing), RepeatMode.Restart),
            label = "idleT",
        )
    } else {
        remember { androidx.compose.runtime.mutableFloatStateOf(0f) }
    }
    val breathe = if (needsProcedural) sin((t * 2f * PI.toFloat()) + phase) else 0f
    val shift = if (needsProcedural) sin((t * PI.toFloat()) + phase) else 0f

    Node(
        position = Position(placement.x + shift * 0.006f, 0f, placement.z),
        rotation = Rotation(0f, placement.yawDegrees + shift * 0.9f, breathe * 0.25f),
        scale = Scale(1f, 1f + breathe * 0.0045f, 1f),
    ) {
        if (instance != null) {
            val fit = remember(instance, host.heightMeters) { BodyFit.of(instance, host.heightMeters) }
            ModelNode(
                modelInstance = instance,
                autoAnimate = false,
                animationName = idleClip,
                animationLoop = true,
                // Slightly different tempo per body keeps the room from breathing in unison.
                animationSpeed = 0.94f + 0.04f * host.slot,
                position = fit.offset,
                scale = Scale(fit.scale),
                apply = {
                    isShadowCaster = true
                    isShadowReceiver = true
                },
            )
        } else {
            Mannequin(host.heightMeters, materialLoader)
        }
    }
}

/** Neutral clay stand-in while a .glb is loading or missing, so the stage is never empty. */
@Composable
private fun SceneScope.Mannequin(height: Float, materialLoader: MaterialLoader) {
    val clay = remember(materialLoader) {
        materialLoader.createColorInstance(androidx.compose.ui.graphics.Color(0xFF9A9A98), metallic = 0f, roughness = 0.7f)
    }
    val headR = height * 0.065f
    val bodyH = height - headR * 2f - 0.05f
    CapsuleNode(
        radius = height * 0.105f,
        height = bodyH,
        materialInstance = clay,
        position = Position(0f, bodyH / 2f, 0f),
    )
    SphereNode(
        radius = headR,
        materialInstance = clay,
        position = Position(0f, height - headR, 0f),
    )
}

/** Uniform scale + offset that make a glTF [targetHeight] metres tall, feet on y = 0, centred in XZ. */
internal data class BodyFit(val scale: Float, val offset: Position) {
    companion object {
        fun of(instance: ModelInstance, targetHeight: Float): BodyFit {
            val box = instance.asset.boundingBox
            val c = box.center
            val e = box.halfExtent
            val modelHeight = (e[1] * 2f).takeIf { it > 1e-4f } ?: 1f
            val s = targetHeight / modelHeight
            val minY = c[1] - e[1]
            // ModelNode applies `position` in the parent's space, i.e. after its own scale.
            return BodyFit(scale = s, offset = Position(-c[0] * s, -minY * s, -c[2] * s))
        }
    }
}

private fun animationNames(instance: ModelInstance): List<String> {
    val animator = instance.animator
    return (0 until animator.animationCount).map { animator.getAnimationName(it) }
}

private fun Context.hasAsset(path: String): Boolean {
    val dir = path.substringBeforeLast('/', missingDelimiterValue = "")
    val name = path.substringAfterLast('/')
    return runCatching { assets.list(dir)?.contains(name) == true }.getOrDefault(false)
}
