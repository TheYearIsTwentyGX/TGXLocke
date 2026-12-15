package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.CompetitiveSet
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.Nature
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.SetRole
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.Stat

/** How good a nature is for a Pokémon, best first. */
enum class NatureGrade(val label: String) {
    GREAT("Great"), GOOD("Good"), NEUTRAL("Neutral"), POOR("Poor"), BAD("Bad");

    fun better(steps: Int = 1): NatureGrade = entries[(ordinal - steps).coerceIn(0, entries.lastIndex)]
}

/** Which attacking stat a Pokémon hits with. */
enum class AttackStyle { PHYSICAL, SPECIAL, MIXED }

/** How much Speed matters, from base Speed. */
enum class SpeedNeed { HIGH, SOME, LOW }

/**
 * What a fully evolved Pokémon leans on, which is what a nature is graded against.
 *
 * [style] compares the best attacks the species can learn in this game on each side (STAB
 * and accuracy included), scaled by Attack and Special Attack, rather than the two stats
 * alone. The side is the game's split ([com.twentygx.tgxlocke.domain.model.Mechanics.categoryOf]):
 * by type up to Gen 3, per move from Gen 4.
 */
data class StatProfile(
    val species: Species,
    val style: AttackStyle,
    val speed: SpeedNeed,
    val bestPhysical: Move?,
    val bestSpecial: Move?,
    /** True when Smogon's sets settled a [style] the moves left too close to call. */
    val styleFromSets: Boolean = false,
    /** Why the split matters for this species, when its STAB types sit on the side it doesn't use. */
    val splitNote: String? = null,
) {
    val mainStats: Set<Stat>
        get() = when (style) {
            AttackStyle.PHYSICAL -> setOf(Stat.ATK)
            AttackStyle.SPECIAL -> setOf(Stat.SPA)
            AttackStyle.MIXED -> setOf(Stat.ATK, Stat.SPA)
        }

    /** The attacking stat it doesn't use, if any. */
    val unusedStat: Stat?
        get() = when (style) {
            AttackStyle.PHYSICAL -> Stat.SPA
            AttackStyle.SPECIAL -> Stat.ATK
            AttackStyle.MIXED -> null
        }

    /** 2 for a stat it relies on, 1 for one that helps, 0 for one it can spare. */
    fun weight(stat: Stat): Int = when (stat) {
        in mainStats -> 2
        unusedStat -> 0
        Stat.SPE -> when (speed) {
            SpeedNeed.HIGH -> 2
            SpeedNeed.SOME -> 1
            SpeedNeed.LOW -> 0
        }
        else -> 1
    }
}

/** One nature graded against one final evolution. */
data class NatureVerdict(
    val nature: Nature,
    val against: Species,
    val grade: NatureGrade,
    /** One line: "Jolly lowers Special Attack, Alakazam's main stat". */
    val reason: String,
    /** Names of the Smogon ADV sets that use this nature. */
    val smogonSets: List<String> = emptyList(),
)

/** A nature graded for a Pokémon: one verdict per final evolution it can still reach. */
data class SpeciesNatureGrade(val nature: Nature, val branches: List<NatureVerdict>) {
    /** The best branch: the player can still choose it. */
    val best: NatureVerdict get() = branches.minBy { it.grade.ordinal }
    val grade: NatureGrade get() = best.grade
    val branched: Boolean get() = branches.size > 1
}

/**
 * Grades natures for a Pokémon against its line's final evolution, combining Smogon's ADV
 * sets (a strong signal, not the answer: they are competitive, not in-game) with a heuristic
 * from base stats and the moves the final evolution can learn in this game.
 */
object NatureGrades {
    /** Base Speed from which +Speed is worth a lot, and below which Speed is a stat to spare. */
    const val FAST = 80
    const val SLOW = 55

    /** Within this ratio of each other, the physical and special sides count as mixed. */
    const val MIXED_RATIO = 0.85

    /** Damaging moves that don't say how a Pokémon attacks: recharge, self-KO, charge-up, gimmicks. */
    internal val SKIPPED_EFFECTS = setOf(
        "recharge", "explosion", "razor_wind", "skull_bash", "sky_attack", "focus_punch", "dream_eater",
        "future_sight", "spit_up", "snore", "rollout", "fury_cutter", "rage", "false_swipe", "fake_out", "beat_up",
    )

