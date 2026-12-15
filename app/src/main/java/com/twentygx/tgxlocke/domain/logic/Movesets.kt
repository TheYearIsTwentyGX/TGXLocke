package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.CompetitiveSet
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species

/** How a move can be had in this game. */
enum class SourceKind { LEVEL_UP, MACHINE, TUTOR, EGG }

/** One way to get a move, with where and when. */
data class MoveSource(
    val kind: SourceKind,
    /** "Lv 40 as Kadabra, before it evolves", "TM29 in Saffron City: Mr. Psychic's house, gift", "Tutor on Route 4, one time only". */
    val how: String,
    /** Story position it becomes reachable (see [StoryTiming]); null when normal play can't reach it. */
    val position: Int?,
    /** The stage that learns it by level, and the level. */
    val stage: Species? = null,
    val level: Int? = null,
    /** True when only a pre-evolution learns it by level: it must be learned before evolving. */
    val beforeEvolving: Boolean = false,
    val itemId: String? = null,
    /** Only by luck: Pickup finds. */
    val luck: Boolean = false,
)

/** One move of a recommended set, checked against this game. */
data class RecommendedMove(
    val move: Move,
    /** For `hidden_power_<type>`: the type Smogon wants, which the Pokémon's IVs decide. */
    val hiddenPowerType: PokemonType? = null,
    /** Every way to get it in this game, earliest first. Empty: the line can't learn it here. */
    val sources: List<MoveSource>,
    /** The closest move the line can learn here, when this one isn't. */
    val substitute: RecommendedMove? = null,
    /** Smogon's other options for the slot that the line can learn here, by name. */
    val alternatives: List<String> = emptyList(),
    /** Smogon's other options for the slot that the line can't learn here. */
    val unavailableAlternatives: List<String> = emptyList(),
    /** The run Pokémon already knows it. */
    val known: Boolean = false,
    /** Why the in-game pick chose it: "STAB", "Hits Rock, Ground and Fire super-effectively". */
    val why: String? = null,
) {
    val legal: Boolean get() = sources.isNotEmpty()
    val best: MoveSource? get() = sources.firstOrNull()
    val name: String get() = hiddenPowerType?.let { "Hidden Power ${it.label}" } ?: move.name
}

enum class SetKind { IN_GAME, SMOGON }

data class RecommendedSet(
    val kind: SetKind,
    /** "In-game pick", or Smogon's set name. */
    val name: String,
    /** Smogon format (`ou`), for Smogon sets. */
    val format: String? = null,
    val moves: List<RecommendedMove>,
)

/** The recommendations for one final evolution of a line. */
data class LineMoveset(
    val finalEvo: Species,
    val inGame: RecommendedSet,
    val smogon: List<RecommendedSet>,
)

/** The next recommended move a run Pokémon can get, worded for one line. */
data class NextMove(val move: RecommendedMove, val text: String)

/**
 * Recommended movesets for a line's final evolution(s): Smogon's sets for the game's generation
 * (shared sets.json) checked against what the line can learn in this game, and an in-game pick
 * built from the moves it can learn here, under the game's physical/special split.
 */
object Movesets {
    /** Status moves that do the same job, for substitutes. Same-effect moves count too. */
    private val EQUIVALENT_EFFECTS = listOf(
        setOf("protect", "endure"),
        setOf("restore_hp", "softboiled", "morning_sun", "synthesis", "moonlight", "wish"),
    )

    private const val HIDDEN_POWER = "hidden_power"

    /** Setup moves worth a slot in-game, best first. */
    private val PHYSICAL_SETUP = listOf("dragon_dance", "swords_dance", "bulk_up")
    private val SPECIAL_SETUP = listOf("calm_mind", "growth")
    private val STATUS = listOf("thunder_wave", "sleep_powder", "spore", "hypnosis", "stun_spore", "toxic")

    /** Recommendations for every final evolution [speciesId] can reach. */
    fun forSpecies(data: GameData, speciesId: String, encounter: Encounter? = null, starter: String? = null): List<LineMoveset> =
        NatureGrades.finalEvolutions(data, speciesId).map { f ->
            LineMoveset(f, inGame(data, f, encounter, starter), smogon(data, f, encounter, starter))
        }

    /** The line from its root to [finalEvo], root first. */
    fun line(data: GameData, finalEvo: Species): List<Species> =
        generateSequence(finalEvo) { s -> s.evolvesFrom?.let(data::species) }.toList().reversed()

