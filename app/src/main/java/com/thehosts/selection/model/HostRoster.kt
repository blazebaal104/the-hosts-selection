package com.thehosts.selection.model

import java.time.LocalDateTime

/**
 * Seed data for the screen: Ray's three candidate bodies, the wallet and the in-world clock.
 * In a real game this would come from a repository; the ViewModel takes it as a constructor arg.
 */
object HostRoster {

    val mind = SquadMind(slot = 1, name = "RAY")

    const val WALLET_USD = 20_000
    const val LOCATION = "OPEN WARD"
    const val CAPTION = "A body leased in 2037 for each mind that goes."

    val inWorldStart: LocalDateTime = LocalDateTime.of(2037, 11, 11, 2, 10)

    val bodies: List<HostNpc> = listOf(
        HostNpc(
            id = "host_01",
            slot = 1,
            age = 37,
            sex = BodySex.MAN,
            heightCm = 186,
            tags = listOf(BodyTag("PRIME", TagStyle.OUTLINE), BodyTag("HEAVY", TagStyle.SOLID)),
            stats = NpcStats(hp = 11, ap = 2, aim = 62, move = 11),
            traits = listOf(
                NpcTrait(
                    name = "IRONCLAD",
                    description = "The first hit each mission is halved.",
                    kind = TraitKind.PERK,
                    icon = TraitIcon.IRON_PLATE,
                ),
                NpcTrait(
                    name = "STEADY HANDS",
                    description = "+10 aim on any turn this body hasn't moved.",
                    kind = TraitKind.PERK,
                    icon = TraitIcon.STEADY_HANDS,
                ),
                NpcTrait(
                    name = "SMOKER",
                    description = "Sprinting costs 1 extra AP. Coughs break stealth.",
                    kind = TraitKind.FLAW,
                    icon = TraitIcon.SMOKE,
                    modifiers = listOf(
                        TraitModifier.Severity(FlawSeverity.MILD),
                        TraitModifier.Lease(-10),
                        TraitModifier.Xp(10),
                    ),
                ),
            ),
            baseLeaseUsd = 2_500,
            leaseHours = 72,
            modelAsset = "models/host_01.glb",
            idleAnimation = "Idle",
            portraitAsset = "portraits/host_01.webp",
        ),
        HostNpc(
            id = "host_02",
            slot = 2,
            age = 24,
            sex = BodySex.WOMAN,
            heightCm = 174,
            tags = listOf(BodyTag("YOUNG", TagStyle.OUTLINE), BodyTag("THIN", TagStyle.SOLID)),
            stats = NpcStats(hp = 8, ap = 2, aim = 70, move = 14),
            traits = listOf(
                NpcTrait(
                    name = "SCORCHED",
                    description = "Fire doesn't hurt it; blasts do half.",
                    kind = TraitKind.PERK,
                    icon = TraitIcon.FLAME_FIGURE,
                ),
                NpcTrait(
                    name = "CHARGE",
                    description = "The first move each turn that ends within 4 m of a hostile costs no AP.",
                    kind = TraitKind.PERK,
                    icon = TraitIcon.CHARGE_RUNNER,
                ),
                NpcTrait(
                    name = "HOTHEAD",
                    description = "Can't overwatch or hunker down.",
                    kind = TraitKind.FLAW,
                    icon = TraitIcon.HOTHEAD,
                    modifiers = listOf(
                        TraitModifier.Severity(FlawSeverity.HARSH),
                        TraitModifier.Lease(-30),
                        TraitModifier.Xp(25),
                    ),
                ),
            ),
            baseLeaseUsd = 2_930,   // × 0.70 = $2,051 → $2,050 after rounding
            leaseHours = 72,
            modelAsset = "models/host_02.glb",
            idleAnimation = "Idle",
            portraitAsset = "portraits/host_02.webp",
        ),
        HostNpc(
            id = "host_03",
            slot = 3,
            age = 59,
            sex = BodySex.WOMAN,
            heightCm = 161,
            tags = listOf(BodyTag("WORN", TagStyle.OUTLINE), BodyTag("WIRY", TagStyle.SOLID)),
            stats = NpcStats(hp = 5, ap = 3, aim = 84, move = 9),
            traits = listOf(
                NpcTrait(
                    name = "FIELD MEDIC",
                    description = "Spend 1 AP to restore 2 HP to an adjacent body.",
                    kind = TraitKind.PERK,
                    icon = TraitIcon.MEDIC_CROSS,
                ),
                NpcTrait(
                    name = "COLD READ",
                    description = "Hostiles within 8 m show their next action.",
                    kind = TraitKind.PERK,
                    icon = TraitIcon.EYE,
                ),
                NpcTrait(
                    name = "BAD HEART",
                    description = "Moving twice in one turn costs 2 HP.",
                    kind = TraitKind.FLAW,
                    icon = TraitIcon.HEART_CRACK,
                    modifiers = listOf(
                        TraitModifier.Severity(FlawSeverity.SEVERE),
                        TraitModifier.Lease(-60),
                        TraitModifier.Xp(40),
                    ),
                ),
            ),
            baseLeaseUsd = 750,
            leaseHours = 48,
            modelAsset = "models/host_03.glb",
            idleAnimation = "Idle",
            portraitAsset = "portraits/host_03.webp",
        ),
    )
}
