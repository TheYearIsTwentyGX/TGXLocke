package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.DupesClause
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.GateSummary
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SlotKind
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** The whole LeafGreen route line, built from the real JSON for every starter. */
class FullRouteTest {
    private val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true, fishingPerRod = true)

    private fun route(run: Run) = RouteBuilder.build(run, data)
    private fun places(run: Run) = route(run).filterIsInstance<RouteEntry.Place>()
    private fun slot(run: Run, key: String) = places(run).flatMap { it.slots }.first { it.key == key }
    private fun candidate(run: Run, key: String, species: String) =
        EncounterOptions.candidates(slot(run, key), run, data).first { it.species.id == species }

    /** Locations with something a run can log: a wild table, or a catchable special. */
    private fun loggable(ruleset: Ruleset): Set<String> {
        val specials = data.specials.filter {
            it.locationId != null && !it.uncatchable && !it.eventOnly && it.type != SpecialType.ROAMER &&
                (it.type != SpecialType.TRADE || ruleset.tradesCount)
        }.mapNotNull { it.locationId }
        return (data.locations.filter { l -> l.areas.any { it.wild.isNotEmpty() } }.map { it.id } + specials).toSet()
    }

    @Test
    fun `every starter gets the full line, in timeline order, with every boss`() {
        for (starter in data.starters) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter)
            val entries = route(run)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> data.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$starter: line out of order", orders.sorted(), orders)
            assertEquals(data.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val placeIds = entries.filterIsInstance<RouteEntry.Place>().map { it.id }
            assertEquals("$starter: places", loggable(ruleset), placeIds.toSet())
            assertEquals("$starter: a place twice", placeIds.size, placeIds.toSet().size)
            val keys = entries.filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }
            assertEquals("$starter: slot keys collide", keys.size, keys.toSet().size)
        }
    }

    @Test
    fun `the full line has the expected shape`() {
        val ids = route(newRun()).map { it.id }
        assertEquals(listOf("pallet_town", "boss:rival_oaks_lab", "route_1", "viridian_city", "route_22", "boss:rival_route_22_early"), ids.take(6))
        assertTrue(ids.indexOf("boss:champion") < ids.indexOf("boss:rocket_admin_warehouse_1"))
        assertEquals("boss:champion_rematch", ids.filter { it.startsWith("boss:") }.last())
        // Sevii 1–3 come between Blaine and the Viridian Gym; the late rival after them.
        assertTrue(ids.indexOf("boss:blaine") < ids.indexOf("kindle_road"))
        assertTrue(ids.indexOf("kindle_road") < ids.indexOf("boss:giovanni_viridian_gym"))
        // Town-only stops with nothing to catch are not on the line.
        assertFalse("pewter_city" in ids)
        assertFalse("lavender_town" in ids)
        assertFalse("birth_island" in ids)
    }

    @Test
    fun `rival and champion teams follow the player's starter`() {
        val counters = mapOf("bulbasaur" to "charmander", "charmander" to "squirtle", "squirtle" to "bulbasaur")
        val lines = mapOf(
            "bulbasaur" to setOf("bulbasaur", "ivysaur", "venusaur"),
            "charmander" to setOf("charmander", "charmeleon", "charizard"),
            "squirtle" to setOf("squirtle", "wartortle", "blastoise"),
        )
        for (starter in data.starters) {
            val run = newRun(starter = starter)
            val rivals = route(run).filterIsInstance<RouteEntry.BossStop>().map { it.boss }
                .filter { it.group == BossGroup.RIVAL || it.group == BossGroup.CHAMPION }
            assertEquals(9, rivals.size)
            rivals.forEach { boss ->
                val team = boss.teamFor(run.starter)
                assertEquals(boss.id, starter, team.playerStarter)
                val theirs = lines.getValue(counters.getValue(starter))
                assertTrue("${boss.id} vs $starter", team.party.any { it.speciesId in theirs })
            }
        }
    }

    @Test
    fun `level caps walk the real boss list`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "charmander")
        assertEquals("rival_oaks_lab" to 5, LevelCaps.next(run, data)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 2)
        // The optional early Route 22 rival never sets the cap.
        assertEquals("brock" to 14, LevelCaps.next(run, data)!!.let { it.boss.id to it.level })
        run = data.bosses.filterNot { it.postgame || it.rematch }.fold(run) { r, b -> RunEdits.beatBoss(r, b.id, 3) }
        val next = LevelCaps.next(run, data)
        assertNotNull(next)
        assertTrue(next!!.boss.postgame || next.boss.rematch)
    }

    @Test
    fun `per-area mode splits every multi-area location into its floors`() {
        val run = newRun(Ruleset.Nuzlocke.copy(subAreas = SubAreaMode.PER_AREA))
        val ids = places(run).map { it.id }.toSet()
        data.locations.filter { it.hasSubAreas }.forEach { loc ->
            assertFalse(loc.id, loc.id in ids)
            loc.areas.filter { it.wild.isNotEmpty() }.forEach { assertTrue(it.id, it.id in ids) }
        }
        assertEquals(listOf("mt_moon_1f", "mt_moon_b1f", "mt_moon_b2f"), places(run).filter { it.locationId == "mt_moon" }.map { it.id })
    }

    @Test
    fun `gates block what the player cannot reach yet, and open as they progress`() {
        var run = newRun(everything)
        // Rods.
        assertTrue(candidate(run, "vermilion_city#old_rod", "magikarp").missing.contains(Requirement.item("old_rod")))
        run = RunEdits.setObtained(run, "item:old_rod", true, 2)
        assertTrue(candidate(run, "vermilion_city#old_rod", "magikarp").missing.isEmpty())
        // Surf needs HM03 and the Soul Badge (Koga).
        val tentacool = { r: Run -> candidate(r, "route_19", "tentacool") }
        assertEquals(listOf(Requirement.fieldMove("surf")), tentacool(run).missing)
        run = RunEdits.setObtained(run, "item:hm03", true, 3)
        assertFalse(tentacool(run).missing.isEmpty())
        run = RunEdits.beatBoss(run, "koga", 4)
        assertTrue(tentacool(run).missing.isEmpty())
        // Pokémon Tower ghosts need the Silph Scope.
        assertTrue(candidate(run, "pokemon_tower", "gastly").missing.contains(Requirement.item("silph_scope")))
        // Seafoam's lower floors need Strength on top of Surf (an area gate).
        val seafoamSlot = slot(run, "seafoam_islands")
        val seel = EncounterOptions.candidates(seafoamSlot, run, data).first { it.species.id == "seel" }
        assertTrue("Seel is on B1F already", seel.missing.isEmpty())
        val b3fSurf = seafoamSlot.candidates.first { it.method == EncounterMethod.SURF }
        assertEquals(listOf(Requirement.fieldMove("strength")), Gates.missing(b3fSurf.requires, run, data))
        // Story flags imply what they need: the Rainbow Pass opens Sevii 4–7.
        run = RunEdits.setObtained(run, "flag:sevii_4_7", true, 5)
        assertTrue(Gates.satisfied(Requirement.flag("champion"), run, data))
    }

    @Test
    fun `a fully gated slot says its ways in, rods as one`() {
        var run = newRun()
        val pallet = slot(run, "pallet_town")
        assertEquals("Surf or a fishing rod", GateSummary.label(GateSummary.waysIn(pallet.candidates, run, data), data))
        run = RunEdits.setObtained(run, "item:old_rod", true, 2)
        assertTrue("Old Rod opens it", GateSummary.waysIn(slot(run, "pallet_town").candidates, run, data).isEmpty())
        // Per-area Seafoam B3F: its land table needs only the area's Strength gate, so the
        // Surf-and-Strength ways (surfing, fishing) are not worth saying.
        val split = newRun(Ruleset.Nuzlocke.copy(subAreas = SubAreaMode.PER_AREA))
        val b3f = slot(split, "seafoam_islands_b3f")
        val ways = GateSummary.waysIn(b3f.candidates, split, data)
        assertTrue(ways.all { Requirement.fieldMove("strength") in it })
        assertEquals("Strength", GateSummary.label(ways, data))
    }

    @Test
    fun `odds ignore species behind gates`() {
        val run = newRun(everything)
        val c = EncounterOptions.candidates(slot(run, "route_1"), run, data)
        assertEquals(100, c.sumOf { it.oddsAfterDupes[com.twentygx.tgxlocke.domain.model.EncounterTable(EncounterMethod.LAND)] ?: 0 })
    }

    @Test
    fun `the dupes clause matches whole families across the real data`() {
        var run = newRun(starter = "bulbasaur")
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        // Pidgeotto on Route 13+ and Pidgey on Route 2 are the same family.
        assertTrue(candidate(run, "route_2", "pidgey").isDupe)
        assertTrue(DupesClause.isDupe("pidgeot", run, data))
        // The starter's family counts as claimed once it is received.
        assertTrue(DupesClause.isDupe("venusaur", run, data))
        // Odds after dupes: Route 2 without Pidgey.
        val r2 = EncounterOptions.candidates(slot(run, "route_2"), run, data)
        val live = r2.filterNot { it.isDupe }.sumOf { it.oddsAfterDupes[com.twentygx.tgxlocke.domain.model.EncounterTable(EncounterMethod.LAND)] ?: 0 }
        assertTrue("odds sum to $live", live in 99..101)
        // Babies share their evolved family: Pikachu claims Pichu's line.
        run = EncounterEdits.log(run, "viridian_forest", "pikachu", EncounterStatus.CAPTURED, 3).ok()
        assertTrue(DupesClause.isDupe("raichu", run, data))
        assertTrue(DupesClause.isDupe("pichu", run, data))
        // Hide mode drops them from the picker.
        val hidden = run.copy(ruleset = run.ruleset.copy(dupes = DupesMode.HIDE))
        assertFalse(EncounterOptions.candidates(slot(hidden, "route_2"), hidden, data).any { it.species.id == "pidgey" })
    }

    @Test
    fun `every slot on the real line offers species the picker can show`() {
        for (starter in data.starters) {
            val run = newRun(everything, starter)
            places(run).flatMap { it.slots }.forEach { s ->
                if (s.kind == SlotKind.CUSTOM) return@forEach
                val c = EncounterOptions.candidates(s, run, data)
                assertTrue("${s.key} is empty", c.isNotEmpty())
            }
        }
    }
}
