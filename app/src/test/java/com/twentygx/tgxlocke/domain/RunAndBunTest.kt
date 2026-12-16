package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryTiming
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
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Run & Bun as the app loads it: data/games/run_and_bun over Emerald. Gen 8 rules (the per-move split,
 * Fairy, 1.5x crits, no EVs), Sinnoh starters, the hack's own wild tables and every documented team,
 * with the level caps its Mechanic Changes document lists.
 */
class RunAndBunTest {
    private val rb by lazy { runBlocking { gameDataRepository.load(GameId("run_and_bun")) } }
    private val starters = listOf("turtwig", "chimchar", "piplup")

    @Test
    fun `a complete hack of Emerald, with Gen 8 rules`() {
        val g = rb.game
        assertEquals(GameStatus.COMPLETE, g.status)
        assertTrue(g.supported && g.isHack)
        assertEquals(GameId("emerald"), g.hack?.base)
        assertEquals("emerald", g.versionGroup)
        val m = g.mechanics
        assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
        assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
        assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
        assertEquals(1.5, m.critMultiplier, 0.0)
        assertEquals(0, m.maxEv)
        assertTrue(m.badgeBoosts.isEmpty())
        assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
        assertTrue(PokemonType.FAIRY in rb.types)
        assertEquals(starters, rb.starters)
        assertEquals(listOf("brendan", "may"), g.players.map { it.id })
        for (id in listOf("zygarde_10", "kubfu", "urshifu_rapid_strike_style", "goodra_hisuian", "wyrdeer")) assertNotNull(id, rb.species(id))
    }

