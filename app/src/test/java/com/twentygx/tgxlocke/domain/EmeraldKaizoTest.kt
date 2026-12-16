package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Emerald Kaizo 1.1 as the app loads it: data/games/emerald_kaizo over Emerald. Gen 3 rules (the type
 * decides physical or special, no Fairy), the hack's moves in old moves' slots, level 100 legendaries,
 * and the battles it adds (Red, the Trick House, Wallace before Juan, SHF) as mini-bosses.
 */
class EmeraldKaizoTest {
    private val ek by lazy { runBlocking { gameDataRepository.load(GameId("emerald_kaizo")) } }
    private val starters = listOf("treecko", "torchic", "mudkip")

    @Test
    fun `a complete hack of Emerald that keeps Gen 3 rules`() {
        val g = ek.game
        assertEquals(GameStatus.COMPLETE, g.status)
        assertTrue(g.supported && g.isHack)
        assertEquals(GameId("emerald"), g.hack?.base)
        assertEquals("emerald", g.versionGroup)
        val m = g.mechanics
        assertEquals(CategorySplit.BY_TYPE, m.categorySplit)
        assertEquals(TypeChartEra.GEN2_5, m.typeChart)
        assertEquals(DamageFormula.GEN3, m.damageFormula)
        assertFalse(PokemonType.FAIRY in ek.types)
        assertEquals(starters, ek.starters)
        assertEquals(listOf("brendan", "may"), g.players.map { it.id })
        // The picker files it under the ROM hacks as an Emerald hack, with nuzlocke.app's key.
        val entry = runBlocking { gameDataRepository.games() }.first { it.id == GameId("emerald_kaizo") }
        assertEquals("Emerald", entry.hackOfName)
        assertEquals("emkaizo", entry.nzsav)
    }

    @Test
    fun `the hack's moves take old moves' slots, and the type still decides the category`() {
        assertEquals(PokemonType.PSYCHIC, ek.move("hidden_power_psychic")!!.type)
        assertEquals(PokemonType.GROUND, ek.move("drill_run")!!.type)
        assertEquals(80, ek.move("drill_run")!!.power)
        assertNull(ek.move("horn_drill"))
        assertNull(ek.move("snatch"))
        assertNotNull(ek.move("future_sight"))
        assertEquals(50, ek.move("pursuit")!!.power)  // 40 in 1.0
        assertEquals("seismic_toss", ek.machines["tm08"])
        assertEquals("draco_meteor", ek.machines["tm32"])
        fun hit(attacker: String, defender: String, move: String) =
            DamageCalc.calculate(DamageInput(Combatant(ek.species(attacker)!!, 50), Combatant(ek.species(defender)!!, 50), ek.move(move)!!), ek)
                as DamageOutcome.Calculated
        assertFalse(hit("blaziken", "sceptile", "fire_punch").physical)
        assertTrue(hit("gengar", "alakazam", "shadow_ball").physical)
        assertTrue(hit("dugtrio", "raichu", "drill_run").physical)
        assertFalse(hit("starmie", "golem", "weather_ball_water").physical)
        // Deoxys has its Attack Forme stats.
        assertEquals(180, ek.species("deoxys")!!.baseStats!!.atk)
    }

