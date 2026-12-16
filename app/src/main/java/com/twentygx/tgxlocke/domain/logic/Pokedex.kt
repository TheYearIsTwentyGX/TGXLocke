package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.Evolution
import com.twentygx.tgxlocke.domain.model.EvolutionMethod
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.EncounterTable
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
                (q.isEmpty() || if (q.all { it.isDigit() }) s.dex == q.toInt() else s.name.lowercase().contains(q) || s.id.contains(q.replace(' ', '_')))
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
    /** The table's conditions (`time:night`); empty for the default table. */
    val conditions: List<String> = emptyList(),
) {
    /** "Grass or cave", "Grass or cave, Night". */
    val label: String get() = EncounterTable(method, conditions).label
}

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
                        conditions = it.conditions,
                    )
                }
            }
        }
        val specials = data.specials.filter { speciesId in it.speciesOptions && !it.eventOnly }
        val from = data.species.firstOrNull { s -> s.evolutions.any { it.to == speciesId && it.possible } }
        return Availability(wild, specials, from, from?.evolutions?.firstOrNull { it.to == speciesId })
    }
}

data class LevelMove(val level: Int, val moveId: String) {
    /** Level 0 is the contract's "learned on evolving" (newer games): shown as `Evo`, else the level. */
    val label: String get() = if (level == 0) "Evo" else level.toString()
}
data class MachineMove(val machineId: String, val moveId: String)

/** One species' FRLG learnset, split by how each move is learned. */
data class LearnsetView(
    val levelUp: List<LevelMove>,
    val machines: List<MachineMove>,
    val tutors: List<String>,
    val eggs: List<String>,
)

object Learnsets {
    /**
     * The ways a Pokémon learns moves in this game, for the Pokémon page's tabs: level up and
     * machines always, tutors and eggs only where some species learns that way (none in Gen 1).
     */
    fun methodsIn(data: GameData): Set<LearnMethod> =
        setOf(LearnMethod.LEVEL_UP, LearnMethod.MACHINE) + data.learnsets.values.asSequence().flatten().map { it.method }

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
            .sortedWith(compareBy({ Machines.rank(it.machineId) }, { it.machineId }))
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

    /**
     * The level of the run Pokémon the player is looking at: the named slot's, else the
     * first available team member of that species that has a level recorded.
     */
    fun contextLevel(run: com.twentygx.tgxlocke.domain.model.Run, speciesId: String, slotKey: String?): Int? {
        val named = slotKey?.let(run::encounter)?.takeIf { it.speciesId == speciesId }?.level
        if (named != null) return named
        return (run.team + run.encounters.keys).distinct().mapNotNull(run::encounter)
            .firstOrNull { it.speciesId == speciesId && it.isAvailable && it.level != null }?.level
    }

    fun tutorFor(data: GameData, moveId: String): Tutor? = data.tutors.firstOrNull { it.moveId == moveId }
}