    @Test
    fun `a run starts with each starter and player, and every boss on the route has a team for it`() {
        // May leads the Hoenn starter that beats yours (nuzlocke.app's emrunbun league, r0).
        val rival = mapOf("turtwig" to "torchic", "chimchar" to "mudkip", "piplup" to "treecko")
        for (starter in starters) for (player in rb.game.players) {
            val run = RunEdits.create("r", "", rb.game.id, Ruleset.Nuzlocke, starter, rb, 1, player.id)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, rb).filterIsInstance<RouteEntry.BossStop>()
            assertEquals("rival_route_103", bosses.first().boss.id)
            assertEquals("champion", bosses.last().boss.id)
            assertEquals(rb.bosses.size, bosses.size)
            for (b in bosses) assertTrue("${b.boss.id} for $starter/${player.id}", b.boss.teamFor(starter, player.id).party.isNotEmpty())
            val first = rb.boss("rival_route_103")!!.teamFor(starter, player.id)
            assertEquals(starter, first.playerStarter)
            assertEquals(listOf(rival.getValue(starter) to 5), first.party.map { it.speciesId to it.level })
        }
    }

    @Test
    fun `bosses follow the hack's order, with exact sets, doubles and the League's choice`() {
        val order = rb.bosses.sortedBy { it.order }.map { it.id }
        assertTrue(order.indexOf("brawly") < order.indexOf("roxanne"))
        assertTrue(order.indexOf("tate_and_liza") < order.indexOf("maxie_space_center"))
        assertTrue(order.indexOf("juan") < order.indexOf("sidney"))
        assertEquals("brawly", rb.badges.first().bossId)
        val roxanne = rb.boss("roxanne")!!.teamFor(null)
        assertEquals(listOf("bisharp", "zygarde_10", "aurorus", "carracosta", "lunatone", "solrock"), roxanne.party.map { it.speciesId })
        val bisharp = roxanne.party.first()
        assertEquals(listOf("iron_head", "knock_off", "brick_break", "grass_knot"), bisharp.moveIds)
        assertEquals("focus_sash", bisharp.heldItem)
        assertEquals("naive", bisharp.nature)
        assertEquals("defiant", bisharp.ability)
        assertEquals(31, bisharp.iv)
        assertTrue(rb.boss("flannery")!!.teamFor(null).doubleBattle)
        val spaceCenter = rb.boss("maxie_space_center")!!
        assertTrue(spaceCenter.teamFor(null).doubleBattle)
        assertTrue(spaceCenter.notes.joinToString(), spaceCenter.notes.any { "Steven" in it })
        // Each Elite Four member has a singles team and an optional doubles team.
        assertFalse(rb.boss("sidney")!!.optional)
        assertTrue(rb.boss("sidney_doubles")!!.optional)
        assertTrue(rb.boss("sidney_doubles")!!.notes.any { "at least two" in it })
    }

    @Test
    fun `caps are the Mechanic Changes list, and the next cap moves as bosses fall`() {
        assertEquals(25, rb.boss("roxanne")!!.levelCap(null))
        assertEquals(21, rb.boss("brawly")!!.levelCap(null))
        // The document's caps, not the parties' highest levels: Tate & Liza's ace is 86, the cap 85; the League's 100, the cap 99.
        assertEquals(85, rb.boss("tate_and_liza")!!.levelCap(null))
        assertEquals(99, rb.boss("champion")!!.levelCap(null))
        var run = RunEdits.create("r", "", rb.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "piplup", rb, 1)
        assertEquals("rival_route_103", LevelCaps.next(run, rb)!!.boss.id)
        assertEquals(12, LevelCaps.next(run, rb)!!.level)  // the first listed cap, Route 104's Aqua Grunt, holds until then
        for (id in listOf("rival_route_103", "grunt_route_104", "grunt_museum_1", "grunt_museum_2")) run = RunEdits.beatBoss(run, id, 2)
        assertEquals(LevelCaps.next(run, rb)!!.boss.id to 21, LevelCaps.next(run, rb)!!.let { it.boss.id to it.level })
        assertEquals("brawly", LevelCaps.next(run, rb)!!.boss.id)
    }

    @Test
    fun `Route 101 offers the hack's table, the rods are gone, and lockout runs over the whole route`() {
        val run = newRun(Ruleset.Nuzlocke, starter = "turtwig", game = rb)
        val route = RouteBuilder.build(run, rb)
        val r101 = route.filterIsInstance<RouteEntry.Place>().first { it.locationId == "route_101" }
        val candidates = EncounterOptions.candidates(r101.slots.first { it.key == "route_101" }, run, rb).map { it.species.id }.toSet()
        assertTrue(candidates.toString(), candidates.containsAll(setOf("lillipup", "bunnelby", "buneary", "zigzagoon_galarian", "litleo")))
        val methods = rb.locations.flatMap { l -> l.areas.flatMap { a -> a.wild.map { it.method.id } } }.toSet()
        assertFalse("old_rod" in methods || "good_rod" in methods)
        assertTrue("super_rod" in methods)
        val analysis = EncounterLockout.analyse(run, rb, route)
        assertTrue("${analysis.openSlots} ${analysis.maxEncounters}", analysis.openSlots > 50 && analysis.maxEncounters > 50)
    }

    @Test
    fun `damage uses the per-move split under the Fairy chart`() {
        fun hit(attacker: String, defender: String, move: String) =
            DamageCalc.calculate(DamageInput(Combatant(rb.species(attacker)!!, 50), Combatant(rb.species(defender)!!, 50), rb.move(move)!!), rb)
        val moonblast = hit("clefable", "dragonite", "moonblast") as DamageOutcome.Calculated
        assertEquals(2.0, moonblast.effectiveness, 0.0)
        assertFalse(moonblast.physical)
        val dragon = hit("dragonite", "clefable", "dragon_claw") as DamageOutcome.Calculated
        assertTrue(dragon.rolls.all { it == 0 })
        // Emerald's type split is gone: Fire Punch is physical, Shadow Ball special, Crunch physical.
        assertTrue((hit("blaziken", "sceptile", "fire_punch") as DamageOutcome.Calculated).physical)
        assertFalse((hit("gengar", "alakazam", "shadow_ball") as DamageOutcome.Calculated).physical)
        assertTrue((hit("mightyena", "alakazam", "crunch") as DamageOutcome.Calculated).physical)
        // Crits are 1.5x.
        val plain = hit("swampert", "blaziken", "waterfall") as DamageOutcome.Calculated
        val crit = DamageCalc.calculate(
            DamageInput(Combatant(rb.species("swampert")!!, 50), Combatant(rb.species("blaziken")!!, 50), rb.move("waterfall")!!, critical = true), rb,
        ) as DamageOutcome.Calculated
        assertEquals(plain.rolls.max() * 1.5, crit.rolls.max().toDouble(), 2.0)
        assertEquals(1.0, rb.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
        assertEquals(listOf(PokemonType.FAIRY), rb.species("clefairy")!!.types)
    }

    @Test
    fun `the changed evolutions read in words, and the gifts sit in story order`() {
        fun how(from: String, to: String) = EvolutionText.method(rb.species(from)!!.evolutions.first { it.to == to }, rb)
        assertTrue(how("kadabra", "alakazam"), how("kadabra", "alakazam").contains("36"))
        assertTrue(how("haunter", "gengar"), how("haunter", "gengar").contains("40"))
        assertTrue(how("feebas", "milotic"), how("feebas", "milotic").contains("Prism Scale"))
        val castform = rb.specials.first { it.type == SpecialType.GIFT && it.speciesOptions == listOf("castform") }
        assertEquals("route_119", castform.locationId)
        assertEquals(25, castform.level)
        assertEquals(8, rb.specials.count { it.type == SpecialType.GAME_CORNER })
        assertEquals(7, rb.specials.count { it.type == SpecialType.ROAMER })
        // The roamers open after Archie at the Seafloor Cavern, before Juan.
        val timing = StoryTiming.of(rb)
        val roamer = rb.specials.first { it.type == SpecialType.ROAMER }
        assertEquals(rb.boss("archie_seafloor_cavern")!!.order, timing.position(roamer.locationId, roamer.requires))
        assertTrue(timing.position(roamer.locationId, roamer.requires)!! < rb.boss("juan")!!.order)
    }

    @Test
    fun `a nuzlocke app emrunbun save maps every league id`() {
        assertEquals(GameId("run_and_bun"), NzsavImport.games["emrunbun"])
        assertEquals("brawly", NzsavImport.bossId("1", rb))
        assertEquals("roxanne", NzsavImport.bossId("2", rb))
        assertEquals("tate_and_liza", NzsavImport.bossId("7", rb))
        assertEquals("sidney_doubles", NzsavImport.bossId("ed1", rb))
        assertEquals("maxie_space_center", NzsavImport.bossId("mg3", rb))
        assertEquals("champion", NzsavImport.bossId("ec", rb))
    }
}
