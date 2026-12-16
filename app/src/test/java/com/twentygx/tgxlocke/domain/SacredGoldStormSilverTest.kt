package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.EvolutionMethod
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Sacred Gold and Storm Silver as the app loads them: each an overlay on HeartGold or SoulSilver,
 * with a Classic variant over it. HeartGold's Gen 4 rules, unchanged; the documentation's species,
 * moves, teams, caps and wild tables.
 */
class SacredGoldStormSilverTest {
    private fun load(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }
    private val gold by lazy { load("sacred_gold") }
    private val silver by lazy { load("storm_silver") }
    private val goldClassic by lazy { load("sacred_gold_classic") }
    private val silverClassic by lazy { load("storm_silver_classic") }
    private val starters = listOf("chikorita", "cyndaquil", "totodile")

    private fun levelUp(d: com.twentygx.tgxlocke.domain.model.GameData, species: String) =
        d.learnsets.getValue(species).filter { it.method == LearnMethod.LEVEL_UP }.map { it.level to it.moveId }

    @Test
    fun `both versions are preview hacks of HeartGold and SoulSilver, with Gen 4 rules and no Fairy`() {
        for ((d, base) in listOf(gold to "heartgold", silver to "soulsilver")) {
            val g = d.game
            assertEquals(GameStatus.PREVIEW, g.status)
            assertTrue(g.id.value, g.isHack && g.isPreview && !g.supported)
            assertEquals(GameId(base), g.hack?.base)
            assertEquals(4, g.mechanics.generation)
            assertFalse(PokemonType.FAIRY in d.types)
            assertEquals(493, d.species.size)
            assertEquals(starters.toSet(), d.starters.toSet())
            assertEquals(listOf("ethan", "lyra"), g.players.map { it.id })
        }
        // The per-move split, and the chart's Steel still resists Ghost.
        assertEquals(MoveCategory.PHYSICAL, gold.game.mechanics.categoryOf(gold.move("fire_punch")!!))
        assertEquals(MoveCategory.SPECIAL, gold.game.mechanics.categoryOf(gold.move("shadow_ball")!!))
        assertEquals(0.5, gold.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
    }

    @Test
    fun `the hack's species, moves and evolutions`() {
        assertEquals(listOf(PokemonType.BUG, PokemonType.PSYCHIC), gold.species("venomoth")!!.types)
        assertEquals(listOf(PokemonType.ICE, PokemonType.ROCK), gold.species("glalie")!!.types)
        assertEquals(80, gold.species("onix")!!.baseStats!!.atk)
        val strength = gold.move("strength")!!
        assertEquals(PokemonType.ROCK, strength.type)
        assertEquals(75, strength.power)
        assertEquals(PokemonType.GRASS, gold.move("cut")!!.type)
        assertEquals(130, gold.move("hi_jump_kick")!!.power)
        // Zubat: Wing Attack [1], Hypnosis {17}: the move moves to 1 and Hypnosis takes its level.
        val zubat = levelUp(gold, "zubat")
        assertTrue((1 to "wing_attack") in zubat && (17 to "hypnosis") in zubat && (45 to "nasty_plot") in zubat)
        assertFalse(zubat.any { it.second == "wing_attack" && it.first != 1 })
        // Trade evolutions become items you use.
        val kadabra = gold.species("kadabra")!!.evolutions.single()
        assertEquals(EvolutionMethod.ITEM to "covenant_orb", kadabra.method to kadabra.item)
        assertEquals("aubade_orb", gold.species("eevee")!!.evolutions.single { it.to == "espeon" }.item)
        assertTrue(gold.species.none { s -> s.evolutions.any { it.method in setOf(EvolutionMethod.TRADE, EvolutionMethod.TRADE_ITEM) } })
    }

    @Test
    fun `a run starts with each starter and player, and every boss on the route has a team for it`() {
        // The rival takes the starter strong against yours.
        val rival = mapOf("chikorita" to "cyndaquil", "cyndaquil" to "totodile", "totodile" to "chikorita")
        for (d in listOf(gold, silver, goldClassic)) for (starter in starters) for (player in d.game.players) {
            val run = RunEdits.create("r", "", d.game.id, Ruleset.Nuzlocke, starter, d, 1, player.id)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, d).filterIsInstance<RouteEntry.BossStop>()
            assertEquals(d.bosses.size, bosses.size)
            for (b in bosses) assertTrue("${d.game.id.value} ${b.boss.id} for $starter", b.boss.teamFor(starter, player.id).party.isNotEmpty())
            assertEquals(listOf(rival.getValue(starter)), d.boss("rival_cherrygrove")!!.teamFor(starter).party.map { it.speciesId })
            // Lyra or Ethan, new in the Goldenrod Tunnel: the other character.
            val other = d.boss("lyra_ethan_goldenrod_tunnel")!!.teamFor(starter, player.id)
            assertEquals(player.id, other.player)
        }
        assertEquals(listOf("nidorino", "marill", "tangela", "arcanine"),
            gold.boss("lyra_ethan_goldenrod_tunnel")!!.teamFor("cyndaquil", "lyra").party.map { it.speciesId })
    }

