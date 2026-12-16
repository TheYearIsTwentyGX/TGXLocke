package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.BaseStats
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.VersionGroups
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.Nature
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Species

/**
 * Gen 3's mechanics, ported from the FireRed decomp (`CalculateBaseDamage` in `pokemon.c`,
 * `Cmd_typecalc` and `ApplyRandomDmgMultiplier` in `battle_script_commands.c`). Kept as the
 * named Gen 3 reference; the calculator itself reads the game's [Mechanics].
 */
object Gen3 {
    private val mechanics = Mechanics.forGeneration(3)

    /** Gen 3 splits physical and special by the move's type, not the move. */
    val PHYSICAL_TYPES: Set<PokemonType> = Mechanics.PHYSICAL_TYPES

    fun isPhysical(type: PokemonType): Boolean = Mechanics.isPhysicalType(type)

    /** The 16 damage rolls the game picks from, as percentages. */
    val ROLLS: IntRange = 85..100

    fun hpStat(base: Int, iv: Int, ev: Int, level: Int): Int = Stats.hp(mechanics, base, Spread(iv, ev), level)

    fun otherStat(base: Int, iv: Int, ev: Int, level: Int, nature: Nature?, stat: Stat): Int =
        Stats.other(mechanics, base, Spread(iv, ev), level, nature, stat)

    /** Type effectiveness as the game applies it: one ×10 multiplier (0, 5, 10, 20) per defending type. */
    fun typeSteps(data: GameData, attack: PokemonType, defender: List<PokemonType>): List<Int> =
        defender.distinct().map { d -> Math.round((data.typeChart[attack]?.get(d) ?: 1.0) * 10).toInt() }

    /** The same, as one multiplier: 0, ¼, ½, 1, 2 or 4. */
    fun effectiveness(data: GameData, attack: PokemonType, defender: List<PokemonType>): Double =
        typeSteps(data, attack, defender).fold(1.0) { acc, step -> acc * step / 10.0 }
}

/**
 * What the player is assumed to have for stats the app cannot know. In games with IVs and EVs
 * (Gen 3 on), [iv] is 0–31 and [ev] the EVs in the stat; in Gen 1–2, [iv] is the DV (0–15) and
 * [ev] the stat experience (0–65535).
 */
data class Spread(val iv: Int = 15, val ev: Int = 0) {
    init {
        require(iv in 0..31) { "IVs run 0 to 31" }
        require(ev in 0..65535) { "EVs run 0 to 255, stat experience 0 to 65535" }
    }

    companion object {
        /** The default estimate: middle-of-the-road IVs and no training. */
        val Neutral = Spread(15, 0)

        /** The neutral estimate for a game: 15 IVs, or a DV of 8, and no training. */
        fun neutral(m: Mechanics): Spread = if (m.statModel.usesDvs) Spread(8, 0) else Neutral
    }
}

/** One side of a fight. [playerSide] says whether the player's badge boosts apply. */
data class Combatant(
    val species: Species,
    val level: Int,
    val spread: Spread = Spread.Neutral,
    val nature: Nature? = null,
    val ability: String? = null,
    val playerSide: Boolean = false,
    /** The rules the stats are built with; [DamageCalc.calculate] sets the game's. */
    val mechanics: Mechanics = DamageCalc.DEFAULT_MECHANICS,
    /** The Tera Type when this Pokémon has Terastallized (Gen 9), else null. */
    val teraType: PokemonType? = null,
) {
    /** The types it defends with: its Tera Type alone once Terastallized. */
    val defendingTypes: List<PokemonType> get() = teraType?.let(::listOf) ?: species.types
    val base: BaseStats? get() = species.baseStats

    fun hp(): Int? = base?.let { Stats.hp(mechanics, it.hp, spread, level) }

    /** A stat with nature, with the badge boost when it is the player's. EVs go to the stats given in [trained]. */
    fun stat(stat: Stat, badges: Set<String> = emptySet(), trained: Boolean = false): Int? {
        val b = base ?: return null
        val value = Stats.other(mechanics, stat.of(b), if (trained) spread else spread.copy(ev = 0), level, nature, stat)
        return if (playerSide && badgeBoosted(stat, badges)) value * 110 / 100 else value
    }

    /** The game's badge for [stat] is among [badges] (Gen 1–3: ×1.1 on the player's side). */
    fun badgeBoosted(stat: Stat, badges: Set<String>): Boolean = mechanics.badgeBoosts[stat]?.let { it in badges } == true
}