    @Test
    fun `a run starts with each starter and player, and every boss has a team for it`() {
        // The rival leads the starter strong against yours: Torchic against Treecko.
        val rival = mapOf("treecko" to "torchic", "torchic" to "mudkip", "mudkip" to "treecko")
        for (starter in starters) for (player in ek.game.players) {
            val run = RunEdits.create("r", "", ek.game.id, Ruleset.Nuzlocke, starter, ek, 1, player.id)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, ek).filterIsInstance<RouteEntry.BossStop>()
            assertEquals("rival_route_103", bosses.first().boss.id)
            for (b in bosses) assertTrue("${b.boss.id} for $starter/${player.id}", b.boss.teamFor(starter, player.id).party.isNotEmpty())
            val first = ek.boss("rival_route_103")!!.teamFor(starter, player.id)
            assertEquals(listOf(rival.getValue(starter) to 5), first.party.map { it.speciesId to it.level })
        }
        // Brendan fights May and May fights Brendan.
        val asBrendan = ek.boss("rival_route_110")!!.teamFor("treecko", "brendan").party.map { it.speciesId }
        val asMay = ek.boss("rival_route_110")!!.teamFor("treecko", "may").party.map { it.speciesId }
        assertTrue(asBrendan.toString(), "minun" in asBrendan || "nidorina" in asBrendan)
        assertTrue(asMay.toString(), "plusle" in asMay || "nidorino" in asMay)
    }

    @Test
    fun `the hack's added battles are mini-bosses, and Wallace comes before Juan`() {
        val order = ek.bosses.map { it.id }
        assertTrue(order.indexOf("wallace_sootopolis_gym") < order.indexOf("juan"))
        assertEquals(BossGroup.GYM_LEADER, ek.boss("wallace_sootopolis_gym")!!.group)
        assertEquals("rain", ek.boss("juan")!!.badge)
        for (id in listOf("red_route_104", "red_route_113", "red_victory_road", "vito_victory_road", "red_trick_house",
                          "steven_trick_house", "shf_meteor_falls")) {
            assertEquals(id, BossGroup.MINI_BOSS, ek.boss(id)!!.group)
        }
        val shf = ek.boss("shf_meteor_falls")!!
        assertTrue(shf.optional && shf.postgame)
        assertEquals(listOf("tentacruel" to 100, "jolteon" to 100), ek.boss("sidney")!!.teamFor(null).party.take(2).map { it.speciesId to it.level })
        val steven = ek.boss("champion")!!.teamFor(null).party.map { it.speciesId }
        assertEquals(listOf("metagross", "starmie", "jirachi", "mewtwo", "aerodactyl", "deoxys"), steven)
    }

    @Test
    fun `mini-bosses cap only under Every boss`() {
        var run = RunEdits.create("r", "", ek.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "treecko", ek, 1, "brendan")
        assertEquals("rival_route_103" to 5, LevelCaps.next(run, ek)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "rival_route_103", 2)
        assertEquals("red_route_104" to 9, LevelCaps.next(run, ek)!!.let { it.boss.id to it.level })
        val gyms = run.copy(ruleset = run.ruleset.copy(levelCaps = LevelCapScope.GYMS_AND_RIVAL))
        // Red is skipped, and so is the optional Rustboro rival: Roxanne's ace is level 15.
        assertEquals("roxanne" to 15, LevelCaps.next(gyms, ek)!!.let { it.boss.id to it.level })
    }

    @Test
    fun `level 100 legendaries, Jirachi for Beldum, and Cave of Origin's linked floors`() {
        fun static(species: String, location: String) =
            ek.specials.first { it.type == SpecialType.STATIC && it.speciesOptions == listOf(species) && it.locationId == location }
        assertEquals(100, static("celebi", "aqua_hideout").level)
        assertEquals(100, static("mewtwo", "aqua_hideout").level)
        assertEquals(100, static("raikou", "new_mauville").level)
        val jirachi = ek.specials.first { it.type == SpecialType.GIFT && it.speciesOptions == listOf("jirachi") }
        assertTrue(jirachi.requires.any { it.token == "flag:champion" })
        assertFalse(ek.specials.any { "beldum" in it.speciesOptions })
        val cave = ek.location("cave_of_origin")!!
        assertTrue(cave.areas.map { it.name }.toString(), cave.areas.map { it.name }.containsAll(listOf("Cave Of Origin B1F", "Cave Of Origin B2F", "Cave Of Origin B3F")))
        // Where the hack's encounter sheet disagrees with the game, the table says so.
        val rod = ek.location("route_104")!!.areas.flatMap { it.wild }.filter { it.method.id == "super_rod" }
        assertTrue(rod.all { "encounter sheet" in (it.notes ?: "") })
        assertEquals(setOf("magikarp", "gyarados"), rod.map { it.speciesId }.toSet())
    }

    @Test
    fun `a nuzlocke app emkaizo save maps its league ids, both rivals' included`() {
        assertEquals(GameId("emerald_kaizo"), NzsavImport.games["emkaizo"])
        assertEquals("rival_rustboro", NzsavImport.bossId("r0", ek))
        assertEquals("rival_rustboro", NzsavImport.bossId("b0", ek))
        assertEquals("rival_lilycove", NzsavImport.bossId("b3", ek))
        assertEquals("red_route_104", NzsavImport.bossId("red1", ek))
        assertEquals("wallace_sootopolis_gym", NzsavImport.bossId("8a", ek))
        assertEquals("juan", NzsavImport.bossId("8b", ek))
        assertEquals("maxie_space_center", NzsavImport.bossId("mtmax3", ek))
        assertEquals("champion", NzsavImport.bossId("c", ek))
    }
}
