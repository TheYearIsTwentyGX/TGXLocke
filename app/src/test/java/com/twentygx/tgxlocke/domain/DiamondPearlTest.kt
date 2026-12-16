package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossVictory
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Diamond and Pearl: Platinum's Gen 4 rules, their own badge order, wild tables, bosses and moves. */
class DiamondPearlTest {
    private val diamond: GameData by lazy { runBlocking { gameDataRepository.load(GameId("diamond")) } }
    private val pearl: GameData by lazy { runBlocking { gameDataRepository.load(GameId("pearl")) } }
    private fun run(game: GameData, starter: String = "turtwig"): Run =
        newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = starter, game = game)

    @Test
    fun `both are complete Gen 4 games paired with each other`() {
        for ((g, other) in listOf(diamond to "pearl", pearl to "diamond")) {
            assertEquals(GameStatus.COMPLETE, g.game.status)
            assertTrue(g.game.supported)
            assertEquals("diamond_pearl", g.game.versionGroup)
            assertEquals(GameId(other), g.game.counterpart)
            val m = g.game.mechanics
            assertEquals(4, m.generation)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(DamageFormula.GEN4, m.damageFormula)
            assertEquals(493, g.species.size)
        }
    }

    @Test
    fun `Fantina is the fifth leader here, not the third`() {
        val gyms = diamond.bosses.filter { it.group == BossGroup.GYM_LEADER }.sortedBy { it.order }.map { it.id }
        assertEquals(listOf("roark", "gardenia", "maylene", "wake", "fantina", "byron", "candice", "volkner"), gyms)
        val caps = gyms.map { diamond.boss(it)!!.levelCap("turtwig") }
        assertEquals(listOf(14, 22, 30, 30, 36, 39, 42, 49), caps)
        assertEquals(listOf(57, 59, 61, 63, 66), listOf("aaron", "bertha", "flint", "lucian", "cynthia").map { diamond.boss(it)!!.levelCap("turtwig") })
        // Platinum's Fantina is third and her team is 24-26.
        val platinum = runBlocking { gameDataRepository.load(GameId("platinum")) }
        assertEquals(3, platinum.bosses.filter { it.group == BossGroup.GYM_LEADER }.sortedBy { it.order }.indexOfFirst { it.id == "fantina" } + 1)
    }

    @Test
    fun `the route runs from Twinleaf Town to the League and the caps follow the order`() {
        for (g in listOf(diamond, pearl)) {
            val entries = RouteBuilder.build(run(g), g)
            assertEquals("twinleaf_town", entries.first().id)
            val bosses = entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id }
            assertEquals("cynthia", bosses.last())
            assertTrue(bosses.indexOf("maylene") < bosses.indexOf("fantina"))
            assertTrue(bosses.indexOf("fantina") < bosses.indexOf("byron"))
            assertTrue(bosses.indexOf("mars_lake_verity") > bosses.indexOf("byron"))
        }
        val r = run(diamond)
        val after = r.copy(victories = listOf("rival_route_203").associateWith { BossVictory(it, emptyList()) })
        assertEquals("roark" to 14, LevelCaps.next(after, diamond)!!.let { it.boss.id to it.level })
    }

    @Test
    fun `Route 201 has Starly and Bidoof by time of day, and Kricketot is Platinum's`() {
        val r = run(diamond)
        val slot = RouteBuilder.build(r, diamond).filterIsInstance<RouteEntry.Place>()
            .first { it.locationId == "route_201" }.slots.first { it.key == "route_201" }
        val ids = EncounterOptions.candidates(slot, r, diamond).map { it.species.id }.toSet()
        assertTrue(ids.containsAll(setOf("starly", "bidoof")) && "kricketot" !in ids)
        assertEquals(setOf("starly", "bidoof", "doduo"), ids) // Doduo is the swarm, after the National Pokédex
        val bidoof = EncounterOptions.candidates(slot, r, diamond).first { it.species.id == "bidoof" }
        assertEquals(60, bidoof.oddsAfterDupes[EncounterTable(EncounterMethod.LAND, listOf("time:night"))])
    }

    @Test
    fun `version exclusives and honey trees differ between the two`() {
        fun honeyCocoon(g: GameData) = LocationReference.tables(g.location("route_205")!!, null, g)
            .flatMap { it.methods }.first { it.method == EncounterMethod("honey_tree") && it.conditions.isEmpty() }.rows.map { it.species.id }
        assertTrue("silcoon" in honeyCocoon(diamond) && "cascoon" !in honeyCocoon(diamond))
        assertTrue("cascoon" in honeyCocoon(pearl) && "silcoon" !in honeyCocoon(pearl))
        assertTrue(diamond.specials.any { it.id == "static_dialga" })
        assertTrue(pearl.specials.any { it.id == "static_palkia" })
        assertTrue(diamond.specials.none { it.id == "static_palkia" } && pearl.specials.none { it.id == "static_dialga" })
        assertFalse(diamond.species("giratina")!!.obtainable)
    }

    @Test
    fun `Cynthia's team has Garchomp and no Togekiss, and Fantina's is level 32 to 36`() {
        val cynthia = diamond.boss("cynthia")!!.teamFor("turtwig").party.map { it.speciesId }
        assertTrue("garchomp" in cynthia && "togekiss" !in cynthia)
        assertEquals(6, cynthia.size)
        assertEquals(36, diamond.boss("fantina")!!.teamFor("turtwig").party.maxOf { it.level })
    }

    @Test
    fun `moves that changed in Platinum have their D and P numbers`() {
        assertEquals(60, diamond.move("dig")!!.power)
        assertEquals(70, diamond.move("fly")!!.power)
        assertNotNull(diamond.move("draco_meteor"))
        assertTrue(diamond.tutors.any { it.moveId == "draco_meteor" && it.locationId == "route_210" })
        assertTrue(diamond.tutors.none { it.notes?.contains("Shard") == true })
        assertNull(diamond.itemLocations.firstOrNull { it.itemId == "tm_does_not_exist" })
    }

    @Test
    fun `nuzlocke app saves import by key d and p`() {
        assertEquals(GameId("diamond"), NzsavImport.games["d"])
        assertEquals(GameId("pearl"), NzsavImport.games["p"])
        val listed = gameDataRepository.games().associateBy { it.id.value }
        assertEquals("d", listed.getValue("diamond").nzsav)
        assertEquals("p", listed.getValue("pearl").nzsav)
        assertEquals("1", diamond.boss("roark")!!.nzsav)
        assertEquals("c", diamond.boss("cynthia")!!.nzsav)
    }
}