data class DamageInput(
    val attacker: Combatant,
    val defender: Combatant,
    val move: Move,
    val badges: Set<String> = emptySet(),
    val critical: Boolean = false,
    /** A burned attacker deals half physical damage, unless it has Guts. */
    val burned: Boolean = false,
    /** For moves the data marks as variable power (`power` of 1), the base power to assume. */
    val powerOverride: Int? = null,
    /** Current HP of the defender; null means full. */
    val defenderHp: Int? = null,
)

/** Why a calculation could not be made, in words for the player. */
enum class DamageBlock(val text: String) {
    NO_STATS("Base stats are missing for one of the Pokémon."),
    STATUS_MOVE("This move does no direct damage."),
    VARIABLE_POWER("This move's power depends on the situation. Enter a base power to calculate it."),
}

sealed interface DamageOutcome {
    data class Blocked(val why: DamageBlock) : DamageOutcome

    data class Calculated(
        /** Every possible damage value, lowest first: 16 rolls (85% to 100%), or 39 in Gen 1–2 (217 to 255 of 255). */
        val rolls: List<Int>,
        val defenderHp: Int,
        val physical: Boolean,
        val power: Int,
        val attackStat: Int,
        val defenseStat: Int,
        val stab: Boolean,
        /** 1.0, 1.5, or 2.0 for a Terastallized Pokémon's own type. */
        val stabMultiplier: Double = if (stab) 1.5 else 1.0,
        val effectiveness: Double,
        val critical: Boolean,
        val burned: Boolean,
        val badgeNotes: List<String>,
    ) : DamageOutcome {
        val min: Int get() = rolls.first()
        val max: Int get() = rolls.last()
        val minPercent: Double get() = min * 100.0 / defenderHp
        val maxPercent: Double get() = max * 100.0 / defenderHp

        /** The fewest hits that can KO, or null if the move does nothing. */
        val hitsToKo: Int? get() = if (max <= 0) null else (defenderHp + max - 1) / max

        /** The chance that [hits] hits in a row, each at a random roll, take the defender down. */
        fun koChance(hits: Int): Double = DamageCalc.koChance(rolls, defenderHp, hits)
    }
}

/**
 * The damage formula of every generation, chosen by the game's [Mechanics.damageFormula]:
 * - Gen 1–2 (`pokered`/`pokecrystal`): crits double the level (Gen 1) or the damage (Gen 2) and
 *   ignore badge boosts; stats over 255 are quartered; rolls are 217–255 out of 255.
 * - Gen 3: the FireRed decomp's order (above).
 * - Gen 4: Platinum's order: burn in the base, +2, crit ×2, then the roll, STAB and each type.
 * - Gen 5 on: 4096-scale modifiers with round-half-down; crit ×2 in Gen 5, ×1.5 after; burn last.
 * Gen 1, 2, 4 and 5+ follow Smogon's damage calculator (`calc/src/mechanics`, MIT); see DamageFormulaTest.
 * All arithmetic is integer, truncating where the games do.
 */
object DamageCalc {
    /** Rules for a [Combatant] built without a game: FireRed and LeafGreen's. */
    val DEFAULT_MECHANICS: Mechanics = VersionGroups.byId("firered_leafgreen")!!.mechanics

