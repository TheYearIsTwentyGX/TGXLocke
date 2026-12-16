package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Bipartite
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RouteWarning
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Run
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import com.twentygx.tgxlocke.domain.model.GameId
import kotlinx.coroutines.runBlocking
import org.junit.Test

class EncounterLockoutTest {
    /** The player's nuzlocke.app save, as imported. */
    private val imported: Run by lazy {
        val text = javaClass.getResourceAsStream("/nzsav/first-nuzlocke.nzsav")!!.readBytes().decodeToString()
        NzsavImport.import(text, data, "first", now = 0).run
    }

    /** The same run just before the Route 11 catch. */
    private val beforeRoute11: Run by lazy {
        imported.copy(encounters = imported.encounters - "route_11", team = imported.team - "route_11")
    }

    private fun slotName(run: Run): (String) -> String {
        val places = RouteBuilder.placesBySlotKey(RouteBuilder.build(run, data))
        return { EncounterLockout.slotName(it, places) }
    }

    private fun slot(run: Run, key: String) =
        RouteBuilder.build(run, data).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    @Test
    fun `the user's case - Sandshrew on Route 11 locks Route 9 out`() {
        val analysis = EncounterLockout.analyse(beforeRoute11, data)

        // Route 9 offers Rattata, Spearow and Sandshrew; Routes 1 and 4 claimed the first two.
        assertEquals("sandshrew", analysis.slot("route_9")!!.lastFamily)

        val cost = analysis.cost("route_11", "sandshrew", data)
        assertNotNull("Sandshrew on Route 11 should be costly", cost)
        assertEquals(1, cost!!.lost)
        assertEquals(listOf("route_9"), cost.emptied)
        // Drowzee is safe. The water Pokémon cost an encounter too (water-only places
        // outnumber water families) but empty no one place: the named warning wins the row.
        assertNull(analysis.cost("route_11", "drowzee", data))
        assertEquals(emptyList<String>(), analysis.cost("route_11", "tentacool", data)!!.emptied)

        assertEquals(
            "Catching Sandshrew here leaves Route 9 with no new encounters. Do Route 9 first.",
            EncounterLockout.warning(slot(beforeRoute11, "route_11"), analysis, data, slotName(beforeRoute11))!!.text,
        )
    }

    @Test
    fun `a place one row can empty keeps the full sentence on that row`() {
        // The user's Route 11 case: only Route 11 can empty Route 9, so nothing collapses.
        val analysis = EncounterLockout.analyse(beforeRoute11, data)
        // Route 10 and Victory Road could empty it too, but come after it: only Route 11 is met first.
        assertEquals(listOf("route_11", "route_10", "victory_road"), analysis.threatenedBy["route_9"])
        assertEquals(listOf("route_11"), analysis.threatsBefore("route_9"))
        assertFalse(analysis.crowded("route_9"))
        assertNull(EncounterLockout.warning(slot(beforeRoute11, "route_11"), analysis, data, slotName(beforeRoute11))!!.short)
        assertNull(EncounterLockout.crowdedNote(slot(beforeRoute11, "route_9"), analysis, data))
    }

    @Test
    fun `a place many rows can empty says it once, and each row gets a short marker`() {
        val ruby = runBlocking { gameDataRepository.load(GameId("ruby")) }
        val run = newRun(starter = ruby.starters.first(), game = ruby)
        val route = RouteBuilder.build(run, ruby)
        val analysis = EncounterLockout.analyse(run, ruby, route)
        val places = RouteBuilder.placesBySlotKey(route)
        val name: (String) -> String = { EncounterLockout.slotName(it, places) }
        val slotOf = { key: String -> route.filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key } }

