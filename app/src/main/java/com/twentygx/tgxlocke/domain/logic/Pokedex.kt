package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.Evolution
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.SpecialEncounter
import com.twentygx.tgxlocke.domain.model.Tutor

/** The Pokédex browser's search and its "available in this game" filter. */
object Pokedex {
    /** Whether the species' family can be had in this game without trading (`obtainable` in the data). */
    fun isAvailable(data: GameData, speciesId: String): Boolean = data.species(speciesId)?.obtainable == true

    /** Species matching a name (or dex number) query and a type, in National Dex order. */
    fun search(data: GameData, query: String, type: PokemonType?, availableOnly: Boolean): List<Species> {
        val q = query.trim().lowercase()
        return data.species.filter { s ->
            (type == null || type in s.types) &&
                (!availableOnly || isAvailable(data, s.id)) &&
                (q.isEmpty() || s.name.lowercase().contains(q) || s.id.contains(q.replace(' ', '_')) || "%03d".format(s.dex).contains(q) || s.dex.toString() == q)
        }
    }
}

/** A wild place a species turns up, from one area's one method. */
data class CatchSpot(
    val locationId: String,
    val locationName: String,
    /** The area (floor) name when the location has several wild areas, else null. */
    val areaName: String?,
    val method: EncounterMethod,
    val rate: Int,
    val minLevel: Int,
    val maxLevel: Int,
    val requires: List<Requirement>,
)

/** Where a species can be had in the game: wild tables, special encounters, or evolving. */
data class Availability(
    val wild: List<CatchSpot>,
    val specials: List<SpecialEncounter>,
    /** Earlier stage that evolves into it, when that is a way to get it. */
    val evolvesFrom: Species?,
    val evolution: Evolution?,
) {
    val isEmpty: Boolean get() = wild.isEmpty() && specials.isEmpty()
}

object WhereToFind {
    fun of(data: GameData, speciesId: String): Availability {
        val wild = data.locations.flatMap { loc ->
            loc.areas.flatMap { area ->
                area.wild.filter { it.speciesId == speciesId }.map {
                    CatchSpot(
                        locationId = loc.id,
                        locationName = loc.name,
                        areaName = area.name.takeIf { loc.hasSubAreas },
                        method = it.method,
                        rate = it.rate,
                        minLevel = it.minLevel,
                        maxLevel = it.maxLevel,
                        requires = (loc.requires + area.requires + it.requires).distinct(),
                    )
                }
            }
        }
        val specials = data.specials.filter { speciesId in it.speciesOptions && !it.eventOnly }
        val from = data.species.firstOrNull { s -> s.evolutions.any { it.to == speciesId && it.possible } }
        return Availability(wild, specials, from, from?.evolutions?.firstOrNull { it.to == speciesId })
    }
}

data class LevelMove(val level: Int, val moveId: String)
data class MachineMove(val machineId: String, val moveId: String)

/** One species' FRLG learnset, split by how each move is learned. */
data class LearnsetView(
    val levelUp: List<LevelMove>,
    val machines: List<MachineMove>,
    val tutors: List<String>,
    val eggs: List<String>,
)

object Learnsets {
    fun of(data: GameData, speciesId: String): LearnsetView {
        val entries = data.learnsets[speciesId].orEmpty()
        val levelUp = entries.filter { it.method == LearnMethod.LEVEL_UP && it.level != null }
            .map { LevelMove(it.level!!, it.moveId) }
        // A move known at level 1 that the species also learns later is shown at the later level only.
        val later = levelUp.filter { it.level > 1 }.map { it.moveId }.toSet()
        val cleaned = levelUp.filterNot { it.level <= 1 && it.moveId in later }.distinct().sortedBy { it.level }
        val machineByMove = data.machines.entries.associate { (item, move) -> move to item }
        val machines = entries.filter { it.method == LearnMethod.MACHINE }
            .mapNotNull { e -> machineByMove[e.moveId]?.let { MachineMove(it, e.moveId) } }
            .sortedWith(compareBy({ it.machineId.startsWith("hm") }, { it.machineId }))
        return LearnsetView(
            levelUp = cleaned,
            machines = machines,
            tutors = entries.filter { it.method == LearnMethod.TUTOR }.map { it.moveId }.distinct(),
            eggs = entries.filter { it.method == LearnMethod.EGG }.map { it.moveId }.distinct(),
        )
    }

    /** The next level-up move after [level], or null when the species has learned them all. */
    fun nextLevelUp(data: GameData, speciesId: String, level: Int): LevelMove? =
        of(data, speciesId).levelUp.firstOrNull { it.level > level }

    /** The next [count] level-up moves after [level]. */
    fun upcoming(data: GameData, speciesId: String, level: Int, count: Int = 3): List<LevelMove> =
        of(data, speciesId).levelUp.filter { it.level > level }.take(count)

    fun tutorFor(data: GameData, moveId: String): Tutor? = data.tutors.firstOrNull { it.moveId == moveId }
}