    fun calculate(input: DamageInput, data: GameData): DamageOutcome {
        val m = data.game.mechanics
        val attacker = input.attacker.copy(mechanics = m)
        val defender = input.defender.copy(mechanics = m)
        val move = input.move
        val tera = attacker.teraType.takeIf { m.terastal }
        // Tera Blast takes the Tera Type of a Terastallized user.
        val type = if (tera != null && move.id == "tera_blast") tera else move.type
        val rawPower = input.powerOverride ?: move.power
        if (move.category == MoveCategory.STATUS || rawPower == null || rawPower == 0) {
            return DamageOutcome.Blocked(DamageBlock.STATUS_MOVE)
        }
        if (rawPower == 1 && input.powerOverride == null) return DamageOutcome.Blocked(DamageBlock.VARIABLE_POWER)
        val maxHp = defender.hp() ?: return DamageOutcome.Blocked(DamageBlock.NO_STATS)
        val physical = m.categoryOf(move) == MoveCategory.PHYSICAL
        val (atkStat, defStat) = if (physical) Stat.ATK to Stat.DEF else Stat.SPA to Stat.SPD
        // Gen 1–2 crits use the unmodified stats, so the badge boosts drop out.
        val oldCrit = input.critical && (m.damageFormula == DamageFormula.GEN1 || m.damageFormula == DamageFormula.GEN2)
        val badges = if (oldCrit) emptySet() else input.badges
        var attack = attacker.stat(atkStat, badges, trained = true) ?: return DamageOutcome.Blocked(DamageBlock.NO_STATS)
        var defense = defender.stat(defStat, badges, trained = true) ?: return DamageOutcome.Blocked(DamageBlock.NO_STATS)

        val attackerAbility = attacker.ability.takeIf { m.abilities }
        val defenderAbility = defender.ability.takeIf { m.abilities }
        val modern = m.damageFormula == DamageFormula.GEN5 || m.damageFormula == DamageFormula.GEN6_PLUS
        fun scale(value: Int, num: Int, den: Int) = if (modern) pokeRound(value * num.toDouble() / den) else value * num / den
        if (physical && (attackerAbility == "huge_power" || attackerAbility == "pure_power")) attack *= 2
        if (physical && attackerAbility == "hustle") attack = scale(attack, 3, 2)
        if (defenderAbility == "thick_fat" && (type == PokemonType.FIRE || type == PokemonType.ICE)) attack = scale(attack, 1, 2)
        val burned = input.burned && physical && attackerAbility != "guts"

        val notes = buildList {
            if (attacker.playerSide && attacker.badgeBoosted(atkStat, badges)) add("${m.statShort(atkStat)} ×1.1 from your badges")
            if (defender.playerSide && defender.badgeBoosted(defStat, badges)) add("${m.statShort(defStat)} ×1.1 from your badges")
        }

        val ownType = type in attacker.species.types
        val stab = ownType || type == tera
        // Terastallizing into one of its own types makes that type's STAB ×2 (8192/4096); any other STAB is ×1.5.
        val stabMod = when {
            tera != null && type == tera && ownType -> 8192
            stab -> 6144
            else -> 4096
        }
        val flatImmune = defenderAbility != null && (
            (type == PokemonType.GROUND && defenderAbility == "levitate") ||
                (type == PokemonType.FIRE && defenderAbility == "flash_fire") ||
                (type == PokemonType.WATER && defenderAbility == "water_absorb") ||
                (type == PokemonType.ELECTRIC && defenderAbility == "volt_absorb")
            )
        val steps = if (flatImmune) listOf(0) else Gen3.typeSteps(data, type, if (m.terastal) defender.defendingTypes else defender.species.types)
        val effectiveness = steps.fold(1.0) { acc, s -> acc * s / 10.0 }
        val level = attacker.level
        val rolls = when (m.damageFormula) {
            DamageFormula.GEN1, DamageFormula.GEN2 ->
                rollsGen12(m.damageFormula == DamageFormula.GEN1, level, rawPower, attack, defense, input.critical, burned && !input.critical, stab, steps)
            DamageFormula.GEN3 -> rollsGen3(physical, level, rawPower, attack, defense, input.critical, burned, stab, steps)
            DamageFormula.GEN4 -> rollsGen4(level, rawPower, attack, defense, input.critical, burned, stab, steps)
            DamageFormula.GEN5, DamageFormula.GEN6_PLUS ->
                rollsModern(level, rawPower, attack, defense, if (input.critical) m.critMultiplier else null, burned, stabMod, steps)
        }
        return DamageOutcome.Calculated(
            rolls = rolls,
            defenderHp = (input.defenderHp ?: maxHp).coerceIn(1, maxHp),
            physical = physical,
            power = rawPower,
            attackStat = attack,
            defenseStat = defense,
            stab = stab,
            stabMultiplier = stabMod / 4096.0,
            effectiveness = effectiveness,
            critical = input.critical,
            burned = input.burned && physical,
            badgeNotes = notes,
        )
    }

    /** Gen 3: `CalculateBaseDamage`, then `Cmd_typecalc`, then the 85–100% roll. */
    private fun rollsGen3(physical: Boolean, level: Int, power: Int, attack: Int, defense: Int, crit: Boolean, burned: Boolean, stab: Boolean, steps: List<Int>): List<Int> {
        var damage = attack * power
        damage *= (2 * level / 5 + 2)
        damage /= defense
        damage /= 50
        if (burned) damage /= 2
        if (physical && damage == 0) damage = 1
        damage += 2
        if (crit) damage *= 2
        // Cmd_typecalc: STAB first, then each defending type in turn.
        if (stab) damage = damage * 15 / 10
        // The game only applies the table's non-neutral pairs, and an immunity beats every other type.
        if (0 in steps) damage = 0
        else for (step in steps.filter { it != 10 }) {
            damage = damage * step / 10
            if (damage == 0) damage = 1
        }
        return Gen3.ROLLS.map { percent -> if (damage == 0) 0 else (damage * percent / 100).coerceAtLeast(1) }
    }