        // Sootopolis City's only new family is Magikarp's: 23 places offer it, 21 of them before it.
        val threats = analysis.threatenedBy.getValue("sootopolis_city")
        assertEquals(23, threats.size)
        assertEquals("route_103", threats.first())
        assertTrue(analysis.crowded("sootopolis_city"))
        assertEquals(
            "Only Magikarp or Gyarados is new here. Magikarp's family is at 21 places before it: catch it at any of them and nothing here is new. Do this place first.",
            EncounterLockout.crowdedNote(slotOf("sootopolis_city"), analysis, ruby),
        )
        // Each of those rows: a short marker, still opening to the full sentence.
        val w = EncounterLockout.warning(slotOf("route_103"), analysis, ruby, name)!!
        assertEquals("Magikarp: empties Sootopolis City", w.short)
        assertEquals("Catching Magikarp here leaves Sootopolis City with no new encounters. Do Sootopolis City first.", w.text)
        // A row that could also empty an uncrowded place keeps the full sentence: the Safari Zone can empty Lavaridge Town too.
        assertNull(EncounterLockout.warning(slotOf("safari_zone"), analysis, ruby, name)!!.short)
        // Two rows are not a crowd: Rusturf Tunnel keeps the full warning on both.
        assertEquals(2, analysis.threatenedBy.getValue("rusturf_tunnel").size)
        assertNull(EncounterLockout.warning(slotOf("route_116"), analysis, ruby, name)!!.short)
    }

    @Test
    fun `once Route 9 is done, Sandshrew on Route 11 is safe`() {
        val done = EncounterEdits.log(beforeRoute11, "route_9", "sandshrew", EncounterStatus.CAPTURED, 5).ok()
        val analysis = EncounterLockout.analyse(done, data)
        // Sandshrew is now a dupe on Route 11, which leaves only the pool cost.
        assertEquals(
            RouteWarning("Costs a later encounter: Tentacool, Krabby or 2 more", poolOnly = true),
            EncounterLockout.warning(slot(done, "route_11"), analysis, data, slotName(done)),
        )
    }

    @Test
    fun `the save as it stands has Route 9 already empty`() {
        val analysis = EncounterLockout.analyse(imported, data)
        assertNull(analysis.slot("route_9"))
        val families = slot(imported, "route_9").candidates.map { data.familyOf(it.speciesId) }.toSet()
        assertEquals(setOf("rattata", "spearow", "sandshrew"), families)
    }

    @Test
    fun `losing a catch lowers the encounters still possible`() {
        val before = EncounterLockout.analyse(beforeRoute11, data)
        val after = EncounterLockout.analyse(imported, data)
        // Route 11 was one encounter and cost Route 9 another.
        assertEquals(before.maxEncounters - 2, after.maxEncounters)
    }

    @Test
    fun `a shiny does not claim its family, so it locks nothing out`() {
        val shinyRattata = EncounterEdits.setStatus(beforeRoute11, "route_1", EncounterStatus.SHINY, 5).ok()
        val analysis = EncounterLockout.analyse(shinyRattata, data)
        assertNull(analysis.slot("route_9")?.lastFamily)
        assertFalse(analysis.cost("route_11", "sandshrew", data)?.emptied.orEmpty().contains("route_9"))
    }

    @Test
    fun `a miss claims its family only when missed counts as a dupe`() {
        val missedSpearow = EncounterEdits.setStatus(beforeRoute11, "route_4", EncounterStatus.MISSED, 5).ok()
        assertNull(EncounterLockout.analyse(missedSpearow, data).slot("route_9")?.lastFamily)

        val strict = missedSpearow.copy(ruleset = missedSpearow.ruleset.copy(missedCountAsDupes = true))
        assertEquals("sandshrew", EncounterLockout.analyse(strict, data).slot("route_9")?.lastFamily)
    }

    @Test
    fun `with the dupes clause off nothing is costly`() {
        val off = beforeRoute11.copy(ruleset = beforeRoute11.ruleset.copy(dupes = DupesMode.OFF))
        val analysis = EncounterLockout.analyse(off, data)
        assertTrue(analysis.slots.isEmpty())
        assertEquals(analysis.openSlots, analysis.maxEncounters)
    }

    @Test
    fun `rods split into their own slots compete for Magikarp`() {
        val run = newRun().let { it.copy(ruleset = it.ruleset.copy(fishingPerRod = true)) }
        val analysis = EncounterLockout.analyse(run, data)
        // Every Old Rod spot offers only Magikarp. They already compete with each other,
        // so taking it at one of them costs nothing more...
        assertEquals("magikarp", analysis.slot("route_6#old_rod")!!.lastFamily)
        assertNull(analysis.cost("route_6#old_rod", "magikarp", data))
        // ...but taking it with a Super Rod, which has other options, does.
        val cost = analysis.cost("celadon_city#super_rod", "magikarp", data)!!
        assertTrue("route_11#old_rod" in cost.emptied)
        val text = EncounterLockout.speciesWarning(cost, slotName(run))
        assertTrue(text, text.startsWith("Leaves Pallet Town (Old Rod), Viridian City (Old Rod) and ") && text.endsWith(" more places with no new encounters"))
    }

    @Test
    fun `postgame places count once the Champion is beaten`() {
        val run = newRun()
        assertNull(EncounterLockout.analyse(run, data).slot("altering_cave"))
        val champion = RunEdits.beatBoss(run, "champion", 2)
        assertEquals("zubat", EncounterLockout.analyse(champion, data).slot("altering_cave")!!.lastFamily)
    }

    @Test
    fun `gated slots count as reachable later`() {
        // Cerulean City has only water Pokémon, behind Surf and the rods; it still counts.
        val run = newRun()
        val withCerulean = EncounterLockout.analyse(run, data)
        val without = EncounterLockout.analyse(run.copy(hiddenLocationIds = setOf("cerulean_city")), data)
        assertEquals(withCerulean.openSlots - 1, without.openSlots)
    }

    @Test
    fun `places that share their one family are told only one can have it`() {
        val analysis = EncounterLockout.analyse(beforeRoute11, data)
        val text = EncounterLockout.warning(slot(beforeRoute11, "safari_zone"), analysis, data, slotName(beforeRoute11))
        assertEquals(
            RouteWarning(
                "Catching Doduo here leaves Route 17 (Cycling Road) and Route 18 with no new encounters. Do one of them first.",
                poolOnly = false,
            ),
            text,
        )
    }

    private fun routeWarnings(run: Run): Map<String, RouteWarning> {
        val analysis = EncounterLockout.analyse(run, data)
        val name = slotName(run)
        return RouteBuilder.build(run, data).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }
            .filter { run.encounter(it.key)?.status == null }
            .mapNotNull { slot -> EncounterLockout.warning(slot, analysis, data, name)?.let { slot.key to it } }
            .toMap()
    }

    @Test
    fun `rows with only pool costs get the quieter warning`() {
        val pool = routeWarnings(beforeRoute11).filterValues { it.poolOnly }.mapValues { it.value.text }
        assertEquals(
            mapOf(
                "rock_tunnel" to "Costs a later encounter: Mankey",
                "celadon_city" to "Costs a later encounter: Slowpoke",
                "seafoam_islands" to "Costs a later encounter: Slowpoke, Krabby or Horsea",
                "cinnabar_island" to "Costs a later encounter: Tentacool, Krabby or 3 more",
                "power_plant" to "Costs a later encounter: Voltorb",
                "kindle_road" to "Costs a later encounter: Slowpoke, Tentacool or Krabby",
                "mt_ember" to "Costs a later encounter: Ponyta",
                "berry_forest" to "Costs a later encounter: Venonat, Drowzee or 3 more",
            ),
            pool,
        )
    }

    @Test
    fun `the named-place warnings are the rows that empty a place`() {
        val sandshrew = "Catching Sandshrew here leaves Route 9 with no new encounters. Do Route 9 first."
        assertEquals(
            mapOf(
                "route_11" to sandshrew,
                "route_10" to sandshrew,
                "safari_zone" to "Catching Doduo here leaves Route 17 (Cycling Road) and Route 18 with no new encounters. Do one of them first.",
                "pokemon_mansion" to "Catching Vulpix here leaves Route 7 with no new encounters. Do Route 7 first.",
                // Only the evolved form is found here; the warning names what is.
                "victory_road" to sandshrew.replace("Sandshrew here", "Sandslash here"),
            ),
            routeWarnings(beforeRoute11).filterValues { !it.poolOnly }.mapValues { it.value.text },
        )
        // The save as it stands: 12 of its 40 open slots warn, 2 of them by name.
        val saved = routeWarnings(imported)
        assertEquals(setOf("safari_zone", "pokemon_mansion"), saved.filterValues { !it.poolOnly }.keys)
        assertEquals(10, saved.count { it.value.poolOnly })
    }

    @Test
    fun `matching catches chains a single route check misses`() {
        // A can take 0 or 1, B can take 1 or 2, C only 2. Taking 1 at A leaves B and C
        // fighting over 2: no slot is emptied, yet an encounter is lost.
        val graph = Bipartite(listOf(intArrayOf(0, 1), intArrayOf(1, 2), intArrayOf(2)), 3)
        val base = graph.maxMatching()
        assertEquals(3, base.size)
        assertEquals(1, graph.maxWithout(base, 0, 1))
        assertEquals(2, graph.maxWithout(base, 0, 0))
        assertEquals(1, graph.maxWithout(base, 1, 2))
    }

    @Test
    fun `fast enough to run on every edit`() {
        val fresh = newRun()
        val freshRoute = RouteBuilder.build(fresh, data)
        val midRoute = RouteBuilder.build(beforeRoute11, data)
        repeat(20) {
            EncounterLockout.analyse(fresh, data, freshRoute)
            EncounterLockout.analyse(beforeRoute11, data, midRoute)
        }
        fun timeMs(run: Run, route: List<RouteEntry>): Double {
            val times = (1..15).map {
                val start = System.nanoTime()
                EncounterLockout.analyse(run, data, route)
                (System.nanoTime() - start) / 1e6
            }.sorted()
            return times[times.size / 2]
        }
        val freshMs = timeMs(fresh, freshRoute)
        val midMs = timeMs(beforeRoute11, midRoute)
        println("Lockout analysis: fresh run ${"%.2f".format(freshMs)} ms, mid-run ${"%.2f".format(midMs)} ms (median)")
        assertTrue("fresh run took $freshMs ms", freshMs < 50)
        assertTrue("mid-run took $midMs ms", midMs < 50)
    }
}