    /** Every way the line of [finalEvo] can get [moveId] in this game, earliest first. */
    fun sources(data: GameData, finalEvo: Species, moveId: String, starter: String? = null): List<MoveSource> {
        val timing = StoryTiming.of(data)
        val stages = line(data, finalEvo)
        val out = mutableListOf<MoveSource>()

        // Gen 3 teaches no level 1 moves on evolving: they count only for the line's first stage.
        val levels = stages.mapIndexedNotNull { i, st ->
            data.learnsets[st.id].orEmpty()
                .filter { it.method == LearnMethod.LEVEL_UP && it.moveId == moveId && it.level != null && (i == 0 || it.level > 1) }
                .minByOrNull { it.level!! }?.let { st to it.level!! }
        }
        val finalLevel = levels.firstOrNull { it.first.id == finalEvo.id }?.second
        // A stage is worth naming only if no later stage learns it as early (Pikachu over Pichu).
        val useful = levels.filterIndexed { i, (_, lv) -> levels.drop(i + 1).none { it.second <= lv } }
        useful.filter { (st, lv) -> st.id == finalEvo.id || finalLevel == null || lv < finalLevel }.forEach { (st, lv) ->
            val before = st.id != finalEvo.id && finalLevel == null
            val how = (if (lv <= 1) "Knows it from the start" else "Lv $lv") + " as ${st.name}" + if (before) ", before it evolves" else ""
            out += MoveSource(SourceKind.LEVEL_UP, how, timing.levelPosition(lv, starter), stage = st, level = lv, beforeEvolving = before)
        }

        val entries = stages.flatMap { st -> data.learnsets[st.id].orEmpty().map { st to it } }.filter { it.second.moveId == moveId }
        if (entries.any { it.second.method == LearnMethod.MACHINE }) {
            data.machines.filterValues { it == moveId }.keys.forEach { itemId ->
                val label = data.itemName(itemId)
                val all = ItemReference.placementsOf(data, itemId)
                val placed = all.filter { it.locationId != null }.map { it to timing.position(it) }.sortedBy { it.second ?: Int.MAX_VALUE }
                val first = placed.firstOrNull()
                when {
                    first != null -> {
                        val p = first.first
                        val line = ItemReference.sourceLine(data, p).let { if (ItemReference.areaLabel(data, p) == null) it.replaceFirstChar(Char::lowercase) else it }
                        out += MoveSource(SourceKind.MACHINE, "$label: ${data.locationName(p.locationId!!)}, $line", first.second, itemId = itemId)
                    }
                    // TM10 (Hidden Power) only turns up through Pickup in FRLG.
                    all.isNotEmpty() -> out += MoveSource(SourceKind.MACHINE, "$label: only found by a Pokémon with Pickup, by luck", 0, itemId = itemId, luck = true)
                    else -> out += MoveSource(SourceKind.MACHINE, "$label: not placed in this game", null, itemId = itemId)
                }
            }
        }
        if (entries.any { it.second.method == LearnMethod.TUTOR }) {
            data.tutors.filter { it.moveId == moveId && (it.species.isEmpty() || it.species.any { s -> stages.any { st -> st.id == s } }) }.forEach { t ->
                val once = if (t.oneTime) ", one time only" else ""
                out += MoveSource(SourceKind.TUTOR, "Tutor in ${data.locationName(t.locationId)}$once", timing.position(t.locationId, t.requires))
            }
        }
        if (entries.any { it.second.method == LearnMethod.EGG }) {
            // Breeding opens with the game's Day-Care (FRLG's is on Four Island, past the Champion).
            val breeding = data.game.mechanics.breeding
            if (breeding != null) {
                val daycare = timing.position(breeding.locationId, breeding.requires)
                out += MoveSource(SourceKind.EGG, "Egg move: breed it at ${breeding.label}", daycare)
            }
        }
        return out.sortedBy { it.position ?: Int.MAX_VALUE }
    }

    /** Smogon's sets for [finalEvo] (Little Cup aside), each move checked against this game. */
    /** Why a game offers only the in-game pick: a ROM hack has no Smogon sets (its Pokémon and moves differ from theirs). */
    fun noSetsNote(data: GameData): String? =
        if (data.competitiveSets.isEmpty() && data.game.isHack) "Smogon has no sets for this hack, so this pick is the only one." else null

    fun smogon(data: GameData, finalEvo: Species, encounter: Encounter? = null, starter: String? = null): List<RecommendedSet> =
        data.competitiveSets[finalEvo.id].orEmpty().filter { it.format != "lc" }.map { set -> smogonSet(data, finalEvo, set, encounter, starter) }

    private fun smogonSet(data: GameData, finalEvo: Species, set: CompetitiveSet, encounter: Encounter?, starter: String?): RecommendedSet {
        val moves = set.moves.mapNotNull { slot ->
            val options = slot.mapNotNull { recommend(data, finalEvo, it, encounter, starter) }
            val primary = options.firstOrNull { it.legal } ?: options.firstOrNull() ?: return@mapNotNull null
            val others = options.filter { it !== primary }
            primary.copy(alternatives = others.filter { it.legal }.map { it.name }, unavailableAlternatives = others.filterNot { it.legal }.map { it.name })
        }
        return RecommendedSet(SetKind.SMOGON, set.name, set.format, moves)
    }

