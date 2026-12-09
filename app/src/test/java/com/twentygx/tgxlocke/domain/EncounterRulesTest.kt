package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.DupesClause
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Evolutions
import com.twentygx.tgxlocke.domain.logic.Party
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.StarterType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EncounterRulesTest {
    private fun slot(run: Run, placeId: String) =
        RouteBuilder.build(run, data).filterIsInstance<RouteEntry.Place>().first { it.id == placeId }.slots.first()

    @Test
    fun `new run puts the starter on the team as received`() {
        val run = newRun(starter = 4)
        val starter = run.encounter(RouteBuilder.STARTER_KEY)!!
        assertEquals(4, starter.speciesId)
        assertEquals(EncounterStatus.RECEIVED, starter.status)
        assertEquals(listOf(RouteBuilder.STARTER_KEY), run.team)
        assertEquals(StarterType.FIRE, run.starter)
    }

    @Test
    fun `dupes match the whole evolution line`() {
        // Bulbasaur starter claims the Bulbasaur line; Pidgey is free.
        val run = newRun(starter = 1)
        assertTrue(DupesClause.isDupe(2, run, data))
        assertFalse(DupesClause.isDupe(16, run, data))
        val withPidgey = EncounterEdits.log(run, "route-1", 16, EncounterStatus.CAPTURED, 2).ok()
        assertTrue(DupesClause.isDupe(18, withPidgey, data))
    }

    @Test
    fun `dupes clause off claims nothing`() {
        val run = newRun(Ruleset.Nuzlocke.copy(dupes = DupesMode.OFF), starter = 1)
        assertFalse(DupesClause.isDupe(1, run, data))
    }

    @Test
    fun `shiny clause exempts shinies from claiming a line`() {
        val run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.SHINY, 2).ok()
        assertFalse(DupesClause.isDupe(16, run, data))
        val noClause = EncounterEdits.log(newRun(Ruleset.Nuzlocke.copy(shinyClause = false)), "route-1", 16, EncounterStatus.SHINY, 2).ok()
        assertTrue(DupesClause.isDupe(16, noClause, data))
    }

    @Test
    fun `missed encounters only claim a line when the rule says so`() {
        val run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.MISSED, 2).ok()
        assertFalse(DupesClause.isDupe(16, run, data))
        val strict = EncounterEdits.log(newRun(Ruleset.Nuzlocke.copy(missedCountAsDupes = true)), "route-1", 16, EncounterStatus.MISSED, 2).ok()
        assertTrue(DupesClause.isDupe(16, strict, data))
    }

    @Test
    fun `a slot's own encounter does not make its species a dupe while editing it`() {
        val run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.CAPTURED, 2).ok()
        val pidgey = EncounterOptions.candidates(slot(run, "route-1"), run, data).first { it.species.id == 16 }
        assertFalse(pidgey.isDupe)
    }

    @Test
    fun `highlight keeps dupes in the picker, sorted last, and hide drops them`() {
        val run = EncounterEdits.log(newRun(), "route-1", 19, EncounterStatus.CAPTURED, 2).ok()
        val highlighted = EncounterOptions.candidates(slot(run, "route-22"), run, data)
        assertTrue(highlighted.last().isDupe)
        assertEquals(19, highlighted.last().species.id)

        val hidden = run.copy(ruleset = run.ruleset.copy(dupes = DupesMode.HIDE))
        assertTrue(EncounterOptions.candidates(slot(hidden, "route-22"), hidden, data).none { it.species.id == 19 })
    }

    @Test
    fun `odds after dupes renormalise the rates of what is left`() {
        // Route 1 is Pidgey 50 / Rattata 50; with Rattata claimed, Pidgey is the only first encounter.
        val run = EncounterEdits.log(newRun(), "route-22", 19, EncounterStatus.CAPTURED, 2).ok()
        val pidgey = EncounterOptions.candidates(slot(run, "route-1"), run, data).first { it.species.id == 16 }
        assertEquals(100, pidgey.oddsAfterDupes[EncounterMethod.GRASS])
    }

    @Test
    fun `species behind a missing requirement sort after reachable ones and say what they need`() {
        val run = newRun()
        val cands = EncounterOptions.candidates(slot(run, "route-22"), run, data)
        val magikarp = cands.first { it.species.id == 129 }
        assertEquals(listOf("old-rod"), magikarp.missing.map { it.id })
        assertTrue(cands.indexOf(magikarp) > cands.indexOfFirst { it.species.id == 21 })

        val withRod = RunEdits.setObtained(run, "old-rod", true, 2)
        assertTrue(EncounterOptions.candidates(slot(withRod, "route-22"), withRod, data).first { it.species.id == 129 }.missing.isEmpty())
    }

    @Test
    fun `catches fill the team up to six, then go to the box`() {
        var run = newRun()
        listOf("route-1", "route-22", "route-2", "viridian-forest", "route-3", "group:mt-moon", "route-4").forEachIndexed { i, key ->
            run = EncounterEdits.log(run, key, 16 + i, EncounterStatus.CAPTURED, 10L + i).ok()
        }
        assertEquals(Party.MAX, run.team.size)
        assertEquals(setOf("group:mt-moon", "route-4"), Party.box(run).map { it.slotKey }.toSet())
        assertTrue(Party.addToTeam(run, "route-4").rejected().contains("full"))
    }

    @Test
    fun `swapping puts the box Pokemon in the team member's place`() {
        var run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.CAPTURED, 2).ok()
        run = Party.removeFromTeam(run, "route-1")
        run = Party.swap(run, RouteBuilder.STARTER_KEY, "route-1").ok()
        assertEquals(listOf("route-1"), run.team)
    }

    @Test
    fun `unavailable statuses take a Pokemon off the team`() {
        var run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.CAPTURED, 2).ok()
        assertTrue("route-1" in run.team)
        run = EncounterEdits.setStatus(run, "route-1", EncounterStatus.TRASH, 3).ok()
        assertFalse("route-1" in run.team)
    }

    @Test
    fun `marking dead records the death and empties the team slot`() {
        val death = Death(DeathCause.BOSS, bossId = "brock", opponentName = "Brock", level = 12)
        val run = EncounterEdits.markDead(newRun(), RouteBuilder.STARTER_KEY, death, 5).ok()
        val e = run.encounter(RouteBuilder.STARTER_KEY)!!
        assertEquals(EncounterStatus.DEAD, e.status)
        assertEquals(5L, e.death!!.at)
        assertTrue(run.team.isEmpty())
        assertEquals(listOf(e), Party.graveyard(run))
    }

    @Test
    fun `permadeath locks a dead Pokemon`() {
        val dead = EncounterEdits.markDead(newRun(), RouteBuilder.STARTER_KEY, Death(DeathCause.WILD), 5).ok()
        EncounterEdits.setStatus(dead, RouteBuilder.STARTER_KEY, EncounterStatus.CAPTURED, 6).rejected()
        EncounterEdits.clear(dead, RouteBuilder.STARTER_KEY, 6).rejected()
        EncounterEdits.log(dead, RouteBuilder.STARTER_KEY, 4, EncounterStatus.CAPTURED, 6).rejected()

        val lenient = dead.copy(ruleset = dead.ruleset.copy(permadeath = false))
        EncounterEdits.setStatus(lenient, RouteBuilder.STARTER_KEY, EncounterStatus.CAPTURED, 6).ok()
    }

    @Test
    fun `logging a different species resets its details but keeping the species keeps them`() {
        var run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.CAPTURED, 2, metLevel = 3).ok()
        run = EncounterEdits.update(run, "route-1", 3) { it.copy(nickname = "Sky", moves = listOf("gust")) }.ok()
        val same = EncounterEdits.log(run, "route-1", 16, EncounterStatus.SHINY, 4).ok().encounter("route-1")!!
        assertEquals("Sky", same.nickname)
        val other = EncounterEdits.log(run, "route-1", 19, EncounterStatus.CAPTURED, 4).ok().encounter("route-1")!!
        assertEquals("", other.nickname)
        assertTrue(other.moves.isEmpty())
    }

    @Test
    fun `detail updates cannot change species or status`() {
        val run = EncounterEdits.log(newRun(), "route-1", 16, EncounterStatus.CAPTURED, 2).ok()
        val updated = EncounterEdits.update(run, "route-1", 3) { it.copy(speciesId = 150, status = EncounterStatus.DEAD, level = 9) }.ok()
        val e = updated.encounter("route-1")!!
        assertEquals(16, e.speciesId)
        assertEquals(EncounterStatus.CAPTURED, e.status)
        assertEquals(9, e.level)
    }

    @Test
    fun `split evolutions offer every branch and flag National Dex gates`() {
        val run = newRun()
        val options = Evolutions.options(61, run, data)
        assertEquals(setOf(62, 186), options.map { it.species.id }.toSet())
        assertTrue(options.first { it.species.id == 186 }.blockedByNationalDex)
        assertFalse(options.first { it.species.id == 62 }.blockedByNationalDex)
        val postGame = RunEdits.setObtained(run, Evolutions.NATIONAL_DEX, true, 2)
        assertTrue(Evolutions.options(61, postGame, data).none { it.blockedByNationalDex })
    }

    @Test
    fun `evolving changes the species in place`() {
        val run = EncounterEdits.evolve(newRun(), RouteBuilder.STARTER_KEY, 2, 3).ok()
        assertEquals(2, run.encounter(RouteBuilder.STARTER_KEY)!!.speciesId)
        assertEquals(listOf(RouteBuilder.STARTER_KEY), run.team)
    }

    @Test
    fun `changing the starter switches rival teams and the starter slot`() {
        val run = RunEdits.setStarter(newRun(starter = 1), 7, data, 3).ok()
        assertEquals(StarterType.WATER, run.starter)
        assertEquals(7, run.encounter(RouteBuilder.STARTER_KEY)!!.speciesId)
        val rival = data.boss("rival-lab")!!
        assertEquals(1, rival.teamFor(run.starter).pokemon.single().speciesId)
    }
}
