package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SlotKind
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class RouteBuilderTest {
    private fun places(run: com.twentygx.tgxlocke.domain.model.Run) =
        RouteBuilder.build(run, data).filterIsInstance<RouteEntry.Place>()

    private fun place(run: com.twentygx.tgxlocke.domain.model.Run, id: String) = places(run).first { it.id == id }

    @Test
    fun `starter slot sits at the starter location even though it has no wild encounters`() {
        val pallet = place(newRun(), "pallet-town")
        assertEquals(listOf(SlotKind.STARTER), pallet.slots.map { it.kind })
        assertEquals(RouteBuilder.STARTER_KEY, pallet.slots.single().key)
    }

    @Test
    fun `places with no slots are left out but their bosses stay on the line`() {
        val entries = RouteBuilder.build(newRun(), data)
        assertTrue(entries.none { it.id == "pewter-city" })
        assertTrue(entries.any { it is RouteEntry.BossStop && it.boss.id == "brock" })
    }

    @Test
    fun `bosses follow their location in progression order`() {
        val ids = RouteBuilder.build(newRun(), data).map { it.id }
        assertTrue(ids.indexOf("boss:rival-route-22") == ids.indexOf("route-22") + 1)
        assertTrue(ids.indexOf("boss:rival-cerulean") < ids.indexOf("boss:misty"))
        assertTrue(ids.indexOf("boss:brock") < ids.indexOf("route-3"))
    }

    @Test
    fun `sub-area groups merge into one encounter by default`() {
        val run = newRun()
        val ids = places(run).map { it.id }
        assertTrue("group:mt-moon" in ids)
        assertFalse("mt-moon-1f" in ids)
        val moon = place(run, "group:mt-moon")
        assertEquals(3, moon.locationIds.size)
    }

    @Test
    fun `sub-area groups split per area when the run says so`() {
        val run = RunEdits.setSubAreaMode(newRun(), "mt-moon", SubAreaMode.PER_AREA, 2)
        val ids = places(run).map { it.id }
        assertTrue(listOf("mt-moon-1f", "mt-moon-b1f", "mt-moon-b2f").all { it in ids })
        assertFalse("group:mt-moon" in ids)
        // The other group keeps the ruleset default.
        assertTrue("group:pokemon-tower" in ids)
    }

    @Test
    fun `gifts join the main encounter unless the gift rule separates them`() {
        val merged = place(newRun(), "route-4")
        assertEquals(1, merged.slots.size)
        assertTrue(merged.slots.single().candidates.any { it.method == EncounterMethod.GIFT })

        val split = place(newRun(Ruleset.Nuzlocke.copy(giftsSeparate = true)), "route-4")
        assertEquals(listOf(SlotKind.MAIN, SlotKind.GIFT), split.slots.map { it.kind })
        assertTrue(split.slots[0].candidates.none { it.method == EncounterMethod.GIFT })
    }

    @Test
    fun `a gift choice group is one slot`() {
        val moon = place(newRun(Ruleset.Nuzlocke.copy(giftsSeparate = true)), "group:mt-moon")
        val gifts = moon.slots.filter { it.kind == SlotKind.GIFT }
        assertEquals(1, gifts.size)
        assertEquals(setOf(138, 140), gifts.single().candidates.map { it.speciesId }.toSet())
    }

    @Test
    fun `trades only appear when trades count`() {
        assertTrue(place(newRun(), "route-2").slots.none { it.kind == SlotKind.TRADE })
        val withTrades = place(newRun(Ruleset.Nuzlocke.copy(tradesCount = true)), "route-2")
        assertEquals("route-2#trade-122", withTrades.slots.single { it.kind == SlotKind.TRADE }.key)
    }

    @Test
    fun `fishing per rod gives each rod its own slot`() {
        val merged = place(newRun(), "route-22")
        assertEquals(1, merged.slots.size)
        val split = place(newRun(Ruleset.Nuzlocke.copy(fishingPerRod = true)), "route-22")
        assertEquals(
            listOf("route-22", "route-22#old_rod", "route-22#good_rod", "route-22#super_rod"),
            split.slots.map { it.key },
        )
        assertTrue(split.slots[0].candidates.none { it.method.isRod })
    }

    @Test
    fun `hidden places leave the line`() {
        val run = newRun()
        val route1 = place(run, "route-1")
        val hidden = RunEdits.hidePlace(run, route1, 2)
        assertNull(places(hidden).firstOrNull { it.id == "route-1" })
        assertNotNull(places(RunEdits.unhideAll(hidden, 3)).firstOrNull { it.id == "route-1" })
    }

    @Test
    fun `custom places are inserted after their anchor, including after other custom places`() {
        var run = RunEdits.insertLocationAfter(newRun(), "route-1", "Secret garden", "custom-a", 2)
        run = RunEdits.insertLocationAfter(run, "custom-a", "Secret pond", "custom-b", 3)
        run = RunEdits.insertLocationAfter(run, null, "Before everything", "custom-c", 4)
        val ids = places(run).map { it.id }
        assertEquals("custom-c", ids.first())
        assertEquals(ids.indexOf("route-1") + 1, ids.indexOf("custom-a"))
        assertEquals(ids.indexOf("custom-a") + 1, ids.indexOf("custom-b"))
        assertEquals(SlotKind.CUSTOM, place(run, "custom-a").slots.single().kind)
    }

    @Test
    fun `deleting a custom place re-anchors places that followed it`() {
        var run = RunEdits.insertLocationAfter(newRun(), "route-1", "A", "custom-a", 2)
        run = RunEdits.insertLocationAfter(run, "custom-a", "B", "custom-b", 3)
        run = RunEdits.hidePlace(run, place(run, "custom-a"), 4)
        val ids = places(run).map { it.id }
        assertFalse("custom-a" in ids)
        assertEquals(ids.indexOf("route-1") + 1, ids.indexOf("custom-b"))
    }

    @Test
    fun `renamed places show their new name`() {
        val run = RunEdits.renameLocation(newRun(), "route-1", "The first route", 2)
        assertEquals("The first route", place(run, "route-1").name)
    }
}
