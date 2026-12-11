package com.thehosts.selection.stage

import io.github.sceneview.math.Direction
import io.github.sceneview.math.Position
import io.github.sceneview.math.colorOf

/**
 * Every number that shapes the "photo studio" look, in one place so art can tune it.
 *
 * Units: metres, degrees, lux (directional), candela (spot), millimetres (lens).
 * Coordinate system: +Y up, camera looks down -Z, the active body stands at the origin.
 */
object StudioRig {

    // ── Lens ─────────────────────────────────────────────────────────────────────────────────
    /** 60 mm on Filament's 24 mm-tall sensor ≈ 22.6° vertical FOV: a waist-up portrait framing. */
    const val FOCAL_LENGTH_MM = 60.0
    const val NEAR_M = 0.05
    const val FAR_M = 60.0

    /** Camera sits left of the body so the subject lands right-of-centre, clear of the HUD. */
    const val CAMERA_X = -0.32f
    const val CAMERA_Z = 2.15f
    /** Eye is a few cm above the framing centre: a gentle downward portrait tilt. */
    const val CAMERA_TILT_M = 0.05f
    /** Head top lands at ~82 % of frame height → framing centre = height − this. */
    const val HEAD_TO_FRAME_CENTRE_M = 0.27f

    fun cameraEye(bodyHeight: Float) =
        Position(CAMERA_X, bodyHeight - HEAD_TO_FRAME_CENTRE_M + CAMERA_TILT_M, CAMERA_Z)

    fun cameraTarget(bodyHeight: Float) =
        Position(CAMERA_X, bodyHeight - HEAD_TO_FRAME_CENTRE_M, 0f)

    /** Focus on the face: distance from the eye to the active body's head. */
    const val FACE_FRONT_Z = 0.10f

    fun focusDistance(bodyHeight: Float): Float {
        val eye = cameraEye(bodyHeight)
        val faceY = bodyHeight - 0.12f
        val dx = eye.x
        val dy = eye.y - faceY
        // Focus on the front of the face (eyes/nose ≈ 10 cm in front of the body's origin),
        // not its centre, or the face itself falls out of the thin f/2 focal plane.
        val dz = eye.z - FACE_FRONT_Z
        return kotlin.math.sqrt(dx * dx + dy * dy + dz * dz)
    }

    // ── Exposure & depth of field ────────────────────────────────────────────────────────────
    // f/2 · 1/3600 s · ISO 100 is the same EV100 (~13.8) as SceneView's default f/12 · 1/200 ·
    // ISO 200, so the scene keeps its brightness while the aperture opens up for real bokeh.
    const val APERTURE_F = 2.0f
    const val SHUTTER_S = 1f / 3600f
    const val ISO = 100f
    /** Multiplies the physically-derived circle of confusion. 1 = physical; >1 = dreamier. */
    const val DOF_COC_SCALE = 1.0f
    /** Caps the largest bokeh disc (metres of aperture). Prevents smears on low-res devices. */
    const val DOF_MAX_APERTURE_M = 0.012f

    // ── Lights ───────────────────────────────────────────────────────────────────────────────
    /** Image-based light (studio .ktx). Kept low: the room is dark, the key does the work. */
    const val IBL_INTENSITY = 16_000f
    const val STUDIO_IBL_ASSET = "environments/studio/studio_ibl.ktx"
    /** Poly Haven "Monochrome Studio 02" (CC0), used when no pre-filtered .ktx is shipped. */
    const val STUDIO_HDR_ASSET = "environments/studio/studio.hdr"

    /** Key: soft, high, from camera-left — lights the face like the reference. */
    const val KEY_LUX = 6_000f
    /** Lower and more frontal than a classic 45° key: keeps the nose and brow from blowing out. */
    val KEY_DIRECTION = Direction(0.35f, -0.45f, -0.85f)

    /** Fill: dim, low, from camera-right, slightly cool. */
    const val FILL_LUX = 3_500f
    val FILL_DIRECTION = Direction(-0.7f, -0.25f, -0.65f)

    /** Rim lights: spots high behind the body that outline hair and shoulders. */
    const val RIM_CANDELA = 70_000f
    val RIM_RIGHT_POSITION = Position(1.1f, 2.7f, -1.4f)
    val RIM_LEFT_POSITION = Position(-1.2f, 2.5f, -1.3f)
    val RIM_COLOR = colorOf(0.92f, 0.96f, 1.0f)

    /** Top light: wide, soft overhead spot that gives the top-down studio falloff. */
    const val TOP_CANDELA = 5_000f
    val TOP_POSITION = Position(0f, 3.4f, 0.4f)

    // ── Set ──────────────────────────────────────────────────────────────────────────────────
    /** Matte charcoal cyclorama: #262626 lifted a touch so it reads as #1A1A1A after lighting. */
    val BACKDROP_COLOR = androidx.compose.ui.graphics.Color(0xFF2A2A2A)
    val FLOOR_COLOR = androidx.compose.ui.graphics.Color(0xFF1E1E1E)
    const val BACKDROP_Z = -6.5f
}

/** Direction helper: from a light position towards a target point. */
internal fun directionTo(from: Position, to: Position): Direction =
    Direction(to.x - from.x, to.y - from.y, to.z - from.z)
