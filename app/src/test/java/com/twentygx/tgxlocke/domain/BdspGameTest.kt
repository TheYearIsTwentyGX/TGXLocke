package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.PlannedSlot
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.WildTables
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Brilliant Diamond and Shining Pearl: Gen 8 rules over Diamond and Pearl's story, and the Hideaways as an opt-in rule. */
class BdspGameTest {
    private val bd: GameData by lazy { runBlocking { gameDataRepository.load(GameId("brilliant_diamond")) } }
    private val sp: GameData by lazy { runBlocking { gameDataRepository.load(GameId("shining_pearl")) } }
    private val both get() = listOf(bd, sp)

    private fun places(run: Run, d: GameData) = RouteBuilder.build(run, d).filterIsInstance<RouteEntry.Place>()
    private fun slot(run: Run, d: GameData, key: String): PlannedSlot = places(run, d).flatMap { it.slots }.first { it.key == key }
    private fun species(run: Run, d: GameData, key: String) = EncounterOptions.candidates(slot(run, d, key), run, d).map { it.species.id }.toSet()

    @Test
    fun `both resolve to Gen 8 rules and pair with each other`() {
        for ((d, other) in listOf(bd to "shining_pearl", sp to "brilliant_diamond")) {
            val m = d.game.mechanics
            assertEquals(8, m.generation)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(1.5, m.critMultiplier, 0.0)
            assertEquals(252, m.maxEv)
            assertEquals("solaceon_town", m.breeding!!.locationId)
            assertTrue(m.natures && m.abilities && m.heldItems)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(GameStatus.COMPLETE, d.game.status)
            assertTrue(d.game.supported)
            assertEquals("brilliant_diamond_shining_pearl", d.game.versionGroup)
            assertEquals(GameId(other), d.game.counterpart)
            assertEquals(493, d.species.size)
            assertEquals(listOf("turtwig", "chimchar", "piplup"), d.starters)
            assertTrue(d.game.ruleHints.any { "Hideaways" in it })
        }
        // Gen 8 moves, not Diamond and Pearl's: Dig 80, Fairy moves, no Return.
        assertEquals(80, bd.move("dig")!!.power)
        assertEquals(PokemonType.FAIRY, bd.move("moonblast")!!.type)
        assertNull(bd.move("return"))
        assertEquals(listOf(PokemonType.FAIRY), bd.species("togepi")!!.types)
    }

