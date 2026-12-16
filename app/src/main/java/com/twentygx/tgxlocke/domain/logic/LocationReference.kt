package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Area
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterConditions
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.SpecialEncounter
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.TrainerInfo

/** One species in a wild table, with the run's view of it. */
data class WildRow(
    val species: Species,
    val rate: Int,
    val minLevel: Int,
    val maxLevel: Int,
    /** Gates not yet met; always empty when the run is not known. */
    val missing: List<Requirement>,
    val isDupe: Boolean,
    /**
     * Chance this species is the first encounter once dupes and unreachable species are
     * taken out and the rest renormalised; null when it is one of those.
     */
    val oddsNow: Int?,
)

/** One wild table (grass, surf, a rod…, under its conditions such as night) of one area. */
data class MethodTable(
    val method: EncounterMethod,
    /** All gates of the method, met or not. */
    val requires: List<Requirement>,
    val missing: List<Requirement>,
    val rows: List<WildRow>,
    /** The table's conditions (`time:night`, `swarm`); empty for the default table. */
    val conditions: List<String> = emptyList(),
    /** The data's notes on this method; one a sibling table already carries is left off. */
    val notes: List<String> = emptyList(),
    /** The data marks the table as approximated or unverified. */
    val approximate: Boolean = false,
) {
    val locked: Boolean get() = missing.isNotEmpty()
    val table: EncounterTable get() = EncounterTable(method, conditions)

    /** The conditions in words ("Night", "Swarm"), or null for the default table. */
    fun conditionLabel(nameOf: (String) -> String): String? = conditions.takeIf { it.isNotEmpty() }?.let { EncounterConditions.label(it, nameOf) }
}

data class AreaTable(val area: Area, val methods: List<MethodTable>)

/** How a special encounter plays under the run's rules, in a sentence. */
enum class SpecialTreatment(val sentence: String) {
    STARTER("Its own slot: your starter."),
    OWN_SLOT("Its own encounter on the route."),
    SHARED("Uses this place's encounter."),
    NOT_COUNTED("Doesn't use an encounter."),
    UNCATCHABLE("Can't be caught."),
    EVENT_ONLY("Event only, so it never shows on the route."),
    ROAMER("Roams the region, so it is not on the route."),
}

object LocationReference {
    fun treatment(special: SpecialEncounter, ruleset: Ruleset): SpecialTreatment = when {
        special.eventOnly -> SpecialTreatment.EVENT_ONLY
        special.uncatchable -> SpecialTreatment.UNCATCHABLE
        special.type == SpecialType.ROAMER -> SpecialTreatment.ROAMER
        special.type == SpecialType.STARTER -> SpecialTreatment.STARTER
        special.type == SpecialType.BUG_CONTEST -> SpecialTreatment.OWN_SLOT
        special.type == SpecialType.TRADE -> if (ruleset.tradesCount) SpecialTreatment.OWN_SLOT else SpecialTreatment.NOT_COUNTED
        special.type.isGiftLike && ruleset.giftsSeparate -> SpecialTreatment.OWN_SLOT
        special.type == SpecialType.STATIC && ruleset.staticsSeparate -> SpecialTreatment.OWN_SLOT
        else -> SpecialTreatment.SHARED
    }

    /**
     * The location's wild tables by area and method. With a [run], rows know which gates
     * are unmet and which species are dupes, and carry the odds of being the first
     * encounter; without one every gate is shown plainly and nothing is a dupe.
     */
    fun tables(location: Location, run: Run?, data: GameData): List<AreaTable> {
        val claimed = if (run == null || run.ruleset.dupes == DupesMode.OFF) emptySet()
        else DupesClause.claimedFamilies(run, data)
        val wildOf = { area: Area -> if (run == null) area.wild else WildTables.of(area, run.ruleset) }
        return location.areas.filter { wildOf(it).isNotEmpty() }.map { area ->
            val methods = wildOf(area).groupBy { it.table }.map { (table, list) ->
                val gates = (area.requires + list.flatMap { it.requires }).distinct()
                val missing = if (run == null) emptyList() else Gates.missing(gates, run, data)
                // The aggregated species[] of the contract: one row per species, rates summed.
                val bySpecies = list.groupBy { it.speciesId }
                val liveTotal = if (missing.isNotEmpty()) 0
                else bySpecies.filterKeys { data.familyOf(it) !in claimed }.values.sumOf { l -> l.sumOf { it.rate } }
                val rows = bySpecies.mapNotNull { (id, same) ->
                    val species = data.species(id) ?: return@mapNotNull null
                    val rate = same.sumOf { it.rate }
                    val dupe = data.familyOf(id) in claimed
                    WildRow(
                        species = species,
                        rate = rate,
                        minLevel = same.minOf { it.minLevel },
                        maxLevel = same.maxOf { it.maxLevel },
                        missing = if (run == null) emptyList() else Gates.missing(same.flatMap { it.requires } + area.requires, run, data),
                        isDupe = dupe,
                        oddsNow = if (dupe || liveTotal == 0) null else Math.round(rate * 100f / liveTotal),
                    )
                }.sortedByDescending { it.rate }
                MethodTable(
                    table.method, gates, missing, rows, table.conditions,
                    notes = list.mapNotNull { it.notes }.distinct(),
                    approximate = list.any { it.approximate },
                )
            }.sortedBy { it.method.sortOrder } // stable: a method's tables keep the data's order (morning, day, night, swarm…)
            // A note shared by several tables of an area (Safari Zone rules) is said once, under the first.
            val seen = mutableSetOf<String>()
            AreaTable(area, methods.map { m -> m.copy(notes = m.notes.filter { seen.add(it) }) })
        }
    }

    fun specials(location: Location, data: GameData): List<SpecialEncounter> =
        data.specials.filter { it.locationId == location.id }

    /** TM/HM and key item placements at the location, ahead of the long tail of potions. */
    fun items(location: Location, data: GameData): List<ItemLocation> =
        data.itemLocations.filter { it.locationId == location.id }

    fun bosses(location: Location, data: GameData): List<Boss> = data.bosses.filter { it.locationId == location.id }

    /** Regular trainers (bosses are listed on their own), strongest first. */
    fun trainers(location: Location, data: GameData): List<TrainerInfo> =
        data.trainers.filter { it.locationId == location.id && !it.isBoss }.sortedByDescending { it.maxLevel }
}
