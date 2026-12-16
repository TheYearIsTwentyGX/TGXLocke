package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.DupesClause
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Evolutions
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.Party
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.WildTables
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.WildEncounter
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class EncounterRulesTest {
    private fun slot(run: Run, placeId: String) =
        RouteBuilder.build(run, data).filterIsInstance<RouteEntry.Place>().first { it.id == placeId }.slots.first { it.key == placeId }

    @Test
    fun `a new run puts the starter on the team as received`() {
        val run = newRun(starter = "charmander")
        val starter = run.encounter(RouteBuilder.STARTER_KEY)!!
        assertEquals("charmander", starter.speciesId)
        assertEquals(EncounterStatus.RECEIVED, starter.status)
        assertEquals(listOf(RouteBuilder.STARTER_KEY), run.team)
        assertEquals("charmander", run.starter)
    }

    @Test
    fun `SOS and Island Scan tables count only when the ruleset opts in`() {
        val grass = WildEncounter("pikipek", EncounterMethod.LAND, 20, 2)
        val sos = WildEncounter("crabrawler", EncounterMethod("sos"), 100, 10)
        val scan = WildEncounter("charmander", EncounterMethod("island_scan"), 100, 10, conditions = listOf("daily:monday"))
        val radar = WildEncounter("bidoof", EncounterMethod.LAND, 100, 10, conditions = listOf("radar"))
        val off = Ruleset.Nuzlocke
        assertTrue(WildTables.counts(grass, off))
        assertFalse(WildTables.counts(sos, off))
        assertFalse(WildTables.counts(scan, off))
        val on = off.copy(sosAndIslandScan = true)
        assertTrue(WildTables.counts(sos, on))
        assertTrue(WildTables.counts(scan, on))
        // The two opt-ins are separate: SOS does not let the Poké Radar in.
        assertFalse(WildTables.counts(radar, on))
        assertTrue(WildTables.counts(radar, off.copy(radarAndDualSlot = true)))
        // Games without SOS or Island Scan tables don't offer the switch.
        assertFalse(WildTables.hasOptInMethods(data))
    }

    @Test
    fun `Hideaway tables count only when the ruleset opts in`() {
        val hideaway = WildEncounter("geodude", EncounterMethod("hideaway"), 10, 16, 63)
        val later = WildEncounter("onix", EncounterMethod("hideaway"), 10, 25, 63, conditions = listOf("story:strength"))
        val off = Ruleset.Nuzlocke
        assertFalse(off.hideaways)
        assertFalse(WildTables.counts(hideaway, off))
        assertFalse(WildTables.counts(later, off))
        val on = off.copy(hideaways = true)
        assertTrue(WildTables.counts(hideaway, on))
        assertTrue(WildTables.counts(later, on))
        // The other opt-ins don't let Hideaways in, and Hideaways don't let them in.
        assertFalse(WildTables.counts(hideaway, off.copy(sosAndIslandScan = true, radarAndDualSlot = true)))
        assertFalse(WildTables.counts(WildEncounter("crabrawler", EncounterMethod("sos"), 100, 10), on))
        assertEquals("Hideaway", EncounterMethod("hideaway").label)
        assertFalse(WildTables.hasHideaways(data))
    }

    @Test
    fun `dupes match the whole evolution family`() {
        val run = newRun(starter = "bulbasaur")
        assertTrue(DupesClause.isDupe("ivysaur", run, data))
        assertFalse(DupesClause.isDupe("pidgey", run, data))
        val withPidgey = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        assertTrue(DupesClause.isDupe("pidgeot", withPidgey, data))
    }

    @Test
    fun `families include babies`() {
        val run = EncounterEdits.log(newRun(), "viridian_forest", "pikachu", EncounterStatus.CAPTURED, 2).ok()
        assertTrue(DupesClause.isDupe("pichu", run, data))
    }

    @Test
    fun `dupes clause off claims nothing`() {
        assertFalse(DupesClause.isDupe("bulbasaur", newRun(Ruleset.Nuzlocke.copy(dupes = DupesMode.OFF)), data))
    }

    @Test
    fun `shiny clause exempts shinies from claiming a family`() {
        val run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.SHINY, 2).ok()
        assertFalse(DupesClause.isDupe("pidgey", run, data))
        val noClause = EncounterEdits.log(newRun(Ruleset.Nuzlocke.copy(shinyClause = false)), "route_1", "pidgey", EncounterStatus.SHINY, 2).ok()
        assertTrue(DupesClause.isDupe("pidgey", noClause, data))
    }

    @Test
    fun `missed encounters only claim a family when the rule says so`() {
        val run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.MISSED, 2).ok()
        assertFalse(DupesClause.isDupe("pidgey", run, data))
        val strict = EncounterEdits.log(newRun(Ruleset.Nuzlocke.copy(missedCountAsDupes = true)), "route_1", "pidgey", EncounterStatus.MISSED, 2).ok()
        assertTrue(DupesClause.isDupe("pidgey", strict, data))
    }

    @Test
    fun `a slot's own encounter is not a dupe of itself while editing it`() {
        val run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        assertFalse(EncounterOptions.candidates(slot(run, "route_1"), run, data).first { it.species.id == "pidgey" }.isDupe)
    }

    @Test
    fun `highlight keeps dupes in the picker, sorted last, and hide drops them`() {
        val run = EncounterEdits.log(newRun(), "route_1", "rattata", EncounterStatus.CAPTURED, 2).ok()
        val highlighted = EncounterOptions.candidates(slot(run, "route_2"), run, data)
        assertTrue(highlighted.last().isDupe)
        assertEquals("rattata", highlighted.last().species.id)

        val hidden = run.copy(ruleset = run.ruleset.copy(dupes = DupesMode.HIDE))
        assertTrue(EncounterOptions.candidates(slot(hidden, "route_2"), hidden, data).none { it.species.id == "rattata" })
    }

    @Test
    fun `odds after dupes renormalise what is left`() {
        // Route 1 is Pidgey 50 / Rattata 50; with Rattata's family claimed, Pidgey is the only first encounter.
        val run = EncounterEdits.log(newRun(), "route_2", "rattata", EncounterStatus.CAPTURED, 2).ok()
        val pidgey = EncounterOptions.candidates(slot(run, "route_1"), run, data).first { it.species.id == "pidgey" }
        assertEquals(100, pidgey.oddsAfterDupes[com.twentygx.tgxlocke.domain.model.EncounterTable(EncounterMethod.LAND)])
    }

    @Test
    fun `species behind a gate sort after reachable ones and say what they need`() {
        val run = newRun()
        val cands = EncounterOptions.candidates(slot(run, "route_4"), run, data)
        val krabby = cands.first { it.species.id == "krabby" }
        assertEquals(listOf(Requirement("item:good_rod"), Requirement("item:super_rod")), krabby.missing)
        assertTrue(cands.indexOf(krabby) > cands.indexOfFirst { it.species.id == "spearow" })

        val withRod = RunEdits.setObtained(run, "item:good_rod", true, 2)
        assertTrue(EncounterOptions.candidates(slot(withRod, "route_4"), withRod, data).first { it.species.id == "krabby" }.missing.isEmpty())
    }

    @Test
    fun `a species also found in an open method is not shown as gated`() {
        // Magikarp is on Route 4's Old Rod and also sold there; beating Brock opens the sale.
        val run = RunEdits.beatBoss(newRun(), "brock", 2)
        assertTrue(EncounterOptions.candidates(slot(run, "route_4"), run, data).first { it.species.id == "magikarp" }.missing.isEmpty())
    }

    @Test
    fun `badges come from beaten bosses, field moves from their HM and badge, flags from what they imply`() {
        var run = newRun()
        assertFalse(Gates.satisfied(Requirement("badge:boulder"), run, data))
        run = RunEdits.beatBoss(run, "brock", 2)
        assertTrue(Gates.satisfied(Requirement("badge:boulder"), run, data))

        val surf = Requirement("field_move:surf")
        assertFalse(Gates.satisfied(surf, run, data))
        run = RunEdits.setObtained(run, "item:hm03", true, 3).copy(victories = run.victories + ("koga" to com.twentygx.tgxlocke.domain.model.BossVictory("koga", emptyList())))
        assertTrue(Gates.satisfied(surf, run, data))

        val flagged = RunEdits.setObtained(newRun(), "flag:sevii_1_3", true, 2)
        assertTrue(Gates.satisfied(Requirement("badge:volcano"), flagged, data))
        assertFalse(Gates.satisfied(Requirement("teleporter:unknown"), flagged, data))
    }

    @Test
    fun `catches fill the team up to six, then go to the box`() {
        var run = newRun()
        listOf("route_1" to "pidgey", "route_22" to "mankey", "route_2" to "caterpie", "viridian_forest" to "pikachu",
            "route_3" to "jigglypuff", "mt_moon" to "zubat", "route_4" to "sandshrew").forEachIndexed { i, (key, sp) ->
            run = EncounterEdits.log(run, key, sp, EncounterStatus.CAPTURED, 10L + i).ok()
        }
        assertEquals(Party.MAX, run.team.size)
        assertEquals(setOf("mt_moon", "route_4"), Party.box(run).map { it.slotKey }.toSet())
        assertTrue(Party.addToTeam(run, "route_4").rejected().contains("full"))
    }

    @Test
    fun `swapping puts the box Pokemon in the team member's place`() {
        var run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        run = Party.removeFromTeam(run, "route_1")
        run = Party.swap(run, RouteBuilder.STARTER_KEY, "route_1").ok()
        assertEquals(listOf("route_1"), run.team)
    }

    @Test
    fun `unavailable statuses take a Pokemon off the team`() {
        var run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        assertTrue("route_1" in run.team)
        run = EncounterEdits.setStatus(run, "route_1", EncounterStatus.TRASH, 3).ok()
        assertFalse("route_1" in run.team)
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
        EncounterEdits.log(dead, RouteBuilder.STARTER_KEY, "charmander", EncounterStatus.CAPTURED, 6).rejected()

        val lenient = dead.copy(ruleset = dead.ruleset.copy(permadeath = false))
        EncounterEdits.setStatus(lenient, RouteBuilder.STARTER_KEY, EncounterStatus.CAPTURED, 6).ok()
    }

    @Test
    fun `logging a different species resets its details, the same species keeps them`() {
        var run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.CAPTURED, 2, metLevel = 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Sky", moves = listOf("gust")) }.ok()
        assertEquals("Sky", EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.SHINY, 4).ok().encounter("route_1")!!.nickname)
        val other = EncounterEdits.log(run, "route_1", "rattata", EncounterStatus.CAPTURED, 4).ok().encounter("route_1")!!
        assertEquals("", other.nickname)
        assertTrue(other.moves.isEmpty())
    }

    @Test
    fun `detail updates cannot change species or status`() {
        val run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        val e = EncounterEdits.update(run, "route_1", 3) { it.copy(speciesId = "mewtwo", status = EncounterStatus.DEAD, level = 9) }.ok()
            .encounter("route_1")!!
        assertEquals("pidgey", e.speciesId)
        assertEquals(EncounterStatus.CAPTURED, e.status)
        assertEquals(9, e.level)
    }

    @Test
    fun `split evolutions offer every branch and flag National Dex gates`() {
        val run = newRun()
        val options = Evolutions.options("poliwhirl", run, data)
        assertEquals(setOf("poliwrath", "politoed"), options.map { it.species.id }.toSet())
        assertTrue(options.first { it.species.id == "politoed" }.blockedByNationalDex)
        assertEquals("Trade holding King's Rock", options.first { it.species.id == "politoed" }.method)
        val postGame = RunEdits.setObtained(run, Evolutions.NATIONAL_DEX, true, 2)
        assertTrue(Evolutions.options("poliwhirl", postGame, data).none { it.blockedByNationalDex })
    }

    @Test
    fun `evolving changes the species in place`() {
        val run = EncounterEdits.evolve(newRun(), RouteBuilder.STARTER_KEY, "ivysaur", 3).ok()
        assertEquals("ivysaur", run.encounter(RouteBuilder.STARTER_KEY)!!.speciesId)
        assertEquals(listOf(RouteBuilder.STARTER_KEY), run.team)
    }

    @Test
    fun `changing the starter switches rival teams and the starter slot`() {
        val run = RunEdits.setStarter(newRun(starter = "bulbasaur"), "squirtle", data, 3).ok()
        assertEquals("squirtle", run.starter)
        assertEquals("squirtle", run.encounter(RouteBuilder.STARTER_KEY)!!.speciesId)
        assertEquals("bulbasaur", data.boss("rival_oaks_lab")!!.teamFor(run.starter).party.single().speciesId)
        RunEdits.setStarter(run, "pikachu", data, 4).rejected()
    }
}
