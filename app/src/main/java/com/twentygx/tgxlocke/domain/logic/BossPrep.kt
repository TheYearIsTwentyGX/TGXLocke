package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species

/** A stat guess, with whether the level it rests on was a guess too. */
data class SpeedEstimate(val value: Int, val assumedLevel: Boolean)

enum class Verdict { GOOD, EVEN, RISKY }

/** One of the player's Pokémon against one boss Pokémon. */
data class Matchup(
    val member: Member,
    /** Best multiplier the member's attack types get against the boss Pokémon. */
    val offense: Double,
    /** Worst multiplier of the boss Pokémon's damaging moves against the member; null if it has none. */
    val worstIncoming: Double?,
    val speed: SpeedEstimate?,
    /** True: the member is faster; false: slower or tied; null if either speed is unknown. */
    val outspeeds: Boolean?,
) {
    val hitsSuperEffectively: Boolean get() = offense >= 2.0
    val resistsEverything: Boolean get() = worstIncoming != null && worstIncoming < 1.0
    val weakToSomething: Boolean get() = worstIncoming != null && worstIncoming >= 2.0

    /** Offence counts most, then not being hit hard, then speed. */
    val score: Int
        get() = (if (hitsSuperEffectively) 2 else if (offense < 1.0) -1 else 0) +
            (if (resistsEverything) 2 else if (weakToSomething) -2 else 0) +
            (if (outspeeds == true) 1 else 0)

    val verdict: Verdict get() = if (score >= 2) Verdict.GOOD else if (score <= -1) Verdict.RISKY else Verdict.EVEN
}

/** A boss move that hits some of the player's Pokémon super-effectively. */
data class Threat(val move: Move, val members: List<Member>)

data class BossMonPrep(
    val mon: BossPokemon,
    val species: Species?,
    val moves: List<Move>,
    val speed: Int?,
    /** Every Pokémon considered, best matchup first. */
    val matchups: List<Matchup>,
    val threats: List<Threat>,
)

/** A Pokémon's results across the whole boss party. */
data class MemberTotals(
    val member: Member,
    val goodAgainst: Int,
    val riskyAgainst: Int,
    val score: Int,
)

data class BossPrep(
    val boss: Boss,
    val mons: List<BossMonPrep>,
    /** Pokémon ranked by how they fare across the party, best first. */
    val ranking: List<MemberTotals>,
    val badges: Set<String>,
)

object BossPrepLogic {
    /** Badge ids the run has earned (a beaten gym leader awards its badge). */
    fun badgesOf(run: Run, data: GameData): Set<String> =
        data.badges.filter { it.bossId in run.victories }.map { it.id }.toSet()

    fun bossCombatant(mon: BossPokemon, species: Species, mechanics: Mechanics = DamageCalc.DEFAULT_MECHANICS): Combatant = Combatant(
        species = species,
        level = mon.level,
        spread = Spread(iv = (mon.iv ?: Spread.neutral(mechanics).iv).coerceIn(0, mechanics.maxIv), ev = 0),
        nature = Natures.byName(mon.nature).takeIf { mechanics.natures },
        ability = mon.ability.takeIf { mechanics.abilities },
        playerSide = false,
        mechanics = mechanics,
    )

    fun memberCombatant(member: Member, fallbackLevel: Int, mechanics: Mechanics = DamageCalc.DEFAULT_MECHANICS): Combatant = Combatant(
        species = member.species,
        level = member.level ?: fallbackLevel,
        spread = Spread.neutral(mechanics),
        nature = Natures.byName(member.nature).takeIf { mechanics.natures },
        ability = member.ability.takeIf { mechanics.abilities },
        playerSide = true,
        mechanics = mechanics,
    )

    fun bossSpeed(mon: BossPokemon, species: Species, mechanics: Mechanics = DamageCalc.DEFAULT_MECHANICS): Int? =
        bossCombatant(mon, species, mechanics).stat(Stat.SPE)

    /** Speed from base stats and level, with neutral IVs, no EVs and the Pokémon's nature; a speed badge counts. */
    fun memberSpeed(member: Member, fallbackLevel: Int, badges: Set<String>, mechanics: Mechanics = DamageCalc.DEFAULT_MECHANICS): SpeedEstimate? {
        val value = memberCombatant(member, fallbackLevel, mechanics).stat(Stat.SPE, badges) ?: return null
        return SpeedEstimate(value, assumedLevel = member.level == null)
    }

    fun prep(run: Run, data: GameData, boss: Boss, members: List<Member>): BossPrep {
        val badges = badgesOf(run, data)
        val party = boss.teamFor(run.starter, run.player).party
        val mons = party.map { mon -> prepMon(data, mon, members, badges) }
        val ranking = members.map { m ->
            val results = mons.mapNotNull { p -> p.matchups.firstOrNull { it.member.slotKey == m.slotKey } }
            MemberTotals(m, results.count { it.verdict == Verdict.GOOD }, results.count { it.verdict == Verdict.RISKY }, results.sumOf { it.score })
        }.sortedWith(compareByDescending<MemberTotals> { it.score }.thenBy { it.riskyAgainst })
        return BossPrep(boss, mons, ranking, badges)
    }

    private fun prepMon(data: GameData, mon: BossPokemon, members: List<Member>, badges: Set<String>): BossMonPrep {
        val species = data.species(mon.speciesId)
        val moves = mon.moveIds.mapNotNull(data::move)
        val damaging = moves.filter { it.category != MoveCategory.STATUS && (it.power ?: 0) > 0 }
        val speed = species?.let { bossSpeed(mon, it, data.game.mechanics) }
        val matchups = members.map { m ->
            val offense = species?.let { Matchups.bestOffense(data, m, it.types) } ?: 1.0
            val worst = damaging.maxOfOrNull { Matchups.incoming(data, it.type, m) }
            val mine = memberSpeed(m, mon.level, badges, data.game.mechanics)
            Matchup(m, offense, worst, mine, if (mine != null && speed != null) mine.value > speed else null)
        }.sortedWith(compareByDescending<Matchup> { it.score }.thenByDescending { it.offense })
        val threats = damaging.mapNotNull { move ->
            val hit = members.filter { Matchups.incoming(data, move.type, it) >= 2.0 }
            if (hit.isEmpty()) null else Threat(move, hit)
        }
        return BossMonPrep(mon, species, moves, speed, matchups, threats)
    }
}