    @Test
    fun `every starter and player gets the full line in story order with every boss`() {
        val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true, hideaways = true,
            radarAndDualSlot = true)
        for (d in both) for (starter in d.starters) for (player in d.game.players.map { it.id }) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d).copy(player = player)
            val entries = RouteBuilder.build(run, d)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("${d.game.id}/$starter/$player: line out of order", orders.sorted(), orders)
            assertEquals(d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val keys = entries.filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }
            assertEquals("${d.game.id}/$starter: slot keys collide", keys.size, keys.toSet().size)
            // The starter is chosen at Lake Verity, after Twinleaf Town and Route 201.
            assertEquals("twinleaf_town", entries.first().id)
            assertTrue(RouteBuilder.STARTER_KEY in keys)
            for (b in d.bosses) assertTrue("${d.game.id}/${b.id}", b.teamFor(run).party.isNotEmpty())
        }
    }

    @Test
    fun `gyms in Diamond and Pearl order, with their caps`() {
        for (d in both) {
            val gyms = d.bosses.filter { it.group == BossGroup.GYM_LEADER }.sortedBy { it.order }.map { it.id }
            assertEquals(listOf("roark", "gardenia", "maylene", "wake", "fantina", "byron", "candice", "volkner"), gyms)
            assertEquals(listOf(14, 22, 30, 30, 36, 39, 42, 49), gyms.map { d.boss(it)!!.levelCap("turtwig") })
            assertEquals(listOf(57, 59, 61, 63, 66), listOf("aaron", "bertha", "flint", "lucian", "cynthia").map { d.boss(it)!!.levelCap("turtwig") })
        }
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "piplup", bd)
        assertEquals("rival_route_203" to 9, LevelCaps.next(run, bd)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "rival_route_203", 2)
        assertEquals("roark" to 14, LevelCaps.next(run, bd)!!.let { it.boss.id to it.level })
        // Barry leads with the starter that beats yours.
        assertEquals("turtwig", bd.boss("rival_route_203")!!.teamFor("piplup").party.last().speciesId)
    }

    @Test
    fun `the Hideaways are a place only when the rules opt in`() {
        for (d in both) {
            assertTrue(WildTables.hasHideaways(d))
            val off = newRun(starter = "turtwig", game = d)
            assertFalse(Ruleset.Nuzlocke.hideaways)
            assertTrue(places(off, d).none { it.locationId == "grand_underground" })

            val on = newRun(Ruleset.Nuzlocke.copy(hideaways = true), "turtwig", d)
            val gu = places(on, d).single { it.locationId == "grand_underground" }
            assertEquals(listOf("grand_underground"), gu.slots.map { it.key })
            // One encounter per Hideaway when each area is its own.
            val perArea = newRun(Ruleset.Nuzlocke.copy(hideaways = true, subAreas = SubAreaMode.PER_AREA), "turtwig", d)
            assertEquals(18, places(perArea, d).count { it.locationId == "grand_underground" })
            // Gated by the Explorer Kit; the later stages by Strength, Defog and the rest.
            val tables = d.location("grand_underground")!!.areas.flatMap { it.wild }
            assertTrue(tables.all { it.method == EncounterMethod("hideaway") && it.requires.any { r -> r.token == "item:explorer_kit" } })
            val strength = tables.first { "story:strength" in it.conditions }
            assertTrue(Gates.missing(strength.requires, on, d).any { it.token == "item:tm96" })
        }
        val ids = species(newRun(Ruleset.Nuzlocke.copy(hideaways = true), "turtwig", bd), bd, "grand_underground")
        assertTrue("gible" in ids)
    }

    @Test
    fun `Route 201 by time of day, and version differences`() {
        val run = newRun(starter = "turtwig", game = bd)
        assertEquals(setOf("starly", "bidoof", "doduo"), species(run, bd, "route_201"))
        val radar = newRun(Ruleset.Nuzlocke.copy(radarAndDualSlot = true), "turtwig", bd)
        assertTrue(setOf("nidoran_f", "nidoran_m").all { it in species(radar, bd, "route_201") })
        fun honey(g: GameData) = LocationReference.tables(g.location("route_205")!!, null, g)
            .flatMap { it.methods }.first { it.method == EncounterMethod("honey_tree") && it.conditions.isEmpty() }.rows.map { it.species.id }
        assertTrue("silcoon" in honey(bd) && "cascoon" !in honey(bd))
        assertTrue("cascoon" in honey(sp) && "silcoon" !in honey(sp))
        assertTrue(bd.specials.any { it.id == "static_dialga" } && bd.specials.none { it.id == "static_palkia" })
        assertTrue(sp.specials.any { it.id == "static_palkia" } && sp.specials.none { it.id == "static_dialga" })
        // Giratina is in both, after the Champion; Ramanas Park holds the other legendaries.
        assertTrue(both.all { d -> d.specials.any { it.id == "static_giratina" } })
        assertTrue(bd.specials.any { it.locationId == "ramanas_park" && "mewtwo" in it.speciesOptions })
    }

    @Test
    fun `nuzlocke app saves import by key bd and sp`() {
        assertEquals(GameId("brilliant_diamond"), NzsavImport.gameOf("""{"__meta":{"game":"bd"}}"""))
        assertEquals(GameId("shining_pearl"), NzsavImport.gameOf("""{"__meta":{"game":"sp"}}"""))
        val listed = gameDataRepository.games().associateBy { it.id.value }
        assertEquals("bd", listed.getValue("brilliant_diamond").nzsav)
        assertEquals("sp", listed.getValue("shining_pearl").nzsav)
        assertEquals(8, listed.getValue("shining_pearl").generation)
        assertEquals("1", bd.boss("roark")!!.nzsav)
    }
}
