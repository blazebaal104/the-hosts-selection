package com.thehosts.selection.model

import androidx.compose.runtime.Immutable
import kotlin.math.roundToInt

/** Biological sex label shown on the card ("24 · WOMAN"). */
enum class BodySex(val label: String) { MAN("MAN"), WOMAN("WOMAN") }

/** How a descriptor pill is drawn next to the height ("YOUNG" outlined, "THIN" solid). */
enum class TagStyle { OUTLINE, SOLID }

@Immutable
data class BodyTag(val label: String, val style: TagStyle)

/** Core combat stats shown in the 4-column grid. */
@Immutable
data class NpcStats(
    val hp: Int,
    val maxHp: Int = 12,
    val ap: Int,
    val aim: Int,
    val move: Int,
) {
    init {
        require(hp in 1..maxHp) { "hp must be in 1..maxHp" }
        require(ap in 0..4) { "ap must be in 0..4" }
    }
}

/** Which glyph the trait row draws with Canvas (see ui/hud/TraitIcons.kt). */
enum class TraitIcon { FLAME_FIGURE, CHARGE_RUNNER, HOTHEAD, STEADY_HANDS, IRON_PLATE, SMOKE, MEDIC_CROSS, EYE, HEART_CRACK }

enum class TraitKind { PERK, FLAW }

/** Severity badge on a flaw ("HARSH"). */
enum class FlawSeverity(val label: String) { MILD("MILD"), HARSH("HARSH"), SEVERE("SEVERE") }

/**
 * A modifier badge under a trait. Lease and XP modifiers are not decoration: the lease
 * multipliers are applied to [HostNpc.baseLeaseUsd] to produce the price on the card.
 */
@Immutable
sealed interface TraitModifier {
    val label: String

    data class Severity(val level: FlawSeverity) : TraitModifier {
        override val label: String get() = level.label
    }

    /** Signed percent applied to the lease price, e.g. -30 → "LEASE -30%". */
    data class Lease(val percent: Int) : TraitModifier {
        override val label: String get() = "LEASE ${signed(percent)}%"
    }

    /** Signed percent applied to XP gain, e.g. +25 → "XP +25%". */
    data class Xp(val percent: Int) : TraitModifier {
        override val label: String get() = "XP ${signed(percent)}%"
    }
}

private fun signed(v: Int): String = if (v >= 0) "+$v" else "-${-v}"

@Immutable
data class NpcTrait(
    val name: String,
    val description: String,
    val kind: TraitKind,
    val icon: TraitIcon,
    val modifiers: List<TraitModifier> = emptyList(),
)

/**
 * One leasable body. 3D assets are referenced by asset path so the stage can load them
 * with `rememberModelInstance(modelLoader, modelAsset)`.
 */
@Immutable
data class HostNpc(
    val id: String,
    val slot: Int,                 // 1-based display index ("01")
    val age: Int,
    val sex: BodySex,
    val heightCm: Int,
    val tags: List<BodyTag>,
    val stats: NpcStats,
    val traits: List<NpcTrait>,
    val baseLeaseUsd: Int,
    val leaseHours: Int,
    val modelAsset: String,        // e.g. "models/host_02.glb"
    val idleAnimation: String?,    // glTF animation name; null = play every clip in the file
    val portraitAsset: String?,    // e.g. "portraits/host_02.webp" (square head shot)
) {
    val title: String get() = "$age · ${sex.label}"
    val heightMeters: Float get() = heightCm / 100f

    /** Product of every LEASE modifier on every trait. */
    val leaseMultiplier: Double
        get() = traits.flatMap { it.modifiers }
            .filterIsInstance<TraitModifier.Lease>()
            .fold(1.0) { acc, m -> acc * (1.0 + m.percent / 100.0) }

    /** Final lease price, rounded to the nearest $50 like a price sheet would be. */
    val leaseUsd: Int get() = roundToNearest(baseLeaseUsd * leaseMultiplier, 50)

    companion object {
        fun roundToNearest(value: Double, step: Int): Int =
            ((value / step).roundToInt() * step).coerceAtLeast(0)
    }
}

/** The mind ("RAY") that the bodies are being leased for — the tab above the list. */
@Immutable
data class SquadMind(val slot: Int, val name: String)