    /** One Smogon move id (`hidden_power_fire` included), checked and, when it isn't learnable here, substituted. */
    fun recommend(data: GameData, finalEvo: Species, smogonId: String, encounter: Encounter? = null, starter: String? = null): RecommendedMove? {
        val hpType = smogonId.removePrefix("${HIDDEN_POWER}_").takeIf { smogonId.startsWith("${HIDDEN_POWER}_") }?.let(PokemonType::fromId)
        val moveId = if (hpType != null) HIDDEN_POWER else smogonId
        val move = data.move(moveId) ?: return null
        val sources = sources(data, finalEvo, moveId, starter)
        val known = encounter?.moves?.contains(moveId) == true
        val sub = if (sources.isEmpty()) substitute(data, finalEvo, move, starter)?.let { s -> s.copy(known = encounter?.moves?.contains(s.move.id) == true) } else null
        return RecommendedMove(move, hpType, sources, sub, known = known)
    }

    /**
     * The closest move the line can learn here. For an attack: the same type and effect, else the
     * strongest of the same type, else the same effect. For a status move: one that does the same job.
     */
    fun substitute(data: GameData, finalEvo: Species, move: Move, starter: String? = null): RecommendedMove? {
        val learnable = learnable(data, finalEvo).filter { it.id != move.id }
        val damaging = NatureGrades.movePower(move) > 0
        val effects = EQUIVALENT_EFFECTS.firstOrNull { move.effect in it } ?: setOfNotNull(move.effect)
        fun strength(m: Move) = NatureGrades.movePower(m) * NatureGrades.accuracy(m)
        val sameEffect = learnable.filter { it.effect in effects && it.effect != "hit" && (NatureGrades.movePower(it) > 0) == damaging }
            .sortedWith(compareBy<Move>({ it.type != move.type }, { -strength(it) }))
        val sameType = if (damaging) {
            learnable.filter { it.type == move.type && NatureGrades.movePower(it) > 0 && it.effect !in NatureGrades.SKIPPED_EFFECTS }.sortedByDescending(::strength)
        } else {
            emptyList()
        }
        val pick = if (damaging) {
            sameEffect.firstOrNull { it.type == move.type } ?: sameType.firstOrNull() ?: sameEffect.firstOrNull()
        } else {
            sameEffect.firstOrNull()
        } ?: return null
        return RecommendedMove(pick, sources = sources(data, finalEvo, pick.id, starter))
    }

    /** Every move the line of [finalEvo] can learn in this game, by any method. */
    fun learnable(data: GameData, finalEvo: Species): List<Move> {
        val stages = line(data, finalEvo)
        val finalIds = data.learnsets[finalEvo.id].orEmpty().map { it.moveId }
        val preEvoLevelUp = stages.filter { it.id != finalEvo.id }
            .flatMap { s -> data.learnsets[s.id].orEmpty().filter { it.method == LearnMethod.LEVEL_UP }.map { it.moveId } }
        return (finalIds + preEvoLevelUp).distinct().mapNotNull(data::move)
    }

