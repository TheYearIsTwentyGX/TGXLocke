package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Area
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterConditions
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.WildEncounter

/**
 * Whether the player has met a gate. Tokens the player marked are met; badges are also
 * met by beating their gym leader; field moves by their HM and badge; story flags pass
 * on what they imply. Unknown kinds are never met, as the data contract asks.
 */
object Gates {
    fun satisfied(req: Requirement, run: Run, data: GameData): Boolean = satisfied(req, run, data, depth = 0)

    private fun satisfied(req: Requirement, run: Run, data: GameData, depth: Int): Boolean {
        if (req.token in run.obtained) return true
        if (depth > 4) return false
        if (data.storyFlags.any { "flag:${it.id}" in run.obtained && req.token in it.implies }) return true
        return when (req.kind) {
            "badge" -> data.badges.firstOrNull { it.id == req.value }?.bossId?.let { it in run.victories } == true
            "boss" -> req.value in run.victories
            // `badges:3`: any three of the game's badges, in whatever order they came (Scarlet and Violet).
            "badges" -> req.value.toIntOrNull()?.let { n -> data.badges.count { satisfied(Requirement.badge(it.id), run, data, depth + 1) } >= n } == true
            "field_move" -> data.fieldMoves.firstOrNull { it.id == req.value }?.requires
                ?.let { it.isNotEmpty() && it.all { r -> satisfied(r, run, data, depth + 1) } } == true
            else -> false
        }
    }

    fun missing(reqs: List<Requirement>, run: Run, data: GameData): List<Requirement> =
        reqs.distinct().filterNot { satisfied(it, run, data) }

    /**
     * Gates worth a switch in Run settings: the items, field moves and story flags the
     * game's encounters ask for (badges follow from beaten bosses), plus the National Dex.
     */
    fun toggleable(data: GameData): List<Requirement> {
        val used = data.locations.flatMap { l -> l.areas.flatMap { a -> a.requires + a.wild.flatMap { it.requires } } } +
            data.specials.flatMap { it.requires }
        // The National Dex gates evolutions too, so it is offered whenever the game has the flag.
        val nationalDex = Requirement(Evolutions.NATIONAL_DEX).takeIf { r -> data.storyFlags.any { "flag:${it.id}" == r.token } }
        return (used + listOfNotNull(nationalDex))
            .filter { it.kind != "badge" && it.kind != "badges" && it.kind != "boss" && data.storyFlags.none { f -> f.unobtainable && it.token == "flag:${f.id}" } }
            .distinct()
            .sortedWith(compareBy({ listOf("item", "field_move", "flag").indexOf(it.kind) }, { it.token }))
    }
}

/**
 * The wild tables a run counts: Poké Radar and dual-slot tables, SOS and Island Scan ones,
 * the Grand Underground's Hideaways, Max Raid dens and Tera Raid Battles, only when the ruleset opts in.
 */
object WildTables {
    fun counts(w: WildEncounter, ruleset: Ruleset): Boolean =
        (ruleset.radarAndDualSlot || w.conditions.none(EncounterConditions::isOptIn)) &&
            (ruleset.sosAndIslandScan || !w.method.isOptIn) &&
            (ruleset.hideaways || !w.method.isHideaway) &&
            (ruleset.maxRaidDens || !w.method.isRaidDen) &&
            (ruleset.teraRaids || !w.method.isTeraRaid)

    /** The game has SOS or Island Scan tables, which a ruleset may opt into ([Ruleset.sosAndIslandScan]). */
    fun hasOptInMethods(data: GameData): Boolean = data.locations.any { l -> l.areas.any { a -> a.wild.any { it.method.isOptIn } } }

    /** The game has Grand Underground Hideaways, which a ruleset may opt into ([Ruleset.hideaways]). */
    fun hasHideaways(data: GameData): Boolean = data.locations.any { l -> l.areas.any { a -> a.wild.any { it.method.isHideaway } } }

    /** The game has Max Raid dens, which a ruleset may opt into ([Ruleset.maxRaidDens]). */
    fun hasRaidDens(data: GameData): Boolean = data.locations.any { l -> l.areas.any { a -> a.wild.any { it.method.isRaidDen } } }