    /**
     * The final evolutions [speciesId] can still reach in this game, in data order. Evolutions the
     * game can't perform (Espeon and Umbreon in FRLG) are not branches. A Pokémon that is already
     * fully evolved is its own final evolution.
     */
    fun finalEvolutions(data: GameData, speciesId: String): List<Species> {
        val start = data.species(speciesId) ?: return emptyList()
        val out = mutableListOf<Species>()
        val seen = mutableSetOf<String>()
        fun walk(s: Species) {
            if (!seen.add(s.id)) return
            val next = s.evolutions.filter { it.possible }.mapNotNull { data.species(it.to) }.distinctBy { it.id }
            if (next.isEmpty()) out += s else next.forEach(::walk)
        }
        walk(start)
        return out.distinctBy { it.id }
    }

    /** What [species] leans on, read as a final evolution. */
    fun profile(data: GameData, species: Species): StatProfile {
        val base = species.baseStats
        val learnable = data.learnsets[species.id].orEmpty()
            .filter { it.method != LearnMethod.EGG }
            .mapNotNull { data.move(it.moveId) }
            .distinctBy { it.id }
        val attacks = learnable.filter { movePower(it) > 0 && it.effect !in SKIPPED_EFFECTS }
        fun score(m: Move) = movePower(m) * (if (m.type in species.types) 1.5 else 1.0) * accuracy(m)
        val mechanics = data.game.mechanics
        val physical = attacks.filter { mechanics.isPhysical(it) }.maxByOrNull(::score)
        val special = attacks.filter { !mechanics.isPhysical(it) }.maxByOrNull(::score)
        val physPower = (physical?.let(::score) ?: 0.0) * (base?.atk ?: 0)
        val specPower = (special?.let(::score) ?: 0.0) * (base?.spa ?: 0)
        val heuristic = when {
            physPower == 0.0 && specPower == 0.0 -> if ((base?.atk ?: 0) >= (base?.spa ?: 0)) AttackStyle.PHYSICAL else AttackStyle.SPECIAL
            minOf(physPower, specPower) / maxOf(physPower, specPower) >= MIXED_RATIO -> AttackStyle.MIXED
            physPower > specPower -> AttackStyle.PHYSICAL
            else -> AttackStyle.SPECIAL
        }
        // Smogon's sets only settle a close call: in-game, the moves a Pokémon can actually
        // learn decide how it attacks (Venusaur's Swords Dance sets don't make it physical).
        val fromSets = if (heuristic == AttackStyle.MIXED) setStyle(sets(data, species)) else null
        val style = fromSets ?: heuristic
        val speedBase = base?.spe ?: 0
        val speed = when {
            speedBase >= FAST -> SpeedNeed.HIGH
            speedBase >= SLOW -> SpeedNeed.SOME
            else -> SpeedNeed.LOW
        }
        return StatProfile(
            species = species,
            style = style,
            speed = speed,
            bestPhysical = physical,
            bestSpecial = special,
            styleFromSets = fromSets != null,
            splitNote = splitNote(data, species, style, attacks, ::score),
        )
    }

    /** One nature against one final evolution. */
    fun grade(data: GameData, finalEvo: Species, nature: Nature): NatureVerdict =
        grade(profile(data, finalEvo), sets(data, finalEvo), nature)

    /** One nature for any Pokémon, graded against each final evolution it can reach. */
    fun forSpecies(data: GameData, speciesId: String, nature: Nature): SpeciesNatureGrade? {
        if (!data.game.mechanics.natures) return null
        val finals = finalEvolutions(data, speciesId).ifEmpty { return null }
        return SpeciesNatureGrade(nature, finals.map { grade(data, it, nature) })
    }

    /** All 25 natures for a Pokémon, best first (ties keep alphabetical order); none before Gen 3. */
    fun ranked(data: GameData, speciesId: String): List<SpeciesNatureGrade> {
        if (!data.game.mechanics.natures) return emptyList()
        val finals = finalEvolutions(data, speciesId).ifEmpty { return emptyList() }
        val graders = finals.map { f -> Triple(f, profile(data, f), sets(data, f)) }
        return Natures.all
            .map { n -> SpeciesNatureGrade(n, graders.map { (_, p, s) -> grade(p, s, n) }) }
            .sortedWith(compareBy({ it.grade.ordinal }, { it.branches.sumOf { v -> v.grade.ordinal } }, { it.nature.name }))
    }

