package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Run

/**
 * What still stands between the player and a slot whose every species is behind a gate:
 * the distinct ways in, each a set of gates that must all be met.
 */
object GateSummary {
    private val rods = setOf("item:old_rod", "item:good_rod", "item:super_rod")

    /**
     * The minimal ways in: each option's missing gates, deduplicated, without any way
     * that needs more than another (Surf + Strength is dropped when Surf alone opens it).
     * Empty when some option is open already.
     */
    fun waysIn(options: List<EncounterOption>, run: Run, data: GameData): List<Set<Requirement>> {
        val ways = options.map { Gates.missing(it.requires, run, data).toSet() }.distinct()
        if (ways.isEmpty() || ways.any { it.isEmpty() }) return emptyList()
        return ways.filter { w -> ways.none { other -> other != w && w.containsAll(other) } }
    }

    /**
     * The ways in, in words: "Surf or a fishing rod", "Surf and Strength". The three
     * rods read as one way, since any of them opens a fishing table.
     */
    fun label(ways: List<Set<Requirement>>, data: GameData): String {
        val rodOnly = ways.filter { w -> w.size == 1 && w.single().token in rods }
        val parts = ways.filterNot { it in rodOnly }.map { w -> w.joinToString(" and ") { data.requirementLabel(it) } } +
            when (rodOnly.size) {
                0 -> emptyList()
                1 -> listOf(data.requirementLabel(rodOnly.single().single()))
                else -> listOf("a fishing rod")
            }
        return parts.joinToString(" or ")
    }
}
