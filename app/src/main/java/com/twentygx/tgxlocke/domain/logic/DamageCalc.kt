package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.BaseStats
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.Nature
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Species

/**
 * Gen 3 mechanics for the damage calculator and the speed estimates, ported from the
 * FireRed decomp (`CalculateBaseDamage` in `pokemon.c`, `Cmd_typecalc` and
 * `ApplyRandomDmgMultiplier` in `battle_script_commands.c`). All arithmetic is integer,
 * truncating at the same points the game does.
 */
object Gen3 {
    /** Gen 3 splits physical and special by the move's type, not the move. */
    val PHYSICAL_TYPES: Set<PokemonType> = setOf(
        PokemonType.NORMAL, PokemonType.FIGHTING, PokemonType.FLYING, PokemonType.POISON, PokemonType.GROUND,
        PokemonType.ROCK, PokemonType.BUG, PokemonType.GHOST, PokemonType.STEEL,
    )

    fun isPhysical(type: PokemonType): Boolean = type in PHYSICAL_TYPES

    /** The 16 damage rolls the game picks from, as percentages. */
    val ROLLS: IntRange = 85..100

    /** The battle stats a nature or a badge can touch. */
    enum class Stat(val short: String) { ATK("Atk"), DEF("Def"), SPA("SpA"), SPD("SpD"), SPE("Spe") }

    fun hpStat(base: Int, iv: Int, ev: Int, level: Int): Int = (2 * base + iv + ev / 4) * level / 100 + level + 10

    fun otherStat(base: Int, iv: Int, ev: Int, level: Int, nature: Nature?, stat: Stat): Int {
        val raw = (2 * base + iv + ev / 4) * level / 100 + 5
        return when {
            nature?.raises == stat.short && nature.lowers != stat.short -> raw * 110 / 100
            nature?.lowers == stat.short && nature.raises != stat.short -> raw * 90 / 100
            else -> raw
        }
    }

    /** Type effectiveness as the game applies it: one ×10 multiplier (0, 5, 10, 20) per defending type. */
    fun typeSteps(data: GameData, attack: PokemonType, defender: List<PokemonType>): List<Int> =
        defender.distinct().map { d -> Math.round((data.typeChart[attack]?.get(d) ?: 1.0) * 10).toInt() }

    /** The same, as one multiplier: 0, ¼, ½, 1, 2 or 4. */
    fun effectiveness(data: GameData, attack: PokemonType, defender: List<PokemonType>): Double =
        typeSteps(data, attack, defender).fold(1.0) { acc, step -> acc * step / 10.0 }

    /**
     * How the FRLG badges boost the player's side (`FLAG_BADGE01/03/05/07_GET`):
     * Boulder ×1.1 Attack, Thunder ×1.1 Speed, Soul ×1.1 Defense, Volcano ×1.1 Sp. Atk and Sp. Def.
     */
    fun badgeBoosted(stat: Stat, badges: Set<String>): Boolean = when (stat) {
        Stat.ATK -> "boulder" in badges
        Stat.SPE -> "thunder" in badges
        Stat.DEF -> "soul" in badges
        Stat.SPA, Stat.SPD -> "volcano" in badges
    }
}

/** What the player is assumed to have for stats the app cannot know: IVs and EVs. */
data class Spread(val iv: Int = 15, val ev: Int = 0) {
    init {
        require(iv in 0..31) { "IVs run 0 to 31" }
        require(ev in 0..255) { "EVs run 0 to 255" }
    }