    /**
     * Said under the grades when the game has no Smogon sets to weigh in (a ROM hack: its
     * Pokémon, moves and split differ from the sets'), so the grades are the heuristic alone.
     */
    fun noSetsNote(data: GameData): String? =
        if (data.competitiveSets.isEmpty() && data.game.isHack) "Graded from stats and the moves it learns in ${data.game.name}: Smogon has no sets for this hack." else null

    /** The Great natures for each final evolution [speciesId] can reach; none before Gen 3. */
    fun bestNatures(data: GameData, speciesId: String): List<Pair<Species, List<Nature>>> =
        if (!data.game.mechanics.natures) emptyList() else finalEvolutions(data, speciesId).map { f ->
            val p = profile(data, f)
            val s = sets(data, f)
            f to Natures.all.map { grade(p, s, it) }.filter { it.grade == NatureGrade.GREAT }
                .sortedByDescending { it.smogonSets.size }.map { it.nature }
        }

    // ---------------------------------------------------------------- internals

    /** Little Cup sets are for unevolved Pokémon at level 5, not the final form. */
    private fun sets(data: GameData, species: Species): List<CompetitiveSet> =
        data.competitiveSets[species.id].orEmpty().filter { it.format != "lc" }

    /** The style most of Smogon's attacking sets use, when a clear majority agrees. */
    private fun setStyle(sets: List<CompetitiveSet>): AttackStyle? {
        val roles = sets.map { it.role }.filter { it != SetRole.DEFENSIVE }
        if (roles.isEmpty()) return null
        val (top, count) = roles.groupingBy { it }.eachCount().maxBy { it.value }
        if (count * 2 <= roles.size) return null
        return when (top) {
            SetRole.PHYSICAL -> AttackStyle.PHYSICAL
            SetRole.SPECIAL -> AttackStyle.SPECIAL
            else -> AttackStyle.MIXED
        }
    }

    internal fun movePower(m: Move): Int {
        val power = if (m.id == "return") 102 else m.power ?: 0
        if (power <= 1) return 0
        return when (m.effect) {
            "double_hit", "twineedle" -> power * 2
            // A turn to charge without sun, or a Special Attack drop after each use.
            "solar_beam", "overheat" -> power * 3 / 4
            else -> power
        }
    }

    internal fun accuracy(m: Move): Double = m.accuracy?.takeIf { it in 1..100 }?.let { it / 100.0 } ?: 1.0

    /** Only where the split is by type: from Gen 4 a type has moves on both sides. */
    private fun splitNote(data: GameData, species: Species, style: AttackStyle, attacks: List<Move>, score: (Move) -> Double): String? {
        val mechanics = data.game.mechanics
        if (style == AttackStyle.MIXED || mechanics.categorySplit != com.twentygx.tgxlocke.domain.model.CategorySplit.BY_TYPE) return null
        val wantPhysical = style == AttackStyle.PHYSICAL
        val offSide = species.types.filter { com.twentygx.tgxlocke.domain.model.Mechanics.isPhysicalType(it) != wantPhysical }
        if (offSide.isEmpty()) return null
        val onSide = attacks.filter { mechanics.isPhysical(it) == wantPhysical }.sortedByDescending(score)
        val best = onSide.firstOrNull()?.let(score) ?: return null
        val types = onSide.filter { score(it) >= best * 0.7 }.map { it.type }.distinct().take(3)
        val side = if (wantPhysical) "physical" else "special"
        val off = if (wantPhysical) "special" else "physical"
        val verb = if (offSide.size > 1) "are" else "is"
        return "${list(offSide.map { it.label })} $verb $off in Gen ${mechanics.generation}, so ${species.name}'s $side attacks are ${list(types.map { it.label })} moves."
    }

    private fun list(words: List<String>): String = when (words.size) {
        0 -> ""
        1 -> words[0]
        else -> words.dropLast(1).joinToString(", ") + " and " + words.last()
    }