    @Test
    fun `the documentation's teams and caps, in the hack's story order`() {
        val falkner = gold.boss("falkner")!!
        assertEquals(15, falkner.levelCap(null))
        val pidgeotto = falkner.teamFor(null).party.last()
        assertEquals("pidgeotto" to "oran_berry", pidgeotto.speciesId to pidgeotto.heldItem)
        assertTrue("roost" in pidgeotto.moveIds)
        // Pryce's Mamoswine: the list says Lv44, its set (and nuzlocke.app) Lv43.
        assertEquals(43, gold.boss("pryce")!!.levelCap(null))
        val order = gold.bosses.sortedBy { it.order }.map { it.id }
        assertTrue(order.indexOf("archer") < order.indexOf("giovanni_radio_tower"))
        assertTrue(order.indexOf("lance") < order.indexOf("red"))
        assertTrue(gold.boss("rival_indigo_plateau")!!.postgame)
        // The cap after Falkner is the next story boss's.
        var run = RunEdits.create("r", "", gold.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "totodile", gold, 1, "ethan")
        assertEquals("falkner" to 15, LevelCaps.next(run, gold)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "falkner", 2)
        assertEquals("bugsy", LevelCaps.next(run, gold)!!.boss.id)
    }

    @Test
    fun `wild tables are the documentation's, by time of day and radio`() {
        val wild = gold.locations.flatMap { it.areas }.flatMap { it.wild }
        val r29 = gold.location("route_29")!!.areas.flatMap { it.wild }
        assertEquals(20, r29.single { it.speciesId == "hoothoot" && it.conditions == listOf("time:night") }.rate)
        assertTrue(r29.any { it.speciesId == "plusle" && it.conditions == listOf("radio:sinnoh_sound") })
        assertTrue(r29.all { it.method.id != "land" || it.minLevel == 3 && it.maxLevel == 5 })
        assertTrue(wild.none { w -> w.requires.any { it.token == "flag:national_dex" } })
    }

    @Test
    fun `Classic drops the changes to Pokemon but keeps the rest`() {
        for ((c, base) in listOf(goldClassic to gold, silverClassic to silver)) {
            assertEquals(base.game.id, c.game.hack?.base)
            assertEquals(GameStatus.PREVIEW, c.game.status)
            assertEquals(listOf(PokemonType.BUG, PokemonType.POISON), c.species("venomoth")!!.types)
            assertEquals(45, c.species("onix")!!.baseStats!!.atk)
            assertFalse(levelUp(c, "zubat").any { it.second == "nasty_plot" })
            assertEquals("covenant_orb", c.species("kadabra")!!.evolutions.single().item)
            assertEquals(base.bosses.map { it.id }, c.bosses.map { it.id })
        }
    }

    @Test
    fun `nuzlocke app keys are in the registry, and its boss ids map onto the bosses`() {
        val keys = gameDataRepository.games().mapNotNull { e -> e.nzsav?.let { it to e.id } }.toMap()
        assertEquals(GameId("sacred_gold"), keys["sacredgold"])
        assertEquals(GameId("storm_silver"), keys["stormsilv"])
        assertNull(NzsavImport.games["sacredgold"])
        assertEquals("falkner", NzsavImport.bossId("1", gold))
        assertEquals("rival_cherrygrove", NzsavImport.bossId("r0", gold))
        assertEquals("giovanni_radio_tower", NzsavImport.bossId("evg", gold))
        // nuzlocke.app files the Goldenrod Tunnel battle under each character.
        assertEquals("lyra_ethan_goldenrod_tunnel", NzsavImport.bossId("lyra", gold))
        assertEquals("lyra_ethan_goldenrod_tunnel", NzsavImport.bossId("ethan", silver))
    }
}