    companion object {
        /** The default estimate: middle-of-the-road IVs and no training. */
        val Neutral = Spread(15, 0)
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
) {
    val base: BaseStats? get() = species.baseStats

    fun hp(): Int? = base?.let { Gen3.hpStat(it.hp, spread.iv, spread.ev, level) }

    /** A stat with nature, with the badge boost when it is the player's. EVs go to the stats given in [trained]. */
    fun stat(stat: Gen3.Stat, badges: Set<String> = emptySet(), trained: Boolean = false): Int? {
        val b = base ?: return null
        val baseValue = when (stat) {
            Gen3.Stat.ATK -> b.atk
            Gen3.Stat.DEF -> b.def
            Gen3.Stat.SPA -> b.spa
            Gen3.Stat.SPD -> b.spd
            Gen3.Stat.SPE -> b.spe
        }
        val value = Gen3.otherStat(baseValue, spread.iv, if (trained) spread.ev else 0, level, nature, stat)
        return if (playerSide && Gen3.badgeBoosted(stat, badges)) value * 110 / 100 else value
    }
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
        /** The 16 possible damage values, lowest first (85% to 100%). */
        val rolls: List<Int>,
        val defenderHp: Int,
        val physical: Boolean,
        val power: Int,
        val attackStat: Int,
        val defenseStat: Int,
        val stab: Boolean,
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

object DamageCalc {
    fun calculate(input: DamageInput, data: GameData): DamageOutcome {
        val attacker = input.attacker
        val defender = input.defender
        val move = input.move
        val type = move.type
        val rawPower = input.powerOverride ?: move.power
        if (move.category == MoveCategory.STATUS || rawPower == null || rawPower == 0) {
            return DamageOutcome.Blocked(DamageBlock.STATUS_MOVE)
        }
        if (rawPower == 1 && input.powerOverride == null) return DamageOutcome.Blocked(DamageBlock.VARIABLE_POWER)
        val maxHp = defender.hp() ?: return DamageOutcome.Blocked(DamageBlock.NO_STATS)
        val physical = Gen3.isPhysical(type)
        val (atkStat, defStat) = if (physical) Gen3.Stat.ATK to Gen3.Stat.DEF else Gen3.Stat.SPA to Gen3.Stat.SPD
        var attack = attacker.stat(atkStat, input.badges, trained = true) ?: return DamageOutcome.Blocked(DamageBlock.NO_STATS)
        var defense = defender.stat(defStat, input.badges, trained = true) ?: return DamageOutcome.Blocked(DamageBlock.NO_STATS)

        if (physical && (attacker.ability == "huge_power" || attacker.ability == "pure_power")) attack *= 2
        if (physical && attacker.ability == "hustle") attack = attack * 150 / 100
        if (!physical && defender.ability == "thick_fat" && (type == PokemonType.FIRE || type == PokemonType.ICE)) attack /= 2
        val power = rawPower

        val notes = buildList {
            if (attacker.playerSide && Gen3.badgeBoosted(atkStat, input.badges)) add("${atkStat.short} ×1.1 from your badges")
            if (defender.playerSide && Gen3.badgeBoosted(defStat, input.badges)) add("${defStat.short} ×1.1 from your badges")
        }

        // CalculateBaseDamage
        var damage = attack * power
        damage *= (2 * attacker.level / 5 + 2)
        damage /= defense
        damage /= 50
        if (physical && input.burned && attacker.ability != "guts") damage /= 2
        if (physical && damage == 0) damage = 1
        damage += 2
        if (input.critical) damage *= 2
        // Cmd_typecalc: STAB first, then each defending type in turn.
        val stab = type in attacker.species.types
        if (stab) damage = damage * 15 / 10
        val flatImmune = (type == PokemonType.GROUND && defender.ability == "levitate") ||
            (type == PokemonType.FIRE && defender.ability == "flash_fire") ||
            (type == PokemonType.WATER && defender.ability == "water_absorb") ||
            (type == PokemonType.ELECTRIC && defender.ability == "volt_absorb")
        val steps = if (flatImmune) listOf(0) else Gen3.typeSteps(data, type, defender.species.types)
        // The game only applies the table's non-neutral pairs, and an immunity beats every other type.
        if (0 in steps) damage = 0
        else for (step in steps.filter { it != 10 }) {
            damage = damage * step / 10
            if (damage == 0) damage = 1
        }
        val effectiveness = steps.fold(1.0) { acc, s -> acc * s / 10.0 }
        val rolls = Gen3.ROLLS.map { percent ->
            if (damage == 0) 0 else (damage * percent / 100).coerceAtLeast(1)
        }
        return DamageOutcome.Calculated(
            rolls = rolls,
            defenderHp = (input.defenderHp ?: maxHp).coerceIn(1, maxHp),
            physical = physical,
            power = power,
            attackStat = attack,
            defenseStat = defense,
            stab = stab,
            effectiveness = effectiveness,
            critical = input.critical,
            burned = input.burned && physical,
            badgeNotes = notes,
        )
    }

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
