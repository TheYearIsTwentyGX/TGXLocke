package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.EvolutionMethod
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Run

/** What a quick level change would do to one run Pokémon, worked out before it is made. */
data class LevelStep(
    val slotKey: String,
    val from: Int,
    val to: Int,
    /** The run's next level cap; null when caps are off or every capped boss is beaten. */
    val cap: LevelCap?,
    /** The new level against [cap]. */
    val check: CapCheck,
    /** Why the rules refuse the step, in a sentence; null when it is allowed. */
    val refusal: String?,
    /** Level-up moves the species learns on the way up, levels after [from] up to [to]. */
    val learns: List<String>,
    /** Species it can evolve into by level, for an evolution level reached on the way up. */
    val evolvesInto: List<String>,
) {
    val allowed: Boolean get() = refusal == null
    val up: Boolean get() = to > from
    /** Over a soft cap: allowed, but worth a warning. */
    val overCap: Boolean get() = check == CapCheck.OVER
}

/**
 * The party's quick level buttons: +1 on a tap, −1 on a long press. The level cap rule
 * decides: a hard cap refuses a step over the cap, a soft cap allows it and warns.
 */
object QuickLevel {
    const val MAX_LEVEL = 100

    /** The step from the Pokémon's level by [by] levels, or null when the slot has no Pokémon. */
    fun step(run: Run, data: GameData, key: String, by: Int = 1): LevelStep? {
        val e = run.encounter(key) ?: return null
        val speciesId = e.speciesId ?: return null
        val from = e.level ?: e.metLevel
        val cap = LevelCaps.next(run, data)
        if (from == null) {
            return LevelStep(key, 0, 0, cap, CapCheck.UNDER, "Set its level first: tap Edit.", emptyList(), emptyList())
        }
        val to = from + by
        val check = if (run.ruleset.levelCaps == LevelCapScope.OFF) CapCheck.UNDER else LevelCaps.check(to, cap)
        val refusal = when {
            !e.isAvailable -> "Only a Pokémon you have can level up."
            to > MAX_LEVEL -> "It's already level $MAX_LEVEL."
            to < 1 -> "Level 1 is as low as it goes."
            by > 0 && check == CapCheck.OVER && run.ruleset.hardLevelCaps && cap != null ->
                "Hard level cap: nothing goes past level ${cap.level} before ${cap.boss.name}."
            else -> null
        }
        val learns = if (to > from) {
            Learnsets.of(data, speciesId).levelUp.filter { it.level in (from + 1)..to }.map { it.moveId }.distinct()
        } else emptyList()
        val evolves = if (to > from) {
            data.species(speciesId)?.evolutions.orEmpty()
                .filter { it.possible && it.method == EvolutionMethod.LEVEL && it.level != null && it.level in (from + 1)..to }
                .map { it.to }
        } else emptyList()
        return LevelStep(key, from, to, cap, check, refusal, learns, evolves)
    }

    /** Makes the step: the new level, or the rules' refusal. */
    fun apply(run: Run, data: GameData, key: String, by: Int, now: Long): Edit {
        val step = step(run, data, key, by) ?: return Edit.Rejected("Pick a Pokémon first.")
        step.refusal?.let { return Edit.Rejected(it) }
        return EncounterEdits.update(run, key, now) { it.copy(level = step.to) }
    }

    /** What the next +1 brings, for the level button's hint: "Learns Razor Leaf", "Can evolve". Null when nothing. */
    fun hint(step: LevelStep?, data: GameData): String? {
        if (step == null || !step.up || !step.allowed) return null
        val learns = step.learns.joinToString(" and ") { data.move(it)?.name ?: GameData.prettify(it) }
        val evolves = step.evolvesInto.mapNotNull { data.species(it)?.name }.joinToString(" or ")
        return when {
            learns.isNotEmpty() && evolves.isNotEmpty() -> "Learns $learns, can evolve"
            learns.isNotEmpty() -> "Learns $learns"
            evolves.isNotEmpty() -> "Can evolve into $evolves"
            else -> null
        }
    }

    /** The sentence after the step, for the Undo snackbar: "Sprout is level 20 and learns Razor Leaf." */
    fun message(name: String, step: LevelStep, data: GameData): String = buildString {
        if (!step.up) {
            append("$name is back to level ${step.to}.")
            return@buildString
        }
        append("$name is level ${step.to}")
        val learns = step.learns.joinToString(" and ") { data.move(it)?.name ?: GameData.prettify(it) }
        if (learns.isNotEmpty()) append(" and learns $learns")
        append('.')
        val evolves = step.evolvesInto.mapNotNull { data.species(it)?.name }.joinToString(" or ")
        if (evolves.isNotEmpty()) append(" It can evolve into $evolves.")
        if (step.overCap && step.cap != null) append(" That's over the level cap of ${step.cap.level}.")
    }
}