    /** The game has Tera Raid Battles, which a ruleset may opt into ([Ruleset.teraRaids]). */
    fun hasTeraRaids(data: GameData): Boolean = data.locations.any { l -> l.areas.any { a -> a.wild.any { it.method.isTeraRaid } } }

    fun of(area: Area, ruleset: Ruleset): List<WildEncounter> = area.wild.filter { counts(it, ruleset) }
}

/** The dupes clause: matched by evolution family, as nuzlocke.app does. */
object DupesClause {
    fun countsAsClaim(status: EncounterStatus?, ruleset: Ruleset): Boolean = when (status) {
        null -> false
        EncounterStatus.CAPTURED, EncounterStatus.RECEIVED, EncounterStatus.TRADED,
        EncounterStatus.DEAD, EncounterStatus.TRASH -> true
        EncounterStatus.MISSED -> ruleset.missedCountAsDupes
        // Shiny clause: a shiny never blocks its line.
        EncounterStatus.SHINY -> !ruleset.shinyClause
    }

    /** Families already claimed by the run, ignoring [excludingKey] (the slot being edited). */
    fun claimedFamilies(run: Run, data: GameData, excludingKey: String? = null): Set<String> =
        run.encounters.values
            .filter { it.slotKey != excludingKey && it.speciesId != null && countsAsClaim(it.status, run.ruleset) }
            .mapNotNull { it.speciesId?.let(data::familyOf) }
            .toSet()

    fun isDupe(speciesId: String, run: Run, data: GameData, excludingKey: String? = null): Boolean =
        run.ruleset.dupes != DupesMode.OFF && data.familyOf(speciesId) in claimedFamilies(run, data, excludingKey)
}

/** One species the picker offers for a slot, with everything its row needs to say. */
data class Candidate(
    val species: Species,
    val options: List<EncounterOption>,
    val isDupe: Boolean,
    /** Gates not yet met for every way this species appears here. */
    val missing: List<Requirement>,
    /**
     * Chance this species is the first encounter for each wild table (method and conditions,
     * such as land at night) once dupes and unreachable species are removed.
     */
    val oddsAfterDupes: Map<EncounterTable, Int>,
) {
    val totalRate: Int get() = options.sumOf { it.rate ?: 0 }
    val minLevel: Int? get() = options.mapNotNull { it.minLevel }.minOrNull()
}

object EncounterOptions {
    /**
     * The picker's list for a slot. Dupes are hidden in [DupesMode.HIDE], flagged and
     * sorted last otherwise; reachable species come before ones behind a gate.
     */
    fun candidates(slot: PlannedSlot, run: Run, data: GameData): List<Candidate> {
        val claimed = if (run.ruleset.dupes == DupesMode.OFF) emptySet()
        else DupesClause.claimedFamilies(run, data, excludingKey = slot.key)
        fun reachable(o: EncounterOption) = Gates.missing(o.requires, run, data).isEmpty()

        val liveRates = slot.candidates
            .filter { it.method != null && it.rate != null && reachable(it) && data.familyOf(it.speciesId) !in claimed }
            .groupBy { it.table!! }
            .mapValues { (_, list) -> list.sumOf { it.rate ?: 0 } }

        val all = slot.candidates.groupBy { it.speciesId }.mapNotNull { (id, options) ->
            val species = data.species(id) ?: return@mapNotNull null
            val dupe = data.familyOf(id) in claimed
            // Missing only if no way in is open: a species also in the grass is not "behind Surf".
            val missing = if (options.any(::reachable)) emptyList()
            else Gates.missing(options.flatMap { it.requires }, run, data)
            val odds = if (dupe) emptyMap() else options
                .filter { it.method != null && it.rate != null && reachable(it) }
                .groupBy { it.table!! }
                .mapNotNull { (table, list) ->
                    val total = liveRates[table] ?: 0
                    if (total == 0) null else table to Math.round(list.sumOf { it.rate ?: 0 } * 100f / total)
                }
                .toMap()
            Candidate(species, options, dupe, missing, odds)
        }
        val visible = if (run.ruleset.dupes == DupesMode.HIDE) all.filterNot { it.isDupe } else all
        return visible.sortedWith(
            compareBy<Candidate> { it.isDupe }
                .thenBy { it.missing.isNotEmpty() }
                .thenByDescending { it.totalRate }
                .thenBy { it.species.dex },
        )
    }
}
