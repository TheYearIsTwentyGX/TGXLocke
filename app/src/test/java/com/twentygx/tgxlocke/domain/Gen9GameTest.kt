package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.BossPrepLogic
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.PlannedSlot
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.logic.WildTables
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterConditions
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Scarlet and Violet: the open world's own story order, biome tables, Tera Raids as an opt-in rule, and Tera Types. */
class Gen9GameTest {
    private val games: Map<String, GameData> by lazy {
        listOf("scarlet", "violet").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val scarlet get() = games.getValue("scarlet")
    private val violet get() = games.getValue("violet")
    private val gyms = listOf("katy", "brassius", "iono", "kofu", "larry", "ryme", "tulip", "grusha")

    private fun slot(run: Run, d: GameData, key: String): PlannedSlot =
        RouteBuilder.build(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    private fun species(run: Run, d: GameData, key: String) = EncounterOptions.candidates(slot(run, d, key), run, d).map { it.species.id }.toSet()

    private fun bossOrder(run: Run, d: GameData) = StoryOrder.bosses(run, d).map { it.id }

    @Test
    fun `both games resolve to Gen 9 rules`() {
        for ((id, d) in games) {
            val m = d.game.mechanics
            assertEquals(id, 9, m.generation)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(1.5, m.critMultiplier, 0.0)
            assertEquals("sv", m.smogonGen)
            assertTrue(m.terastal)
            assertTrue(m.badgeBoosts.isEmpty())
            assertNull(m.breeding!!.locationId)
            assertEquals(setOf("biome", "time", "stars"), m.encounterConditions)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(GameStatus.COMPLETE, d.game.status)
            assertTrue(d.game.freeOrder)
            assertEquals(listOf("Florian", "Juliana"), d.game.players.map { it.name })
            assertEquals(listOf("sprigatito", "fuecoco", "quaxly"), d.starters)
            assertEquals(gyms, d.badges.map { it.bossId })
        }
        assertNull(scarlet.move("hidden_power"))
        assertEquals(PokemonType.NORMAL, scarlet.move("tera_blast")!!.type)
        assertEquals(listOf(PokemonType.POISON, PokemonType.GROUND), scarlet.species("wooper_paldea")!!.types)
        assertEquals("scarlet", scarlet.species("great_tusk")!!.versionExclusive)
        assertEquals("violet", violet.species("iron_treads")!!.versionExclusive)
    }

    @Test
    fun `every starter and player gets the full line with every boss once`() {
        val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, teraRaids = true)
        for ((id, d) in games) for (starter in d.starters) for (player in d.game.players.map { it.id }) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d).copy(player = player)
            val entries = RouteBuilder.build(run, d)
            assertEquals("$id/$starter", d.bosses.map { it.id }.sorted(), entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id }.sorted())
            val keys = entries.filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }
            assertEquals("$id/$starter: slot keys collide", keys.size, keys.toSet().size)
            assertEquals(RouteBuilder.STARTER_KEY, keys.first())
            for (b in d.bosses) assertTrue("$id/${b.id}", b.teamFor(run).party.isNotEmpty())
        }
    }

    @Test
    fun `Nemona fights before the third, fifth and seventh gym, whichever they are`() {
        val run = newRun(starter = "sprigatito", game = scarlet)
        fun nemonaBefore(r: Run): Map<String, String> {
            val order = bossOrder(r, scarlet)
            return listOf("nemona_third_gym", "nemona_fifth_gym", "nemona_seventh_gym").associateWith { n ->
                order.drop(order.indexOf(n) + 1).first { it in gyms }
            }
        }
        assertEquals(mapOf("nemona_third_gym" to "iono", "nemona_fifth_gym" to "larry", "nemona_seventh_gym" to "tulip"), nemonaBefore(run))
        // Put Kofu first: the third gym is now Brassius's successor in the player's order.
        val kofuFirst = StoryOrder.moveBefore(run, scarlet, StoryOrder.bossKey("kofu"), StoryOrder.bossKey("katy"), 2).ok()
        val gymOrder = bossOrder(kofuFirst, scarlet).filter { it in gyms }
        assertEquals("kofu", gymOrder.first())
        assertEquals(mapOf("nemona_third_gym" to gymOrder[2], "nemona_fifth_gym" to gymOrder[4], "nemona_seventh_gym" to gymOrder[6]),
            nemonaBefore(kofuFirst))
        // Her mid-game battles are placed by the gym count, not by the player.
        assertFalse(StoryOrder.canMove(scarlet, StoryOrder.bossKey("nemona_third_gym")))
    }

    @Test
    fun `the level cap follows the player's order`() {
        val run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "fuecoco", scarlet)
        assertEquals("katy" to 15, LevelCaps.next(run, scarlet)!!.let { it.boss.id to it.level })
        val kofuFirst = StoryOrder.moveBefore(run, scarlet, StoryOrder.bossKey("kofu"), StoryOrder.bossKey("katy"), 2).ok()
        assertEquals("kofu" to 30, LevelCaps.next(kofuFirst, scarlet)!!.let { it.boss.id to it.level })
        // Beating a gym ahead of the plan moves it up to where it was fought.
        val beatIono = RunEdits.beatBoss(run, scarlet, "iono", 3)
        val order = bossOrder(beatIono, scarlet).filter { it in gyms }
        assertEquals("iono", order.first())
        assertEquals("katy", LevelCaps.next(beatIono, scarlet)!!.boss.id)
        // The Elite Four need eight badges; Clavell needs the five Team Star bases.
        assertTrue(Gates.missing(scarlet.boss("rika")!!.requires, run, scarlet).isNotEmpty())
        assertEquals(5, scarlet.boss("clavell")!!.requires.size)
    }

    @Test
    fun `Tera Raids count only when the rules let them, by star rating`() {
        assertTrue(WildTables.hasTeraRaids(scarlet))
        assertFalse(WildTables.hasTeraRaids(runBlocking { gameDataRepository.load(GameId("sword")) }))
        val raids = scarlet.location("tera_raids")!!.areas.flatMap { it.wild }.filter { it.method.isTeraRaid }
        assertTrue(raids.isNotEmpty())
        assertFalse(WildTables.counts(raids.first(), Ruleset.Nuzlocke))
        assertTrue(WildTables.counts(raids.first(), Ruleset.Nuzlocke.copy(teraRaids = true)))
        assertEquals("3★", EncounterConditions.label("stars:3"))
        val off = newRun(starter = "quaxly", game = scarlet)
        val on = newRun(Ruleset.Nuzlocke.copy(teraRaids = true), "quaxly", scarlet)
        val placeKeys = { r: Run -> RouteBuilder.build(r, scarlet).filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } } }
        assertFalse("tera_raids" in placeKeys(off))
        assertTrue("tera_raids" in placeKeys(on))
        // 3★ raids open at the third badge, whichever three gyms.
        val threeStar = raids.first { it.conditions == listOf("stars:3") }
        assertTrue(Gates.missing(threeStar.requires, on, scarlet).isNotEmpty())
        val threeBadges = listOf("kofu", "ryme", "grusha").fold(on) { r, b -> RunEdits.beatBoss(r, scarlet, b, 4) }
        assertTrue(Gates.missing(threeStar.requires, threeBadges, scarlet).isEmpty())
    }

    @Test
    fun `with the default rules Tera Raids are not a place and never count in the lockout`() {
        val run = newRun(starter = "sprigatito", game = scarlet)
        val analysis = EncounterLockout.analyse(run, scarlet)
        assertFalse("tera_raids" in analysis.slots)
        assertFalse(analysis.slots.values.any { s -> s.costly.values.any { "tera_raids" in it.emptied } })
        assertFalse("tera_raids" in analysis.exhausted)
    }

    @Test
    fun `trades, gifts and chests are specials, not fixed spawns`() {
        val keys = { r: Run -> RouteBuilder.build(r, scarlet).filterIsInstance<RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }.toSet() }
        val run = newRun(starter = "sprigatito", game = scarlet)
        // Levincia's only Bulbapedia row is the Pincurchin-for-Haunter trade: no wild slot there.
        assertTrue(scarlet.location("levincia")!!.areas.all { it.wild.isEmpty() })
        assertFalse("levincia" in keys(run))
        val haunter = scarlet.specials.first { it.id == "trade_haunter" }
        assertEquals("levincia", haunter.locationId)
        assertEquals(25, haunter.level)
        assertEquals(setOf("trade_snom", "trade_haunter", "trade_wooper"), scarlet.specials.filter { it.id.startsWith("trade_") }.map { it.id }.toSet())
        // Trades follow the trades rule.
        assertFalse("levincia" in keys(newRun(Ruleset.Nuzlocke.copy(tradesCount = false), "sprigatito", scarlet)))
        assertTrue(keys(newRun(Ruleset.Nuzlocke.copy(tradesCount = true), "sprigatito", scarlet)).any { "levincia" in it || "trade_haunter" in it })
        // Cabo Poco's fixed spawns no longer hold the starters.
        val caboFixed = scarlet.location("cabo_poco")!!.areas.flatMap { it.wild }.map { it.speciesId }.toSet()
        assertTrue(caboFixed.none { it in scarlet.starters })
        // Gimmighoul's chests: one static per place, from PKHeX.
        assertEquals(17, scarlet.specials.count { it.id.startsWith("gimmighoul_") })
    }

    @Test
    fun `wild tables are by biome and time, and the seas need Swim`() {
        val area = scarlet.location("south_province_area_one")!!.areas.flatMap { it.wild }
        val prairie = area.filter { it.conditions == listOf("biome:prairie") }.map { it.speciesId }.toSet()
        assertTrue(setOf("lechonk", "fletchling", "hoppip", "tarountula").all { it in prairie })
        assertEquals("Prairie", EncounterConditions.label("biome:prairie"))
        assertTrue(area.any { "time:night" in it.conditions })
        val run = newRun(starter = "sprigatito", game = scarlet)
        assertTrue("lechonk" in species(run, scarlet, "south_province_area_one"))
        val sea = scarlet.location("west_paldean_sea")!!
        assertTrue(Gates.missing(sea.requires, run, scarlet).any { it.token == "field_move:swim" })
        val afterOpenSky = RunEdits.beatBoss(run, scarlet, "titan_open_sky", 2)
        assertTrue(Gates.missing(sea.requires, afterOpenSky, scarlet).isEmpty())
    }

    @Test
    fun `bosses carry their Tera Type, and the calculator Terastallizes them`() {
        val iono = scarlet.boss("iono")!!.teamFor("sprigatito").party
        val ace = iono.last()
        assertEquals("mismagius", ace.speciesId)
        assertEquals(PokemonType.ELECTRIC, ace.teraType)
        assertNull(iono.first().teraType)
        // Shadow Ball (Ghost) on a Terastallized Mismagius: Electric alone, so neutral, not immune.
        val mismagius = scarlet.species("mismagius")!!
        val defender = BossPrepLogic.bossCombatant(ace, mismagius, scarlet.game.mechanics)
        val attacker = BossPrepLogic.bossCombatant(scarlet.boss("katy")!!.teamFor("sprigatito").party.last(), scarlet.species("teddiursa")!!, scarlet.game.mechanics)
        val ball = scarlet.move("shadow_ball")!!
        val plain = DamageCalc.calculate(DamageInput(attacker, defender, ball), scarlet) as DamageOutcome.Calculated
        val tera = DamageCalc.calculate(DamageInput(attacker, defender.copy(teraType = ace.teraType), ball), scarlet) as DamageOutcome.Calculated
        assertEquals(2.0, plain.effectiveness, 0.0)
        assertEquals(1.0, tera.effectiveness, 0.0)
        // Tera Blast takes the Tera Type, with Tera STAB ×1.5 on a new type.
        val blast = DamageCalc.calculate(DamageInput(defender.copy(teraType = PokemonType.ELECTRIC), attacker, scarlet.move("tera_blast")!!), scarlet)
            as DamageOutcome.Calculated
        assertTrue(blast.stab)
        assertEquals(1.5, blast.stabMultiplier, 0.0)
    }

    @Test
    fun `nuzlocke app saves for Scarlet and Violet are recognised`() {
        assertEquals(GameId("scarlet"), NzsavImport.gameOf("""{"__meta":{"game":"sc"}}"""))
        assertEquals(GameId("violet"), NzsavImport.gameOf("""{"__meta":{"game":"vi"}}"""))
        assertNotNull(scarlet.boss("katy")!!.nzsav)
    }
}
