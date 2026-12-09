package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageBlock
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.Gen3
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.PokemonType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DamageCalcTest {
    private val game = RealBattleData.game
    private fun sp(id: String) = RealBattleData.species(id)
    private fun mv(id: String) = RealBattleData.move(id)
    private fun calc(input: DamageInput) = DamageCalc.calculate(input, game) as DamageOutcome.Calculated

    // --- stats -------------------------------------------------------------------------------

    @Test
    fun `stat formula matches well known level 100 Gen 3 stats`() {
        // Blissey (255 HP base), 31 IV, 252 EV: the famous 714.
        assertEquals(714, Gen3.hpStat(255, 31, 252, 100))
        // Tyranitar (134 Atk): 304 with no training, 367 with 252 EVs, 403 with 252 EVs and Adamant.
        assertEquals(304, Gen3.otherStat(134, 31, 0, 100, null, Stat.ATK))
        assertEquals(367, Gen3.otherStat(134, 31, 252, 100, null, Stat.ATK))
        assertEquals(403, Gen3.otherStat(134, 31, 252, 100, Natures.byName("adamant"), Stat.ATK))
        // Adamant lowers SpAtk (a base 95 gives 95*2+31+5=226 -> 203).
        assertEquals(203, Gen3.otherStat(95, 31, 0, 100, Natures.byName("adamant"), Stat.SPA))
    }

    @Test
    fun `a nature that raises and lowers nothing leaves stats alone`() {
        assertEquals(304, Gen3.otherStat(134, 31, 0, 100, Natures.byName("hardy"), Stat.ATK))
    }

    @Test
    fun `low level stats truncate like the game`() {
        // Level 5 Bulbasaur, 15 IVs: HP (90+15)*5/100+5+10 = 20, Atk (98+15)*5/100+5 = 10.
        assertEquals(20, Gen3.hpStat(45, 15, 0, 5))
        assertEquals(10, Gen3.otherStat(49, 15, 0, 5, null, Stat.ATK))
    }

    // --- damage, against Smogon's @smogon/calc Gen 3 test cases ---------------------------------

    @Test
    fun `Gengar Focus Punch against Chansey is 346 to 408`() {
        // Smogon calc, gen 3: 100 Atk Gengar (Mild) Focus Punch vs. 252 HP / 252+ Def Chansey: 346-408 (49.1 - 57.9%).
        val gengar = Combatant(sp("gengar"), 100, Spread(31, 100), Natures.byName("mild"))
        val chansey = Combatant(sp("chansey"), 100, Spread(31, 252), Natures.byName("bold"))
        val r = calc(DamageInput(gengar, chansey, mv("focus_punch")))
        assertEquals(346, r.min)
        assertEquals(408, r.max)
        assertEquals(704, r.defenderHp)
        assertEquals(49.1, Math.floor(r.minPercent * 10) / 10.0, 0.0)
        assertEquals(57.9, Math.floor(r.maxPercent * 10) / 10.0, 0.0)
        assertTrue(r.physical)
        assertFalse(r.stab)
        assertEquals(2.0, r.effectiveness, 0.0)
        assertEquals(2, r.hitsToKo)
    }

    @Test
    fun `Blastoise Surf against Cacturne is 88 to 104`() {
        // Smogon calc, gen 3: 252 SpAtk Blastoise Surf vs. 0 HP / 0 SpDef Cacturne: 88-104 (31.3 - 37%).
        val blastoise = Combatant(sp("blastoise"), 100, Spread(31, 252))
        val cacturne = Combatant(sp("cacturne"), 100, Spread(31, 0))
        val r = calc(DamageInput(blastoise, cacturne, mv("surf")))
        assertEquals(88, r.min)
        assertEquals(104, r.max)
        assertEquals(281, r.defenderHp)
        assertEquals(31.3, Math.floor(r.minPercent * 10) / 10.0, 0.0)
        assertEquals(37.0, Math.floor(r.maxPercent * 10) / 10.0, 0.0)
        assertFalse(r.physical)
        assertTrue(r.stab)
        assertEquals(0.5, r.effectiveness, 0.0)
        assertEquals(3, r.hitsToKo)
    }

    @Test
    fun `Water Absorb makes Surf do nothing`() {
        // Smogon calc, gen 3: the same Surf against a Water Absorb Cacturne does 0.
        val blastoise = Combatant(sp("blastoise"), 100, Spread(31, 252))
        val cacturne = Combatant(sp("cacturne"), 100, Spread(31, 0), ability = "water_absorb")
        val r = calc(DamageInput(blastoise, cacturne, mv("surf")))
        assertEquals(0, r.max)
        assertEquals(null, r.hitsToKo)
        assertEquals(0.0, r.koChance(1), 0.0)
    }

    // --- the rest of the formula, worked by hand from the decomp -------------------------------

    private val gengar = Combatant(sp("gengar"), 100, Spread(31, 100), Natures.byName("mild"))
    private val chansey = Combatant(sp("chansey"), 100, Spread(31, 252), Natures.byName("bold"))

    @Test
    fun `a critical hit doubles the damage before type effectiveness`() {
        // Base 204, x2 crit, x2 type = 816; the lowest roll is 816*85/100 = 693.
        val r = calc(DamageInput(gengar, chansey, mv("focus_punch"), critical = true))
        assertEquals(693, r.min)
        assertEquals(816, r.max)
    }

    @Test
    fun `burn halves physical damage before the flat plus two`() {
        // 202/2 = 101, +2 = 103, x2 type = 206; the lowest roll is 206*85/100 = 175.
        val r = calc(DamageInput(gengar, chansey, mv("focus_punch"), burned = true))
        assertEquals(175, r.min)
        assertEquals(206, r.max)
    }

    @Test
    fun `burn does not touch special moves`() {
        val plain = calc(DamageInput(gengar, chansey, mv("psychic")))
        val burned = calc(DamageInput(gengar, chansey, mv("psychic"), burned = true))
        assertEquals(plain.rolls, burned.rolls)
        assertFalse(burned.burned)
    }

    @Test
    fun `physical or special follows the type in Gen 3`() {
        assertTrue(Gen3.isPhysical(PokemonType.GHOST))
        assertTrue(Gen3.isPhysical(PokemonType.STEEL))
        assertFalse(Gen3.isPhysical(PokemonType.DARK))
        assertFalse(Gen3.isPhysical(PokemonType.ICE))
        // Bite is Dark, so it is special here and Gengar's Atk is irrelevant to it.
        assertFalse(calc(DamageInput(gengar, chansey, mv("bite"))).physical)
        // Shadow Ball is Ghost, so it is physical in Gen 3 (hits Defense).
        assertTrue(calc(DamageInput(gengar, chansey, mv("shadow_ball"))).physical)
    }

    @Test
    fun `immunity gives zero`() {
        val ghostOnNormal = calc(DamageInput(gengar, Combatant(sp("snorlax"), 100), mv("shadow_ball")))
        assertEquals(0, ghostOnNormal.max)
        val normalMove = calc(DamageInput(Combatant(sp("snorlax"), 100), gengar, mv("body_slam")))
        assertEquals(0, normalMove.max)
        assertEquals(0.0, normalMove.effectiveness, 0.0)
    }

    @Test
    fun `Boulder Badge raises the player's Attack by ten percent`() {
        val mine = Combatant(sp("geodude"), 50, Spread.Neutral, playerSide = true)
        val foe = Combatant(sp("rattata"), 50, Spread.Neutral)
        val without = calc(DamageInput(mine, foe, mv("tackle")))
        val with = calc(DamageInput(mine, foe, mv("tackle"), badges = setOf("boulder")))
        // Geodude Atk at 50: (160+15)*50/100+5 = 92; with the badge 92*110/100 = 101.
        assertEquals(92, without.attackStat)
        assertEquals(101, with.attackStat)
        assertTrue(with.max > without.max)
        assertEquals(listOf("Atk ×1.1 from your badges"), with.badgeNotes)
    }

    @Test
    fun `badges never help the other side`() {
        val boss = Combatant(sp("geodude"), 12, Spread.Neutral, playerSide = false)
        val foe = Combatant(sp("rattata"), 12, Spread.Neutral, playerSide = true)
        val r = calc(DamageInput(boss, foe, mv("tackle"), badges = setOf("boulder", "soul")))
        assertEquals(26, r.attackStat)
        // Rattata Def at 12 is (70+15)*12/100+5 = 15; Soul Badge on the player's side makes it 16.
        assertEquals(16, r.defenseStat)
    }

    @Test
    fun `status moves and variable power moves are refused with a reason`() {
        assertEquals(DamageOutcome.Blocked(DamageBlock.STATUS_MOVE), DamageCalc.calculate(DamageInput(gengar, chansey, mv("growl")), game))
        val variable = DamageCalc.calculate(DamageInput(gengar, chansey, mv("low_kick")), game)
        assertEquals(DamageOutcome.Blocked(DamageBlock.VARIABLE_POWER), variable)
        // With a power typed in it calculates.
        assertTrue(DamageCalc.calculate(DamageInput(gengar, chansey, mv("low_kick"), powerOverride = 60), game) is DamageOutcome.Calculated)
    }

    @Test
    fun `missing base stats are refused`() {
        val bare = sp("gengar").copy(baseStats = null)
        val r = DamageCalc.calculate(DamageInput(Combatant(bare, 50), chansey, mv("focus_punch")), game)
        assertEquals(DamageOutcome.Blocked(DamageBlock.NO_STATS), r)
    }

    @Test
    fun `a lowered current HP makes the KO more likely`() {
        val full = calc(DamageInput(gengar, chansey, mv("focus_punch")))
        val low = calc(DamageInput(gengar, chansey, mv("focus_punch"), defenderHp = 300))
        assertEquals(0.0, full.koChance(1), 0.0)
        assertEquals(1.0, low.koChance(1), 1e-12)
    }

    // --- KO odds ---------------------------------------------------------------------------------

    @Test
    fun `one hit KO chance counts the rolls that reach the HP`() {
        val rolls = (1..16).toList()
        assertEquals(1.0 / 16, DamageCalc.koChance(rolls, 16, 1), 1e-12)
        assertEquals(4.0 / 16, DamageCalc.koChance(rolls, 13, 1), 1e-12)
        assertEquals(0.0, DamageCalc.koChance(rolls, 17, 1), 0.0)
    }

    @Test
    fun `two hit KO chance sums over both rolls`() {
        val rolls = (1..16).toList()
        // Pairs with a+b >= 30: (14,16) (15,15) (15,16) (16,14) (16,15) (16,16) = 6 of 256.
        assertEquals(6.0 / 256, DamageCalc.koChance(rolls, 30, 2), 1e-12)
        assertEquals(1.0, DamageCalc.koChance(rolls, 2, 2), 1e-12)
        assertEquals(0.0, DamageCalc.koChance(rolls, 33, 2), 0.0)
    }

    @Test
    fun `a Smogon style 2HKO chance for the Gengar case`() {
        val r = calc(DamageInput(gengar, chansey, mv("focus_punch")))
        // 704 HP, rolls 346..408: two hits always total >= 692, and reach 704 on most pairs.
        val chance = r.koChance(2)
        assertTrue(chance in 0.5..1.0)
        assertEquals(0.0, r.koChance(1), 0.0)
        assertEquals(1.0, r.koChance(3), 0.0)
    }

    @Test
    fun `KO summaries read like a calculator's`() {
        val gengarVsChansey = calc(DamageInput(gengar, chansey, mv("focus_punch")))
        assertEquals("49.1%", DamageCalc.formatPercent(gengarVsChansey.minPercent))
        assertEquals("50%", DamageCalc.formatPercent(50.0))
        val low = calc(DamageInput(gengar, chansey, mv("focus_punch"), defenderHp = 300))
        assertEquals("Guaranteed OHKO", DamageCalc.koSummary(low))
        // Two hits of 346..408 always clear 704 HP at 352 or better: most pairs, not all.
        val summary = DamageCalc.koSummary(gengarVsChansey)
        assertTrue(summary, summary.endsWith("2HKO"))
        val none = calc(DamageInput(Combatant(sp("snorlax"), 100), gengar, mv("body_slam")))
        assertEquals("Does no damage", DamageCalc.koSummary(none))
    }
}