/** Evolution methods in words, with the contract's conditions and the game's gates. */
object EvolutionText {
    /** "Level 16", "Moon Stone", "Friendship, during the day", "Level 20 when Attack is higher than Defense". */
    fun method(evo: Evolution, data: GameData): String {
        WHOLE[evo.condition]?.let { return it }
        val base = when (evo.method) {
            EvolutionMethod.LEVEL -> when {
                evo.item != null -> "Level up holding ${data.itemName(evo.item)}"
                else -> evo.level?.let { "Level $it" } ?: "Level up"
            }
            EvolutionMethod.ITEM -> evo.item?.let(data::itemName) ?: "Evolution item"
            EvolutionMethod.TRADE -> "Trade"
            EvolutionMethod.TRADE_ITEM -> "Trade holding ${evo.item?.let(data::itemName) ?: "an item"}"
            EvolutionMethod.FRIENDSHIP -> "High friendship"
            EvolutionMethod.BEAUTY -> "High beauty"
        }
        val cond = when (evo.condition) {
            null -> null
            "day" -> "during the day"
            "night" -> "at night"
            "atk_gt_def" -> "when Attack is higher than Defense"
            "atk_eq_def" -> "when Attack equals Defense"
            "atk_lt_def" -> "when Defense is higher than Attack"
            "personality_silcoon" -> "Silcoon's personality"
            "personality_cascoon" -> "Cascoon's personality"
            "shedinja_spare_slot_and_ball" -> "with a spare party slot and a Poké Ball"
            "male" -> "(male)"
            "female" -> "(female)"
            "moss_rock" -> "near the Moss Rock"
            "ice_rock" -> "near the Ice Rock"
            "magnetic_field" -> "in a magnetic field"
            "dusk" -> "at dusk"
            "rain" -> "while it rains"
            "upside_down" -> "with the system held upside down"
            "fog" -> "in fog"
            "dark_type_in_party" -> "with a Dark-type in the party"
            "nature_amped" -> "with an Amped nature"
            "nature_low_key" -> "with a Low Key nature"
            else -> when {
                evo.condition.startsWith("knows_type_") ->
                    "knowing a ${PokemonType.fromId(evo.condition.removePrefix("knows_type_"))?.label ?: GameData.prettify(evo.condition.removePrefix("knows_type_"))}-type move"
                evo.condition.startsWith("knows_") -> "knowing ${evo.condition.removePrefix("knows_").let { data.move(it)?.name ?: GameData.prettify(it) }}"
                evo.condition.startsWith("party_") ->
                    "with ${data.species(evo.condition.removePrefix("party_"))?.name ?: GameData.prettify(evo.condition.removePrefix("party_"))} in the party"
                evo.condition.startsWith("trade_for_") ->
                    "for ${data.species(evo.condition.removePrefix("trade_for_"))?.name ?: GameData.prettify(evo.condition.removePrefix("trade_for_"))}"
                evo.condition.startsWith("at_") ->
                    "at ${data.location(evo.condition.removePrefix("at_"))?.name ?: GameData.prettify(evo.condition.removePrefix("at_"))}"
                else -> GameData.prettify(evo.condition)
            }
        }
        return if (cond == null) base else "$base $cond"
    }

    /** Gen 8 conditions that are the whole method, not a level or an item. */
    private val WHOLE = mapOf(
        "critical_hits_3" to "Land three critical hits in one battle",
        "at_dusty_bowl_after_49_damage" to "Take 49 damage without fainting, then walk under the Dusty Bowl's stone arch",
        "spin_holding_sweet" to "Spin around while it holds a Sweet",
        "at_tower_of_darkness" to "Read the scroll at the top of the Tower of Darkness",
        "at_tower_of_waters" to "Read the scroll at the top of the Tower of Waters",
    )

    /** Why the evolution cannot be done, or null when it can. */
    fun blocker(evo: Evolution, hasNationalDex: Boolean?, game: Game): String? = when {
        !evo.possible -> "Not possible in ${game.name}"
        evo.requiresNationalDex && hasNationalDex != true -> "Needs the National Pokédex"
        else -> null
    }
}

/** One-line "how to get it" labels for the Pokédex list. */
object HowToGet {
    fun index(data: GameData): Map<String, String> {
        val first = mutableMapOf<String, Pair<String, Int>>()
        for (loc in data.locations) for (area in loc.areas) for (w in area.wild) {
            val entry = first[w.speciesId]
            first[w.speciesId] = if (entry == null) loc.name to 1 else if (entry.first == loc.name) entry else entry.first to entry.second + 1
        }
        val labels = first.mapValues { (_, v) -> v.first + if (v.second > 1) " and more" else "" }.toMutableMap()
        for (s in data.specials.filter { !it.eventOnly }) for (id in s.speciesOptions) labels.putIfAbsent(id, s.type.label)
        for (s in data.species) {
            if (s.id in labels) continue
            val from = data.species.firstOrNull { p -> p.evolutions.any { it.to == s.id && it.possible } }
            if (from != null) labels[s.id] = "Evolves from ${from.name}"
        }
        return labels
    }
}
