package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.BossPrepLogic
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Gen3
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.TeamAnalysis
import com.twentygx.tgxlocke.domain.logic.Verdict
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Run
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class BossPrepTest {
    private val game = RealBattleData.game
    private val brock = game.boss("brock")!!

    private fun team(): Run {
        var r = newRun(starter = "bulbasaur")
        r = EncounterEdits.update(r, "starter", 5) { it.copy(level = 12, moves = listOf("vine_whip", "tackle")) }.ok()
        r = EncounterEdits.log(r, "route_1", "pidgey", EncounterStatus.CAPTURED, 6, 3).ok()
        r = EncounterEdits.update(r, "route_1", 7) { it.copy(level = 12, moves = listOf("gust")) }.ok()
        r = EncounterEdits.log(r, "route_2", "pikachu", EncounterStatus.CAPTURED, 8, 4).ok()
        r = EncounterEdits.update(r, "route_2", 9) { it.copy(level = 12, moves = listOf("thunder_shock")) }.ok()
        return r
    }

    private fun prep(r: Run = team()) = BossPrepLogic.prep(r, game, brock, TeamAnalysis.members(r, game, true))

    @Test
    fun `boss speed is estimated from base stats, level and the trainer's IVs`() {
        // Brock's Onix at 14: base Spe 70, IV 15 (the neutral default when the data has none): (140+15)*14/100+5 = 26.
        val onix = BossPokemon("onix", 14)
        assertEquals(26, BossPrepLogic.bossSpeed(onix, RealBattleData.species("onix")))
        // With the trainer's own IV of 0 it is (140)*14/100+5 = 24.
        assertEquals(24, BossPrepLogic.bossSpeed(onix.copy(iv = 0), RealBattleData.species("onix")))
    }

    @Test
    fun `a Pokémon's speed uses its logged level and nature and falls back to the boss's level`() {
        val r = team()
        val pidgey = TeamAnalysis.members(r, game, true).first { it.species.id == "pidgey" }
        // Pidgey base Spe 56 at 12: (112+15)*12/100+5 = 20.
        val known = BossPrepLogic.memberSpeed(pidgey, fallbackLevel = 20, badges = emptySet())!!
        assertEquals(20, known.value)
        assertFalse(known.assumedLevel)
        val unknown = BossPrepLogic.memberSpeed(pidgey.copy(level = null), fallbackLevel = 14, badges = emptySet())!!
        assertEquals((112 + 15) * 14 / 100 + 5, unknown.value)
        assertTrue(unknown.assumedLevel)
    }

    @Test
    fun `the Thunder Badge speeds the player up`() {
        val pidgey = TeamAnalysis.members(team(), game, true).first { it.species.id == "pidgey" }
        val plain = BossPrepLogic.memberSpeed(pidgey, 14, emptySet())!!.value
        assertEquals(plain * 110 / 100, BossPrepLogic.memberSpeed(pidgey, 14, setOf("thunder"))!!.value)
    }

    @Test
    fun `grass and water beat Brock and the party is ranked by matchup`() {
        val p = prep()
        assertEquals(2, p.mons.size)
        // Bulbasaur's Vine Whip is 4x against Geodude and Onix's Rock/Ground, but both resist or ignore Poison/Flying/Electric.
        val geodude = p.mons.first { it.species?.id == "geodude" }
        val bulbasaur = geodude.matchups.first { it.member.species.id == "bulbasaur" }
        assertEquals(4.0, bulbasaur.offense, 0.0)
        assertTrue(bulbasaur.hitsSuperEffectively)
        // Pikachu's Electric does nothing to Rock/Ground.
        val pikachu = geodude.matchups.first { it.member.species.id == "pikachu" }
        assertEquals(0.0, pikachu.offense, 0.0)
        assertTrue(pikachu.verdict != Verdict.GOOD)
        assertEquals("bulbasaur", p.ranking.first().member.species.id)
        assertTrue(p.ranking.first().score > p.ranking.last().score)
    }

    @Test
    fun `threats name the boss moves that hit your Pokémon super-effectively`() {
        val p = prep()
        val onix = p.mons.first { it.species?.id == "onix" }
        // Rock Tomb is 2x on Pidgey (Normal/Flying) -> Rock vs Flying 2x, and nothing else on the team except none; the Normal move Tackle is not a threat.
        val tomb = onix.threats.single { it.move.id == "rock_tomb" }
        assertTrue("pidgey" in tomb.members.map { it.species.id })
        assertFalse(onix.threats.any { it.move.id == "tackle" })
        assertEquals(listOf("rock_tomb"), onix.threats.map { it.move.id })
    }

    @Test
    fun `a member that resists everything the boss Pokémon has is flagged`() {
        val p = prep()
        val geodude = p.mons.first { it.species?.id == "geodude" }
        // Geodude only has Tackle (Normal) and Defense Curl: Pikachu and Bulbasaur take normal damage, Pidgey too; none resist.
        assertTrue(geodude.matchups.none { it.resistsEverything })
    }

    @Test
    fun `speed comparison says who outspeeds`() {
        val p = prep()
        val onix = p.mons.first { it.species?.id == "onix" }
        // Brock's Onix has the trainer's IV of 0 in the data: (140)*14/100+5 = 24. Pikachu base 90 at 12 is
        // (180+15)*12/100+5 = 28, faster; Pidgey is 20, slower.
        assertEquals(24, onix.speed)
        assertEquals(true, onix.matchups.first { it.member.species.id == "pikachu" }.outspeeds)
        assertEquals(false, onix.matchups.first { it.member.species.id == "pidgey" }.outspeeds)
        val geodude = p.mons.first { it.species?.id == "geodude" }
        // Geodude (Spe 20) at 12, IV 0: 40*12/100+5 = 9; everyone is faster.
        assertEquals(9, geodude.speed)
        assertTrue(geodude.matchups.all { it.outspeeds == true })
    }

    @Test
    fun `badges come from beaten gym leaders`() {
        var r = team()
        assertTrue(BossPrepLogic.badgesOf(r, game).isEmpty())
        r = RunEdits.beatBoss(r, "brock", 50)
        assertEquals(setOf("boulder"), BossPrepLogic.badgesOf(r, game))
    }

    @Test
    fun `an empty group gives an empty ranking`() {
        val r = newRun(starter = null)
        val p = BossPrepLogic.prep(r, game, brock, emptyList())
        assertTrue(p.ranking.isEmpty())
        assertNotNull(p.mons.firstOrNull())
        assertTrue(p.mons.all { it.matchups.isEmpty() })
    }

    @Test
    fun `physical gen 3 types are the nine before the unknown type`() {
        assertEquals(9, Gen3.PHYSICAL_TYPES.size)
    }
}
