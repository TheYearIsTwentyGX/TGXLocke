package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SlotKind
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialEncounter
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class RouteBuilderTest {
    private fun places(run: Run) = RouteBuilder.build(run, data).filterIsInstance<RouteEntry.Place>()
    private fun place(run: Run, id: String) = places(run).first { it.id == id }
    private fun ids(run: Run) = RouteBuilder.build(run, data).map { it.id }

    @Test
    fun `the starter is its own slot at Pallet Town, ahead of the town's water encounters`() {
        val pallet = place(newRun(), "pallet_town")
        assertEquals(listOf(SlotKind.STARTER, SlotKind.MAIN), pallet.slots.map { it.kind })
        assertEquals(RouteBuilder.STARTER_KEY, pallet.slots.first().key)
        assertEquals(listOf("bulbasaur", "charmander", "squirtle"), pallet.slots.first().candidates.map { it.speciesId })
    }

    @Test
    fun `places with nothing to log are left out but their bosses stay on the line`() {
        val ids = ids(newRun())
        assertFalse("pewter_city" in ids)
        assertTrue("boss:brock" in ids)
    }

    @Test
    fun `the timeline interleaves bosses by order, even after later locations`() {
        val ids = ids(newRun())
        assertEquals(ids.indexOf("pallet_town") + 1, ids.indexOf("boss:rival_oaks_lab"))
        assertTrue(ids.indexOf("boss:brock") < ids.indexOf("route_3"))
        assertTrue(ids.indexOf("boss:rival_cerulean") < ids.indexOf("boss:misty"))
        // Giovanni's gym is in Viridian City but he is fought near the end.
        assertTrue(ids.indexOf("boss:giovanni_viridian_gym") > ids.indexOf("pokemon_tower"))
    }

    @Test
    fun `locations with several areas are one encounter by default`() {
        val run = newRun()
        val moon = place(run, "mt_moon")
        assertEquals(listOf("mt_moon_1f", "mt_moon_b1f", "mt_moon_b2f"), moon.areaIds)
        assertTrue(moon.hasSubAreas)
        assertEquals(listOf("mt_moon"), moon.slots.map { it.key })
    }

    @Test
    fun `one location can be split per area while the rest keep the default`() {
        val run = RunEdits.setSubAreaMode(newRun(), "mt_moon", SubAreaMode.PER_AREA, 2)
        val ids = ids(run)
        assertTrue(listOf("mt_moon_1f", "mt_moon_b1f", "mt_moon_b2f").all { it in ids })
        assertFalse("mt_moon" in ids)
        assertTrue("pokemon_tower" in ids)
    }

    @Test
    fun `the ruleset default can split every location`() {
        val run = newRun(Ruleset.Nuzlocke.copy(subAreas = SubAreaMode.PER_AREA))
        assertTrue("pokemon_tower_3f" in ids(run))
        // ...and a per-location override can merge one back.
        val merged = RunEdits.setSubAreaMode(run, "pokemon_tower", SubAreaMode.ONE_ENCOUNTER, 2)
        assertTrue("pokemon_tower" in ids(merged))
        assertTrue(merged.subAreaOverrides.containsKey("pokemon_tower"))
    }

    @Test
    fun `gifts join the place's encounter unless the gift rule separates them`() {
        val merged = place(newRun(), "route_4")
        assertEquals(1, merged.slots.size)
        assertTrue(merged.slots.single().candidates.any { it.special?.id == "magikarp_salesman" })

        val split = place(newRun(Ruleset.Nuzlocke.copy(giftsSeparate = true)), "route_4")
        assertEquals(listOf("route_4", "special:magikarp_salesman"), split.slots.map { it.key })
        assertEquals("Gift", split.slots[1].label)
        assertTrue(split.slots[0].candidates.none { it.special != null })
    }

    @Test
    fun `trades only appear when trades count`() {
        assertTrue(place(newRun(), "route_2").slots.none { it.kind == SlotKind.SPECIAL })
        val withTrades = place(newRun(Ruleset.Nuzlocke.copy(tradesCount = true)), "route_2")
        assertEquals("special:trade_mr_mime", withTrades.slots.single { it.kind == SlotKind.SPECIAL }.key)
    }

    @Test
    fun `uncatchable statics never become slots`() {
        val tower = place(newRun(Ruleset.Nuzlocke.copy(staticsSeparate = true)), "pokemon_tower")
        assertTrue(tower.slots.flatMap { it.candidates }.none { it.special?.id == "marowak_ghost" })
    }

    @Test
    fun `specials sharing a choice group are one slot`() {
        fun fossil(id: String, species: String) =
            SpecialEncounter(id, SpecialType.FOSSIL, id, "mt_moon", null, listOf(species), 5, choiceGroup = "mt_moon_fossil")
        val slots = RouteBuilder.planSlots(
            "mt_moon", emptyList(), listOf(fossil("helix", "omanyte"), fossil("dome", "kabuto")),
            Ruleset.Nuzlocke.copy(giftsSeparate = true),
        )
        assertEquals(listOf("special:mt_moon_fossil"), slots.map { it.key })
        assertEquals(listOf("omanyte", "kabuto"), slots.single().candidates.map { it.speciesId })
    }

    @Test
    fun `fishing per rod gives each rod its own slot`() {
        assertEquals(1, place(newRun(), "route_4").slots.size)
        val split = place(newRun(Ruleset.Nuzlocke.copy(fishingPerRod = true)), "route_4")
        assertEquals(
            listOf("route_4", "route_4#old_rod", "route_4#good_rod", "route_4#super_rod"),
            split.slots.map { it.key },
        )
        assertTrue(split.slots[0].candidates.none { it.method?.isRod == true })
    }

    @Test
    fun `hidden places leave the line until unhidden`() {
        val run = newRun()
        val hidden = RunEdits.hidePlace(run, place(run, "route_1"), 2)
        assertNull(places(hidden).firstOrNull { it.id == "route_1" })
        assertNotNull(places(RunEdits.unhideAll(hidden, 3)).firstOrNull { it.id == "route_1" })
    }

    @Test
    fun `hiding one floor keeps the others`() {
        val run = RunEdits.setSubAreaMode(newRun(), "mt_moon", SubAreaMode.PER_AREA, 2)
        val hidden = RunEdits.hidePlace(run, place(run, "mt_moon_b1f"), 3)
        val ids = ids(hidden)
        assertFalse("mt_moon_b1f" in ids)
        assertTrue("mt_moon_1f" in ids && "mt_moon_b2f" in ids)
    }

    @Test
    fun `custom places are inserted after their anchor, including after other custom places`() {
        var run = RunEdits.insertLocationAfter(newRun(), "route_1", "Secret garden", "custom-a", 2)
        run = RunEdits.insertLocationAfter(run, "custom-a", "Secret pond", "custom-b", 3)
        run = RunEdits.insertLocationAfter(run, null, "Before everything", "custom-c", 4)
        val ids = ids(run)
        assertEquals("custom-c", ids.first())
        assertEquals(ids.indexOf("route_1") + 1, ids.indexOf("custom-a"))
        assertEquals(ids.indexOf("custom-a") + 1, ids.indexOf("custom-b"))
        assertEquals(SlotKind.CUSTOM, place(run, "custom-a").slots.single().kind)
    }

    @Test
    fun `a custom place anchored on a floor follows that floor's location`() {
        val run = RunEdits.insertLocationAfter(newRun(), "mt_moon_b1f", "Side cave", "custom-a", 2)
        val ids = ids(run)
        assertEquals(ids.indexOf("mt_moon") + 1, ids.indexOf("custom-a"))
    }

    @Test
    fun `deleting a custom place re-anchors places that followed it`() {
        var run = RunEdits.insertLocationAfter(newRun(), "route_1", "A", "custom-a", 2)
        run = RunEdits.insertLocationAfter(run, "custom-a", "B", "custom-b", 3)
        run = RunEdits.hidePlace(run, place(run, "custom-a"), 4)
        val ids = ids(run)
        assertFalse("custom-a" in ids)
        assertEquals(ids.indexOf("route_1") + 1, ids.indexOf("custom-b"))
    }

    @Test
    fun `renamed places show their new name`() {
        val run = RunEdits.renameLocation(newRun(), "route_1", "The first route", 2)
        assertEquals("The first route", place(run, "route_1").name)
    }
}
