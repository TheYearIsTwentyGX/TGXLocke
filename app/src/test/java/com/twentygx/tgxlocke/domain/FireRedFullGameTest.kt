package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.NatureGrade
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.Pokedex
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SlotKind
import com.twentygx.tgxlocke.domain.logic.WhereToFind
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialType
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** The whole FireRed game, built from the real FireRed JSON: the same checks LeafGreen gets, plus what differs. */
class FireRedFullGameTest {
    private val d get() = frData
    private val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true, fishingPerRod = true)

    private fun run(ruleset: Ruleset = Ruleset.Nuzlocke, starter: String? = "bulbasaur"): Run = newRun(ruleset, starter, d)
    private fun route(run: Run) = RouteBuilder.build(run, d)
    private fun places(run: Run) = route(run).filterIsInstance<RouteEntry.Place>()
    private fun slot(run: Run, key: String) = places(run).flatMap { it.slots }.first { it.key == key }

    @Test
    fun `a FireRed run is a FireRed run`() {
        val run = run()
        assertEquals(fireRed, run.gameId)
        assertEquals("FireRed", d.game.name)
        assertEquals("LeafGreen", d.game.counterpartName)
        assertEquals(listOf("bulbasaur", "charmander", "squirtle"), d.starters)
        assertEquals("FireRed Nuzlocke", RunEdits.create("r", "", fireRed, Ruleset.Nuzlocke, null, d, 1).name)
    }

    @Test
    fun `every starter gets the full line, in timeline order, with every boss`() {
        for (starter in d.starters) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = run(ruleset, starter)
            val entries = route(run)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$starter: line out of order", orders.sorted(), orders)
            assertEquals(d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val keys = entries.filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }
            assertEquals("$starter: slot keys collide", keys.size, keys.toSet().size)
            assertTrue("$starter: ${keys.size} slots", keys.size > 60)
            // Every slot offers something the picker can show.
            places(run).flatMap { it.slots }.filter { it.kind != SlotKind.CUSTOM }.forEach { s ->
                assertTrue("$starter: ${s.key} is empty", EncounterOptions.candidates(s, run, d).isNotEmpty())
            }
        }
        val ids = route(run()).map { it.id }
        assertEquals(listOf("pallet_town", "boss:rival_oaks_lab", "route_1", "viridian_city"), ids.take(4))
        assertEquals("boss:champion_rematch", ids.filter { it.startsWith("boss:") }.last())
    }

    @Test
    fun `the line has the same places as LeafGreen's, with FireRed's own species`() {
        val lgPlaces = RouteBuilder.build(newRun(), data).filterIsInstance<RouteEntry.Place>().map { it.id }
        assertEquals(lgPlaces, places(run()).map { it.id })
        val fr = EncounterOptions.candidates(slot(run(), "route_4"), run(), d).map { it.species.id }.toSet()
        assertTrue("ekans" in fr)
        assertFalse("sandshrew" in fr)
        val lgRun = newRun()
        val lgSlot = RouteBuilder.build(lgRun, data).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == "route_4" }
        val lg = EncounterOptions.candidates(lgSlot, lgRun, data).map { it.species.id }.toSet()
        assertTrue("sandshrew" in lg && "ekans" !in lg)
    }

    @Test
    fun `rival and champion teams follow the player's starter`() {
        val counters = mapOf("bulbasaur" to "charmander", "charmander" to "squirtle", "squirtle" to "bulbasaur")
        val lines = mapOf(
            "bulbasaur" to setOf("bulbasaur", "ivysaur", "venusaur"),
            "charmander" to setOf("charmander", "charmeleon", "charizard"),
            "squirtle" to setOf("squirtle", "wartortle", "blastoise"),
        )
        for (starter in d.starters) {
            val run = run(starter = starter)
            val rivals = route(run).filterIsInstance<RouteEntry.BossStop>().map { it.boss }
                .filter { it.group == BossGroup.RIVAL || it.group == BossGroup.CHAMPION }
            assertEquals(9, rivals.size)
            rivals.forEach { boss ->
                val team = boss.teamFor(run.starter)
                assertEquals(boss.id, starter, team.playerStarter)
                assertTrue("${boss.id} vs $starter", team.party.any { it.speciesId in lines.getValue(counters.getValue(starter)) })
            }
        }
    }

    @Test
    fun `the starter is received and claims its family, and roamers stay off the line`() {
        for (starter in d.starters) {
            val run = run(starter = starter)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)!!.speciesId)
            assertTrue(com.twentygx.tgxlocke.domain.logic.DupesClause.isDupe(starter, run, d))
        }
        val roamers = d.specials.filter { it.type == SpecialType.ROAMER }
        assertEquals(setOf("entei", "suicune", "raikou"), roamers.flatMap { it.speciesOptions }.toSet())
        val keys = places(run(everything, "squirtle")).flatMap { p -> p.slots.map { it.key } }
        assertTrue(keys.none { it.contains("roamer") })
        // A wrong starter is refused with FireRed's name.
        val bad = RunEdits.setStarter(run(), "pikachu", d, 2)
        assertTrue((bad as com.twentygx.tgxlocke.domain.logic.Edit.Rejected).reason.contains("FireRed"))
    }

    @Test
    fun `trades, Game Corner prizes and statics are FireRed's`() {
        fun special(id: String) = d.specials.first { it.id == id }
        assertEquals("golduck", special("trade_lickitung").requestedSpecies)
        assertEquals("slowbro", data.specials.first { it.id == "trade_lickitung" }.requestedSpecies)
        assertEquals(listOf("nidoran_f"), special("trade_nidoran").speciesOptions)
        assertEquals(listOf("nidorina"), special("trade_nidorinoa").speciesOptions)
        val prizes = d.specials.filter { it.type == SpecialType.GAME_CORNER }.flatMap { it.speciesOptions }
        assertTrue("scyther" in prizes && "pinsir" !in prizes)
        assertEquals(9, d.specials.count { it.type == SpecialType.TRADE })
    }

    @Test
    fun `the Dex knows which game it is in`() {
        assertTrue(Pokedex.isAvailable(d, "ekans"))
        assertFalse(Pokedex.isAvailable(d, "sandshrew"))
        assertTrue(Pokedex.search(d, "", null, true).none { it.id == "sandshrew" })
        assertTrue(WhereToFind.of(d, "growlithe").wild.isNotEmpty())
        assertTrue(WhereToFind.of(data, "growlithe").wild.isEmpty())
        assertEquals("firered", d.species("ekans")!!.versionExclusive)
        assertEquals("LeafGreen", d.game.nameOf("leafgreen"))
        assertEquals("Sapphire", d.game.nameOf("sapphire"))
    }

    @Test
    fun `level caps walk FireRed's boss list`() {
        var run = run(Ruleset.Nuzlocke.copy(levelCaps = com.twentygx.tgxlocke.domain.model.LevelCapScope.EVERYTHING), "charmander")
        assertEquals("rival_oaks_lab" to 5, LevelCaps.next(run, d)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 2)
        assertEquals("brock" to 14, LevelCaps.next(run, d)!!.let { it.boss.id to it.level })
    }

    @Test
    fun `encounter lockout runs on FireRed's tables`() {
        var run = run()
        val fresh = EncounterLockout.analyse(run, d)
        assertTrue(fresh.openSlots > 50)
        assertTrue(fresh.maxEncounters in 1..fresh.openSlots)
        // Route 9 is Rattata, Spearow and Ekans in FireRed (Sandshrew in LeafGreen). Once Routes 1 and 3
        // have taken the first two, Ekans is all Route 9 has left.
        run = EncounterEdits.log(run, "route_1", "rattata", EncounterStatus.CAPTURED, 2).ok()
        run = EncounterEdits.log(run, "route_3", "spearow", EncounterStatus.CAPTURED, 3).ok()
        val analysis = EncounterLockout.analyse(run, d)
        assertEquals("ekans", analysis.slot("route_9")!!.lastFamily)
        // Catching Ekans on Route 11 would empty Route 9; Drowzee would not.
        val cost = analysis.cost("route_11", "ekans", d)
        assertNotNull(cost)
        assertTrue("route_9" in cost!!.emptied)
        assertTrue(analysis.cost("route_11", "drowzee", d) == null)
    }

    @Test
    fun `natures are graded on FireRed's data`() {
        val g = NatureGrades.forSpecies(d, "scyther", Natures.byName("adamant")!!)!!
        assertEquals(NatureGrade.GREAT, g.grade)
        assertTrue(NatureGrades.forSpecies(d, "scyther", Natures.byName("modest")!!)!!.grade.ordinal > g.grade.ordinal)
        // Deoxys is FireRed's Attack forme (Atk 180 = SpA 180): Modest is graded on those stats, not the Defense forme's 70.
        assertEquals(180, d.species("deoxys")!!.baseStats!!.atk)
        assertEquals(70, data.species("deoxys")!!.baseStats!!.atk)
        assertEquals(NatureGrade.GREAT, NatureGrades.forSpecies(d, "deoxys", Natures.byName("modest")!!)!!.grade)
        assertTrue(NatureGrades.bestNatures(d, "electabuzz").isNotEmpty())
    }

    @Test
    fun `movesets are checked against FireRed's learnsets`() {
        val scyther = d.species("scyther")!!
        val sets = Movesets.smogon(d, scyther)
        assertTrue(sets.isNotEmpty())
        val inGame = Movesets.inGame(d, scyther)
        assertTrue(inGame.moves.isNotEmpty() && inGame.moves.all { it.legal })
        // Deoxys's FireRed learnset is the Attack forme's.
        val deoxys = d.species("deoxys")!!
        assertTrue(Movesets.learnable(d, deoxys).any { it.id == "superpower" })
        assertFalse(Movesets.learnable(data, deoxys).any { it.id == "superpower" })
        // A species both games share gives the same set in both.
        val a = Movesets.smogon(d, d.species("alakazam")!!).map { it.name to it.moves.map { m -> m.move.id to m.legal } }
        val b = Movesets.smogon(data, data.species("alakazam")!!).map { it.name to it.moves.map { m -> m.move.id to m.legal } }
        assertEquals(b, a)
    }
}
