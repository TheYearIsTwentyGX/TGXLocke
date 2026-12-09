package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterSlot
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species

/** The dupes clause: matched by evolution line, as nuzlocke.app does. */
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
    fun claimedFamilies(run: Run, data: GameData, excludingKey: String? = null): Set<Int> =
        run.encounters.values
            .filter { it.slotKey != excludingKey && it.speciesId != null && countsAsClaim(it.status, run.ruleset) }
            .mapNotNull { it.speciesId?.let(data::familyOf) }
            .toSet()

    fun isDupe(speciesId: Int, run: Run, data: GameData, excludingKey: String? = null): Boolean =
        run.ruleset.dupes != DupesMode.OFF && data.familyOf(speciesId) in claimedFamilies(run, data, excludingKey)
}

/** One species the picker offers for a slot, with everything the row needs to say about it. */
data class Candidate(
    val species: Species,
    val slots: List<EncounterSlot>,
    val isDupe: Boolean,
    /** Requirements the run has not marked as obtained. */
    val missing: List<Requirement>,
    /**
     * Chance this species is the first encounter for each wild method once dupes and
     * unreachable species are removed. Null for methods with no rates.
     */
    val oddsAfterDupes: Map<EncounterMethod, Int>,
) {
    val totalRate: Int get() = slots.sumOf { it.rate ?: 0 }
    val minLevel: Int get() = slots.minOf { it.minLevel }
    val maxLevel: Int get() = slots.maxOf { it.maxLevel }
}

object EncounterOptions {
    /**
     * The picker's list for a slot. Dupes are hidden in [DupesMode.HIDE], flagged and
     * sorted last otherwise; reachable species come before ones behind a missing requirement.
     */
    fun candidates(slot: PlannedSlot, run: Run, data: GameData): List<Candidate> {
        val claimed = if (run.ruleset.dupes == DupesMode.OFF) emptySet()
        else DupesClause.claimedFamilies(run, data, excludingKey = slot.key)

        val bySpecies = slot.candidates.groupBy { it.speciesId }
        val reachable = slot.candidates.filter { s -> s.requirements.all { it.id in run.obtained } }
        val liveRates = reachable
            .filter { data.familyOf(it.speciesId) !in claimed && it.rate != null }
            .groupBy { it.method }
            .mapValues { (_, list) -> list.sumOf { it.rate ?: 0 } }

        val all = bySpecies.mapNotNull { (id, slots) ->
            val species = data.species(id) ?: return@mapNotNull null
            val dupe = data.familyOf(id) in claimed
            val missing = slots.flatMap { it.requirements }.distinctBy { it.id }.filter { it.id !in run.obtained }
            val odds = if (dupe) emptyMap() else slots
                .filter { s -> s.rate != null && s.requirements.all { it.id in run.obtained } }
                .groupBy { it.method }
                .mapNotNull { (method, list) ->
                    val total = liveRates[method] ?: return@mapNotNull null
                    if (total == 0) null else method to Math.round(list.sumOf { it.rate ?: 0 } * 100f / total)
                }
                .toMap()
            Candidate(species, slots, dupe, missing, odds)
        }
        val visible = if (run.ruleset.dupes == DupesMode.HIDE) all.filterNot { it.isDupe } else all
        return visible.sortedWith(
            compareBy<Candidate> { it.isDupe }
                .thenBy { it.missing.isNotEmpty() }
                .thenByDescending { it.totalRate }
                .thenBy { it.species.id },
        )
    }
}
