package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.AlternateTeams
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.BossVariant
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.TeamRule
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Bosses with several teams for one player, and the mini-boss group. */
class BossAlternatesTest {
    private fun load(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }
    private val rp by lazy { load("renegade_platinum") }
    private val rr by lazy { load("radical_red") }
    private val imperium by lazy { load("emerald_imperium") }
    private val rb by lazy { load("run_and_bun") }

    private fun team(vararg levels: Int, starter: String? = null) =
        BossVariant(playerStarter = starter, party = levels.map { BossPokemon("pidgey", it) })

    private fun boss(rule: TeamRule?, vararg teams: BossVariant, enforced: Int? = null) = Boss(
        id = "b", name = "B", group = BossGroup.ELITE_FOUR, locationId = "x", order = 10, variants = teams.toList(),
        enforcedLevelCap = enforced, alternates = rule?.let { AlternateTeams(it) },
    )

    private fun runOf(boss: Boss, pick: Int? = null) =
        newRun().copy(starter = "bulbasaur", teamPicks = pick?.let { mapOf(boss.id to it) } ?: emptyMap())

    // ---- the level cap over alternatives

    @Test
    fun `a random boss caps at its highest team whichever is picked`() {
        val b = boss(TeamRule.RANDOM, team(60, 62), team(64, 58), team(61))
        assertEquals(64, b.levelCap(runOf(b)))
        for (i in 0..2) assertEquals("picked $i", 64, b.levelCap(runOf(b, i)))
    }

    @Test
    fun `a rule known in advance lets the picked team narrow the cap, and an unpicked boss keeps the maximum`() {
        for (rule in listOf(TeamRule.DAY_OF_WEEK, TeamRule.PLAYER_CHOICE)) {
            val b = boss(rule, team(60, 62), team(64, 58), team(61))
            assertEquals(rule.id, 64, b.levelCap(runOf(b)))
            assertEquals(rule.id, 62, b.levelCap(runOf(b, 0)))
            assertEquals(rule.id, 61, b.levelCap(runOf(b, 2)))
        }
    }

    @Test
    fun `a pick outside the list is clamped, and the game's enforced cap beats every team`() {
        val b = boss(TeamRule.PLAYER_CHOICE, team(60), team(70))
        assertEquals(70, b.levelCap(runOf(b, 9)))
        val capped = boss(TeamRule.PLAYER_CHOICE, team(60), team(70), enforced = 55)
        assertEquals(55, capped.levelCap(runOf(capped, 0)))
    }

    @Test
    fun `alternates are only the variants that share the player's selector`() {
        val b = boss(TeamRule.RANDOM, team(10, starter = "bulbasaur"), team(12, starter = "bulbasaur"), team(20, starter = "squirtle"))
        assertEquals(2, b.teamsFor(runOf(b)).size)
        assertEquals(12, b.levelCap(runOf(b)))
        assertEquals(20, b.levelCap("squirtle"))
        val single = boss(null, team(10, starter = "bulbasaur"), team(20, starter = "squirtle"))
        assertEquals(1, single.teamsFor(runOf(single)).size)
    }

