package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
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
import com.twentygx.tgxlocke.domain.model.EncounterConditions
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.LocationKind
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

/** Sword and Shield: the Wild Area's zones, weather tables, Max Raid dens as an opt-in rule, the gyms and Hop. */
class Gen8GameTest {
    private val games: Map<String, GameData> by lazy {
        listOf("sword", "shield").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val sword get() = games.getValue("sword")
    private val shield get() = games.getValue("shield")

    private fun slot(run: Run, d: GameData, key: String): PlannedSlot =
        RouteBuilder.build(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    private fun species(run: Run, d: GameData, key: String) = EncounterOptions.candidates(slot(run, d, key), run, d).map { it.species.id }.toSet()

    @Test
    fun `both games resolve to Gen 8 rules`() {
        for ((id, d) in games) {
            val m = d.game.mechanics
            assertEquals(id, 8, m.generation)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(1.5, m.critMultiplier, 0.0)
            assertEquals("ss", m.smogonGen)
            assertEquals("route_5", m.breeding!!.locationId)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(GameStatus.COMPLETE, d.game.status)
            assertEquals(listOf("Victor", "Gloria"), d.game.players.map { it.name })
            assertEquals(listOf("grookey", "scorbunny", "sobble"), d.starters)
            assertEquals(8, d.badges.size)
            assertTrue(id, d.game.ruleHints.any { "Max Raid" in it })
        }
        // Max Moves are not moves; Galarian forms have their own types.
        assertNull(sword.move("max_flare"))
        assertEquals(listOf(PokemonType.DARK, PokemonType.NORMAL), sword.species("zigzagoon_galar")!!.types)
        assertEquals("Fighting Badge", sword.badges[3].name)
        assertEquals("Ghost Badge", shield.badges[3].name)
    }

    @Test
    fun `every starter and player gets the full line, in timeline order, with every boss`() {
        val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true, maxRaidDens = true)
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
    fun `the Wild Area is one encounter per zone`() {
        val zones = sword.locations.filter { it.kind == LocationKind.WILD_AREA }.map { it.id }
        assertEquals(17, zones.size)
        val keys = RouteBuilder.build(newRun(starter = "grookey", game = sword), sword)
            .filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }.toSet()
        for (z in listOf("rolling_fields", "dappled_grove", "west_lake_axewell", "giants_cap", "lake_of_outrage")) assertTrue(z, z in keys)
    }

    @Test
    fun `Max Raid dens count only when the rules let them`() {
        assertTrue(WildTables.hasRaidDens(sword))
        assertFalse(WildTables.hasRaidDens(runBlocking { gameDataRepository.load(GameId("ultra_sun")) }))
        val raid = sword.location("rolling_fields")!!.areas.flatMap { it.wild }.first { it.method.isRaidDen }
        assertFalse(WildTables.counts(raid, Ruleset.Nuzlocke))
        assertTrue(WildTables.counts(raid, Ruleset.Nuzlocke.copy(maxRaidDens = true)))
        assertEquals("Max Raid", raid.method.label)
        assertEquals("3★ dens", EncounterConditions.label("stars:3"))
        // A species found only in a zone's dens is a candidate only with dens on.
        val raidOnly = sword.location("bridge_field")!!.areas.flatMap { it.wild }.groupBy { it.speciesId }
            .filterValues { ws -> ws.all { it.method.isRaidDen } }.keys
        assertTrue(raidOnly.isNotEmpty())
        val s = raidOnly.first()
        val off = newRun(starter = "grookey", game = sword)
        val on = newRun(Ruleset.Nuzlocke.copy(maxRaidDens = true), "grookey", sword)
        assertFalse(s in species(off, sword, "bridge_field"))
        assertTrue(s in species(on, sword, "bridge_field"))
    }

    @Test
    fun `wild tables follow the weather and the version, and water needs the bike`() {
        val rain = { d: GameData ->
            d.location("rolling_fields")!!.areas.flatMap { it.wild }
                .filter { it.method == EncounterMethod.LAND && it.conditions == listOf("weather:raining") }.map { it.speciesId }.toSet()
        }
        assertTrue("nuzleaf" in rain(sword))
        assertTrue("lotad" in rain(shield))
        assertFalse("lombre" in rain(shield))
        assertEquals("Rain", EncounterConditions.label("weather:raining"))
        assertEquals("sword", sword.species("farfetchd_galar")!!.versionExclusive)
        assertEquals("shield", shield.species("ponyta_galar")!!.versionExclusive)
        val run = newRun(starter = "grookey", game = sword)
        val water = sword.locations.flatMap { l -> l.areas.flatMap { it.wild } }.first { it.method.id == "overworld_water" }
        assertTrue(Gates.missing(water.requires, run, sword).any { it.token == "field_move:rotom_bike_water" })
        // Water Mode comes after Hop's battle in Circhester.
        val afterHop = RunEdits.beatBoss(run, "hop_circhester", 2)
        assertTrue(Gates.missing(listOf(water.requires.first { it.token == "field_move:rotom_bike_water" }), afterHop, sword).isEmpty())
        // The north of the Wild Area waits for the Fire Badge.
        assertTrue(sword.location("bridge_field")!!.requires.any { it.token == "badge:fire" })
    }

    @Test
    fun `gym aces are the caps, and Hop picks the starter weak to yours`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "grookey", sword)
        assertEquals("milo" to 20, LevelCaps.next(run, sword)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "milo", 2)
        assertEquals("nessa" to 24, LevelCaps.next(run, sword)!!.let { it.boss.id to it.level })
        val weak = mapOf("grookey" to "sobble", "scorbunny" to "grookey", "sobble" to "scorbunny")
        for ((mine, his) in weak) assertEquals(his, sword.boss("hop_postwick")!!.teamFor(mine).party.last().speciesId)
        assertEquals("charizard", sword.boss("leon")!!.teamFor("sobble").party.last().speciesId)
        assertEquals("leon", sword.bosses.last().id)
        // The fourth gym is Bea's in Sword, Allister's in Shield.
        assertTrue(sword.boss("bea") != null && sword.boss("allister") == null)
        assertTrue(shield.boss("allister") != null && shield.boss("bea") == null)
    }

    @Test
    fun `Gen 8 evolutions read as sentences`() {
        val sirfetchd = sword.species("farfetchd_galar")!!.evolutions.single()
        assertEquals("Land three critical hits in one battle", EvolutionText.method(sirfetchd, sword))
        assertEquals(1, sword.species("milcery")!!.evolutions.size)
        assertEquals("Level 30 with an Amped nature", EvolutionText.method(sword.species("toxel")!!.evolutions.first(), sword))
    }

    @Test
    fun `nuzlocke app saves for Sword and Shield are recognised`() {
        assertEquals(GameId("sword"), NzsavImport.gameOf("""{"__meta":{"game":"sw"}}"""))
        assertEquals(GameId("shield"), NzsavImport.gameOf("""{"__meta":{"game":"sh"}}"""))
    }
}