    private fun grade(p: StatProfile, sets: List<CompetitiveSet>, nature: Nature): NatureVerdict {
        val name = p.species.name
        if (nature.neutral) return NatureVerdict(nature, p.species, NatureGrade.NEUTRAL, "${nature.name} changes no stats")
        val up = nature.raises!!
        val down = nature.lowers!!
        val heuristic = heuristicGrade(p, up, down)
        val usedBy = sets.filter { nature.id in it.natures }
        val share = if (sets.isEmpty()) 0.0 else usedBy.size.toDouble() / sets.size
        val topShare = sets.flatMap { it.natures }.groupingBy { it }.eachCount().values.maxOrNull() ?: 0
        val major = usedBy.isNotEmpty() && (share >= 1.0 / 3 || usedBy.size == topShare)
        val grade = when {
            // Smogon's main pick lifts the heuristic two steps: Neutral to Great, Bad to Neutral.
            major -> heuristic.better(2)
            // A minority set lifts it a step, but not past Good on its own.
            usedBy.isNotEmpty() && heuristic.ordinal > NatureGrade.GOOD.ordinal -> heuristic.better()
            else -> heuristic
        }
        val why = reason(p, nature, up, down, heuristic)
        val reason = when {
            grade == heuristic -> why
            heuristic.ordinal >= NatureGrade.POOR.ordinal -> "$why, but Smogon's ${setLabel(usedBy.first())} set uses it"
            else -> "$why, and Smogon's ${setLabel(usedBy.first())} set uses it"
        }
        return NatureVerdict(nature, p.species, grade, reason, usedBy.map { it.name }.distinct())
    }

    private fun setLabel(set: CompetitiveSet): String = if (set.name.equals("Standard", ignoreCase = true)) "standard" else set.name

    private fun heuristicGrade(p: StatProfile, up: Stat, down: Stat): NatureGrade {
        val score = p.weight(up) - p.weight(down)
        var g = when {
            score >= 2 -> NatureGrade.GREAT
            score == 1 -> NatureGrade.GOOD
            score == 0 -> NatureGrade.NEUTRAL
            score == -1 -> NatureGrade.POOR
            else -> NatureGrade.BAD
        }
        // Lowering what it attacks with is bad, whatever the nature raises.
        if (p.style != AttackStyle.MIXED && down in p.mainStats) g = NatureGrade.BAD
        // Mixed attackers and fast Pokémon still lose something real.
        if ((p.style == AttackStyle.MIXED && down in p.mainStats) || (down == Stat.SPE && p.speed == SpeedNeed.HIGH)) {
            if (g.ordinal < NatureGrade.POOR.ordinal) g = NatureGrade.POOR
        }
        return g
    }

    private fun reason(p: StatProfile, n: Nature, up: Stat, down: Stat, g: NatureGrade): String {
        val name = p.species.name
        if (p.style != AttackStyle.MIXED && down in p.mainStats) return "${n.name} lowers ${down.label}, $name's main stat"
        if (down == Stat.SPE && p.speed == SpeedNeed.HIGH && g == NatureGrade.POOR) {
            return "${n.name} lowers Speed, which $name relies on at base ${p.species.baseStats?.spe}"
        }
        fun raised() = when {
            up in p.mainStats && p.style == AttackStyle.MIXED -> "${up.label}, one of $name's attacking stats"
            up in p.mainStats -> "${up.label}, $name's main stat"
            up == p.unusedStat -> "${up.label}, which $name doesn't use"
            up == Stat.SPE && p.speed == SpeedNeed.LOW -> "Speed, which matters little at base ${p.species.baseStats?.spe}"
            else -> up.label
        }
        fun lowered(subject: String) = when {
            down == p.unusedStat -> "${down.label}, which $subject doesn't use"
            down in p.mainStats -> "${down.label}, one of $name's attacking stats"
            down == Stat.SPE && p.speed == SpeedNeed.HIGH -> "Speed, which $name relies on"
            down == Stat.SPE && p.speed == SpeedNeed.LOW -> "Speed, which matters little at base ${p.species.baseStats?.spe}"
            else -> down.label
        }
        return if (g.ordinal <= NatureGrade.NEUTRAL.ordinal) {
            val subject = if (up in p.mainStats) "it" else name
            "${n.name} raises ${raised()}${if (raised().contains(',')) "," else ""} and lowers ${lowered(subject)}"
        } else {
            "${n.name} lowers ${lowered(name)}${if (lowered(name).contains(',')) "," else ""} and raises ${raised().replace("$name's", "its").replace(name, "it")}"
        }
    }
}