    /** Gen 1–2, as Smogon's `calculateRBYGSC`. [burned] already excludes crits, which ignore it. */
    private fun rollsGen12(gen1: Boolean, level: Int, power: Int, attack: Int, defense: Int, crit: Boolean, burned: Boolean, stab: Boolean, steps: List<Int>): List<Int> {
        if (0 in steps) return List(39) { 0 }
        var at = if (burned) attack / 2 else attack
        var df = defense
        val lv = if (gen1 && crit) level * 2 else level
        if (at > 255 || df > 255) {
            at = (at / 4) % 256
            df = (df / 4) % 256
        }
        var base = ((2 * lv / 5 + 2) * maxOf(1, at) * power / maxOf(1, df)) / 50
        if (!gen1 && crit) base *= 2
        base = minOf(997, base) + 2
        if (stab) base = base * 3 / 2
        if (gen1) {
            for (step in steps) base = base * step / 10
        } else {
            // Gen 2 applies the combined multiplier once; quarter and half steps divide exactly.
            val num = steps.fold(1) { acc, s -> acc * s }
            val den = steps.fold(1) { acc, _ -> acc * 10 }
            base = base * num / den
        }
        return (217..255).map { r ->
            when {
                !gen1 -> maxOf(1, base * r / 255)
                base == 1 -> 1
                else -> base * r / 255
            }
        }
    }

    /** Gen 4, as Smogon's `calculateDPP`: burn halves the base, then +2, crit ×2, the roll, STAB and each type. */
    private fun rollsGen4(level: Int, power: Int, attack: Int, defense: Int, crit: Boolean, burned: Boolean, stab: Boolean, steps: List<Int>): List<Int> {
        if (0 in steps) return List(16) { 0 }
        var base = (2 * level / 5 + 2) * power * attack / 50 / defense
        if (burned) base /= 2
        base += 2
        if (crit) base *= 2
        return (85..100).map { r ->
            var d = base * r / 100
            if (stab) d = d * 3 / 2
            for (step in steps) d = d * step / 10
            maxOf(1, d)
        }
    }

    /** Gen 5 on, as Smogon's `getBaseDamage` and `getFinalDamage`: 4096-scale modifiers, rounding half down. */
    private fun rollsModern(level: Int, power: Int, attack: Int, defense: Int, crit: Double?, burned: Boolean, stabMod: Int, steps: List<Int>): List<Int> {
        if (0 in steps) return List(16) { 0 }
        var base = (2 * level / 5 + 2) * power * attack / defense / 50 + 2
        if (crit != null) base = Math.floor(base * crit).toInt()
        val effectiveness = steps.fold(1.0) { acc, s -> acc * s / 10.0 }
        return (0..15).map { i ->
            val rolled = base * (85 + i) / 100
            val withStab = rolled * stabMod / 4096.0
            var d = Math.floor(pokeRound(withStab) * effectiveness).toInt()
            if (burned) d /= 2
            maxOf(1, d)
        }
    }

    /** The games' rounding for 4096-scale modifiers: halves round down. */
    fun pokeRound(x: Double): Int = if (x % 1 > 0.5) Math.ceil(x).toInt() else Math.floor(x).toInt()

    /** Chance that [hits] consecutive hits, each a uniformly random roll from [rolls], total at least [hp]. */
    fun koChance(rolls: List<Int>, hp: Int, hits: Int): Double {
        if (hits < 1 || rolls.isEmpty()) return 0.0
        if (rolls.last() <= 0) return 0.0
        // Distribution of the running total; capped at hp so the map stays small.
        var dist: Map<Int, Double> = mapOf(0 to 1.0)
        repeat(hits) {
            val next = HashMap<Int, Double>()
            val p = 1.0 / rolls.size
            for ((sum, prob) in dist) for (r in rolls) {
                val total = minOf(sum + r, hp)
                next[total] = (next[total] ?: 0.0) + prob * p
            }
            dist = next
        }
        return dist[hp] ?: 0.0
    }

    /** The KO line for a result: "Guaranteed 2HKO", "62.5% chance to OHKO", "Does no damage". */
    fun koSummary(r: DamageOutcome.Calculated): String {
        val n = r.hitsToKo ?: return "Does no damage"
        if (n > 5) return "Takes $n or more hits"
        val name = if (n == 1) "OHKO" else "${n}HKO"
        val chance = r.koChance(n)
        return if (chance >= 0.9999) "Guaranteed $name" else "${formatPercent(chance * 100)} chance to $name"
    }

    /** One decimal, rounded down the way damage calculators print it, without a trailing ".0" on whole numbers. */
    fun formatPercent(value: Double): String {
        val floored = Math.floor(value * 10 + 1e-9) / 10
        return if (floored == Math.floor(floored)) "${floored.toInt()}%" else "$floored%"
    }
}