    /**
     * A Nuzlocke-minded set from the moves the line can learn here: the best STAB attack per STAB type
     * on the side it attacks from (by type up to Gen 3, per move from Gen 4), then coverage for the types those miss.
     * Moves are scored on power, STAB, accuracy and PP, and marked down when they only come late in the
     * game. Egg moves are left out: breeding opens after the Champion.
     */
    fun inGame(data: GameData, finalEvo: Species, encounter: Encounter? = null, starter: String? = null): RecommendedSet {
        val profile = NatureGrades.profile(data, finalEvo)
        val timing = StoryTiming.of(data)
        val physicalSide = when (profile.style) {
            AttackStyle.PHYSICAL -> setOf(true)
            AttackStyle.SPECIAL -> setOf(false)
            AttackStyle.MIXED -> setOf(true, false)
        }
        val base = finalEvo.baseStats
        val mechanics = data.game.mechanics
        val candidates = learnable(data, finalEvo)
            .filter { NatureGrades.movePower(it) > 0 && it.effect !in NatureGrades.SKIPPED_EFFECTS && mechanics.isPhysical(it) in physicalSide }
            .mapNotNull { m ->
                val src = sources(data, finalEvo, m.id, starter).filter { it.kind != SourceKind.EGG && it.position != null }
                if (src.isEmpty()) return@mapNotNull null
                val pos = src.first().position
                val late = when {
                    timing.isPostgame(pos) -> 0.6
                    timing.isLate(pos) -> 0.85
                    else -> 1.0
                }
                val stat = if (profile.style == AttackStyle.MIXED && base != null) {
                    (if (mechanics.isPhysical(m)) base.atk else base.spa).toDouble() / maxOf(base.atk, base.spa)
                } else {
                    1.0
                }
                val pp = if (m.pp < 10) 0.9 else 1.0
                // In-game there is rarely sun: Solar Beam spends a turn charging.
                val charge = if (m.effect == "solar_beam") 0.6 else 1.0
                val stab = if (m.type in finalEvo.types) 1.5 else 1.0
                Candidate(m, src, NatureGrades.movePower(m) * stab * NatureGrades.accuracy(m) * pp * charge * late * stat)
            }
            .sortedByDescending { it.score }

        val chosen = mutableListOf<Pair<Candidate, String>>()
        finalEvo.types.forEach { t ->
            candidates.firstOrNull { it.move.type == t }?.let { chosen += it to "STAB" }
        }
        chosen.sortByDescending { it.first.score }
        fun hits(type: PokemonType): Set<PokemonType> = data.types.filter { data.effectiveness(type, listOf(it)) > 1.0 }.toSet()
        while (chosen.size < 4) {
            val covered = chosen.flatMap { hits(it.first.move.type) }.toSet()
            val usedTypes = chosen.map { it.first.move.type }.toSet()
            val next = candidates.filter { it.move.type !in usedTypes }
                .maxWithOrNull(compareBy<Candidate>({ (hits(it.move.type) - covered).size.coerceAtMost(3) }, { it.score }))
                ?: break
            val gained = (hits(next.move.type) - covered).map { it.label }
            chosen += next to if (gained.isEmpty()) "Strongest left" else "Hits ${list(gained.take(3))} super-effectively"
        }
        // Fewer than four useful attacks: a setup or status move fills the gap.
        val utilities = (if (profile.style == AttackStyle.SPECIAL) SPECIAL_SETUP else PHYSICAL_SETUP) + STATUS
        val learnableIds = learnable(data, finalEvo).map { it.id }.toSet()
        for (id in utilities) {
            if (chosen.size >= 4) break
            if (id !in learnableIds) continue
            val move = data.move(id) ?: continue
            val src = sources(data, finalEvo, id, starter).filter { it.kind != SourceKind.EGG && it.position != null && !it.luck }
            if (src.isEmpty() || timing.isPostgame(src.first().position)) continue
            chosen += Candidate(move, src, 0.0) to if (id in STATUS) "Status" else "Sets up"
        }
        val moves = chosen.map { (c, why) -> RecommendedMove(c.move, sources = c.sources, known = encounter?.moves?.contains(c.move.id) == true, why = why) }
        return RecommendedSet(SetKind.IN_GAME, "In-game pick", null, moves)
    }

    /**
     * The soonest recommended move the run Pokémon doesn't know yet: one its current stage learns at a
     * coming level ("Psychic at Lv 40"), a TM the run already has ("Ice Beam (TM13, already got)"), or
     * else the earliest one to become reachable.
     */
    fun next(data: GameData, set: RecommendedSet, encounter: Encounter, run: Run): NextMove? {
        val level = encounter.level ?: 0
        val timing = StoryTiming.of(data)
        data class Option(val move: RecommendedMove, val key: Int, val text: String)
        val options = set.moves.flatMap { listOfNotNull(it, it.substitute) }
            .filter { it.legal && !it.known }
            .mapNotNull { m ->
                val byLevel = m.sources.firstOrNull { it.kind == SourceKind.LEVEL_UP && it.stage?.id == encounter.speciesId && (it.level ?: 0) > level }
                val tm = m.sources.firstOrNull { it.kind == SourceKind.MACHINE && it.itemId != null && ItemReference.has(run, it.itemId) }
                when {
                    tm != null -> Option(m, Int.MIN_VALUE, "${m.name} (${data.itemName(tm.itemId!!)}, already got)")
                    byLevel != null -> Option(m, timing.levelPosition(byLevel.level!!, run.starter), "${m.name} at Lv ${byLevel.level}")
                    else -> m.sources.firstOrNull { it.kind != SourceKind.LEVEL_UP || it.stage?.id != encounter.speciesId }?.let { s ->
                        Option(m, s.position ?: Int.MAX_VALUE, "${m.name} (${s.how})")
                    }
                }
            }
        val best = options.minByOrNull { it.key } ?: return null
        return NextMove(best.move, best.text)
    }

    private data class Candidate(val move: Move, val sources: List<MoveSource>, val score: Double)

    private fun list(words: List<String>): String = when (words.size) {
        0 -> ""
        1 -> words[0]
        else -> words.dropLast(1).joinToString(", ") + " and " + words.last()
    }
}