    @Test
    fun `the next level cap is the highest of the alternates`() {
        val b = boss(TeamRule.RANDOM, team(60), team(66), team(63))
        val run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING))
        assertEquals(66, LevelCaps.next(run, listOf(b))?.level)
        assertEquals(66, LevelCaps.next(run.copy(teamPicks = mapOf("b" to 0)), listOf(b))?.level)
        val known = boss(TeamRule.PLAYER_CHOICE, team(60), team(66), team(63))
        assertEquals(63, LevelCaps.next(run.copy(teamPicks = mapOf("b" to 2)), listOf(known))?.level)
    }

    // ---- picking a team

    @Test
    fun `teamFor follows the pick, and picking the first team clears it`() {
        val b = boss(TeamRule.RANDOM, team(60), team(66), team(63))
        val run = runOf(b)
        assertEquals(60, b.teamFor(run).party.first().level)
        val picked = RunEdits.pickTeam(run, b, 2, now = 5).ok()
        assertEquals(63, b.teamFor(picked).party.first().level)
        assertEquals(2, b.pickedTeam(picked))
        val back = RunEdits.pickTeam(picked, b, 0, now = 6).ok()
        assertTrue(back.teamPicks.isEmpty())
        assertNull(b.pickedTeam(back))
        assertTrue(RunEdits.pickTeam(run, b, 3, now = 5) is Edit.Rejected)
    }

    // ---- the real data

    @Test
    fun `Renegade Platinum's League and Radical Red's and Imperium's random teams load as alternates`() {
        val cynthia = rp.boss("cynthia")!!
        assertEquals(TeamRule.RANDOM, cynthia.alternates?.rule)
        assertEquals(4, cynthia.teamsFor(newRun(game = rp, starter = "turtwig")).size)
        for (id in listOf("aaron", "bertha", "flint", "lucian")) assertEquals(id, 4, rp.boss(id)!!.teamsFor(newRun(game = rp, starter = "turtwig")).size)
        for ((id, n) in listOf("pryce" to 3, "jasmine" to 3, "lorelei" to 2, "bruno" to 2, "agatha" to 2, "lance" to 2)) {
            val b = rr.boss(id)!!
            assertEquals(id, n, b.teamsFor(newRun(game = rr, starter = "bulbasaur")).size)
            assertTrue(id, b.notes.none { "first team" in it })
        }
        for (id in listOf("sidney", "phoebe", "glacia")) assertEquals(id, 2, imperium.boss(id)!!.teamsFor(newRun(game = imperium, starter = "treecko")).size)
        assertTrue(imperium.boss("cynthia")!!.alternates == null)
    }

    @Test
    fun `the alternates of one real boss are different teams`() {
        val teams = rp.boss("flint")!!.teamsFor(newRun(game = rp, starter = "turtwig"))
        assertEquals(4, teams.map { t -> t.party.map { it.speciesId } }.distinct().size)
    }

    // ---- mini-bosses

    @Test
    fun `Run & Bun files Chelle and Vito as mini-bosses, and they cap only under every boss`() {
        for (id in listOf("chelle_route_117", "vito_fallarbor", "vito_victory_road")) assertEquals(id, BossGroup.MINI_BOSS, rb.boss(id)!!.group)
        assertEquals(BossGroup.RIVAL, rb.boss("rival_route_103")!!.group)
        for (scope in LevelCapScope.entries) {
            assertEquals(scope.name, scope == LevelCapScope.EVERYTHING, scope.includes(BossGroup.MINI_BOSS))
        }
        val run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS_AND_RIVAL), starter = "treecko", game = rb)
        val before = LevelCaps.progression(rb).first { it.id == "chelle_route_117" }.order
        var cur = run
        var next = LevelCaps.next(cur, rb)
        while (next != null && next.boss.order <= before) {
            assertFalse(next.boss.id, next.boss.group == BossGroup.MINI_BOSS)
            cur = RunEdits.beatBoss(cur, next.boss.id, now = 2)
            next = LevelCaps.next(cur, rb)
        }
        val all = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "treecko", game = rb)
        assertTrue(LevelCaps.progression(rb).filter { all.ruleset.levelCaps.includes(it.group) }.any { it.id == "chelle_route_117" })
    }

    @Test
    fun `other optional side fights are mini-bosses too`() {
        assertEquals(BossGroup.MINI_BOSS, rp.boss("cheryl_eterna_forest")!!.group)
        assertEquals(BossGroup.MINI_BOSS, rp.boss("steven_oreburgh")!!.group)
        assertEquals(BossGroup.RIVAL, rp.boss("rival_route_201")!!.group)
        assertEquals(BossGroup.MINI_BOSS, load("crystal").boss("eusine")!!.group)
        assertEquals(BossGroup.MINI_BOSS, load("heartgold").boss("kimono_girls")!!.group)
        assertEquals(BossGroup.MINI_BOSS, load("black").boss("cynthia")!!.group)
        assertEquals("Mini-bosses", BossGroup.MINI_BOSS.label)
    }
}
