package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.PlannedSlot
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.WildTables
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Sun, Moon, Ultra Sun and Ultra Moon: the Gen 7 rules, SOS and Island Scan tables, trials as bosses, and the rival. */
class Gen7GameTest {
    private val games: Map<String, GameData> by lazy {
        listOf("sun", "moon", "ultra_sun", "ultra_moon").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val sun get() = games.getValue("sun")
    private val moon get() = games.getValue("moon")
    private val us get() = games.getValue("ultra_sun")

    private fun slot(run: Run, d: GameData, key: String): PlannedSlot =
        RouteBuilder.build(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    private fun species(run: Run, d: GameData, key: String) = EncounterOptions.candidates(slot(run, d, key), run, d).map { it.species.id }.toSet()

    @Test
    fun `every game resolves to Gen 7 rules`() {
        for ((id, d) in games) {
            val m = d.game.mechanics
            assertEquals(id, 7, m.generation)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(1.5, m.critMultiplier, 0.0)
            assertEquals(252, m.maxEv)
            assertEquals("sm", m.smogonGen)
            assertEquals("paniola_ranch", m.breeding!!.locationId)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(GameStatus.COMPLETE, d.game.status)
            assertTrue(d.game.supported)
            assertFalse(d.game.isHack)
            assertEquals(listOf("Elio", "Selene"), d.game.players.map { it.name })
            assertEquals(listOf("rowlet", "litten", "popplio"), d.starters)
            assertTrue(id, d.game.ruleHints.any { "SOS" in it })
        }
        assertEquals(11, sun.badges.size)
        assertEquals(12, us.badges.size)
        assertEquals("Normalium Z", sun.badges.first().name)
        // Z-Moves are notes, not moves: the move list has none, and a signature move keeps its own category.
        assertNull(sun.move("breakneck_blitz"))
        assertEquals(MoveCategory.PHYSICAL, sun.game.mechanics.categoryOf(sun.move("spirit_shackle")!!))
        assertEquals(MoveCategory.SPECIAL, sun.game.mechanics.categoryOf(sun.move("sparkling_aria")!!))
        assertEquals(listOf(PokemonType.DARK, PokemonType.NORMAL), sun.species("rattata_alola")!!.types)
    }

    @Test
    fun `every starter and player gets the full line, in timeline order, with every boss`() {
        val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true, sosAndIslandScan = true)
        for ((id, d) in games) for (starter in d.starters) for (player in d.game.players.map { it.id }) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d).copy(player = player)
            val entries = RouteBuilder.build(run, d)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$id/$starter/$player: line out of order", orders.sorted(), orders)
            assertEquals("$id/$starter", d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val keys = entries.filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }
            assertEquals("$id/$starter: slot keys collide", keys.size, keys.toSet().size)
            assertEquals(RouteBuilder.STARTER_KEY, keys.first())
            for (b in d.bosses) assertTrue("$id/${b.id}", b.teamFor(run).party.isNotEmpty())
        }
    }

    @Test
    fun `SOS allies and the Island Scan count only when the rules let them`() {
        assertTrue(WildTables.hasOptInMethods(sun))
        val off = newRun(starter = "rowlet", game = sun)
        val on = newRun(Ruleset.Nuzlocke.copy(sosAndIslandScan = true), "rowlet", sun)
        // Bagon's calls bring Salamence to Route 3; Chikorita is Route 2's Island Scan Pokémon.
        assertFalse("salamence" in species(off, sun, "route_3"))
        assertTrue("salamence" in species(on, sun, "route_3"))
        assertFalse("chikorita" in species(off, sun, "route_2"))
        assertTrue("chikorita" in species(on, sun, "route_2"))
        assertEquals("SOS call", EncounterMethod("sos").label)
        assertEquals("Island Scan", EncounterMethod("island_scan").label)
        assertTrue(EncounterMethod("fishing_rod").isRod)
    }

    @Test
    fun `wild tables follow the clock and the version`() {
        val route1 = sun.location("route_1")!!.areas.flatMap { it.wild }.filter { it.method == EncounterMethod.LAND }
        assertTrue(route1.any { it.speciesId == "rattata_alola" && "time:night" in it.conditions })
        assertTrue(route1.any { it.speciesId == "yungoos" && "time:day" in it.conditions })
        // Alolan Vulpix is Sun's; Alolan Sandshrew is Moon's.
        assertEquals("sun", sun.species("vulpix_alola")!!.versionExclusive)
        assertEquals("moon", moon.species("sandshrew_alola")!!.versionExclusive)
        // The Fishing Rod waits for Lana's trial; surfing for Lapras Paddle.
        val run = newRun(starter = "rowlet", game = sun)
        val rod = sun.locations.flatMap { l -> l.areas.flatMap { it.wild } }.first { it.method.id == "fishing_rod" }
        assertTrue(Gates.missing(rod.requires, run, sun).any { it.token == "item:fishing_rod" })
        val surf = sun.locations.flatMap { l -> l.areas.flatMap { it.wild } }.first { it.method == EncounterMethod.SURF }
        assertTrue(Gates.missing(surf.requires, run, sun).any { it.token == "field_move:lapras_paddle" })
    }

    @Test
    fun `trials and grand trials are the caps, and Hau picks the starter weak to yours`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "litten", sun)
        assertEquals("ilima_trial" to 12, LevelCaps.next(run, sun)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "ilima_trial", 2)
        assertEquals("hala" to 15, LevelCaps.next(run, sun)!!.let { it.boss.id to it.level })
        val weak = mapOf("rowlet" to "popplio", "litten" to "rowlet", "popplio" to "litten")
        for ((mine, his) in weak) {
            assertEquals(his, sun.boss("hau_iki_town")!!.teamFor(mine).party.single().speciesId)
            assertEquals(his, us.boss("hau_route_1")!!.teamFor(mine).party.single().speciesId)
        }
        // Sun and Moon end with Kukui, the Ultra games with Hau.
        assertEquals("incineroar", sun.boss("kukui")!!.teamFor("rowlet").party.last().speciesId)
        assertEquals("primarina", us.boss("hau_champion")!!.teamFor("rowlet").party.last().speciesId)
        // Mina's trial and its captains come after Ultra Necrozma.
        val order = us.bosses.map { it.id }
        assertTrue(order.indexOf("ultra_necrozma") < order.indexOf("ilima_captain") && order.indexOf("ilima_captain") < order.indexOf("mina_trial"))
    }

    @Test
    fun `nuzlocke app saves for the Alola games are recognised`() {
        assertEquals(GameId("sun"), NzsavImport.gameOf("""{"__meta":{"game":"sun"}}"""))
        assertEquals(GameId("moon"), NzsavImport.gameOf("""{"__meta":{"game":"moon"}}"""))
        assertEquals(GameId("ultra_sun"), NzsavImport.gameOf("""{"__meta":{"game":"usun"}}"""))
        assertEquals(GameId("ultra_moon"), NzsavImport.gameOf("""{"__meta":{"game":"umoon"}}"""))
        assertEquals("2", sun.boss("hala")!!.nzsav)
    }
}
