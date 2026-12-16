package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertTrue
import org.junit.Test

/** The notes the game files carry survive decoding and reach the place screen's logic. */
class DataNotesTest {
    private fun load(id: String): GameData = runBlocking { gameDataRepository.load(GameId(id)) }

    private fun tableNotes(d: GameData, location: String) =
        LocationReference.tables(d.location(location)!!, null, d).flatMap { a -> a.methods.flatMap { it.notes } }

    @Test fun redSafariZoneKeepsItsCatchOnlyRules() {
        val red = load("red")
        assertTrue(tableNotes(red, "safari_zone").any { "no battling" in it })
    }

    @Test fun redSpecialEncountersKeepTheirNotes() {
        assertTrue(load("red").specials.any { it.id == "starter" && !it.notes.isNullOrBlank() })
    }

    @Test fun heartGoldSafariZoneKeepsTheBlockCaveat() {
        val hg = load("heartgold")
        val areaNotes = hg.location("safari_zone")!!.areas.flatMap { it.notes }
        assertTrue(areaNotes.any { "Placing objects" in it })
        assertTrue(hg.bosses.any { it.notes.any { n -> "multi battle" in n } })
    }

    @Test fun renegadePlatinumKeepsBossAndSpecialNotes() {
        val rp = load("renegade_platinum")
        assertTrue(rp.bosses.any { it.alternates?.note.orEmpty().contains("one of four teams") })
        assertTrue(rp.specials.any { !it.notes.isNullOrBlank() })
    }

    private fun approximate(d: GameData, location: String) =
        LocationReference.tables(d.location(location)!!, null, d).flatMap { a -> a.methods.filter { it.approximate } }

    @Test fun renegadePlatinumMarksItsRadarTableApproximate() {
        val rp = load("renegade_platinum")
        val marked = approximate(rp, "route_201")
        assertTrue(marked.isNotEmpty() && marked.all { "radar" in it.conditions })
        assertTrue(marked.all { it.notes.isNotEmpty() })
    }

    @Test fun platinumMarksItsRoundedDailyPoolsApproximate() {
        val plat = load("platinum")
        assertTrue(approximate(plat, "trophy_garden").all { "daily:trophy_garden" in it.conditions } && approximate(plat, "trophy_garden").isNotEmpty())
        assertTrue(approximate(plat, "route_201").isEmpty())
    }
}
