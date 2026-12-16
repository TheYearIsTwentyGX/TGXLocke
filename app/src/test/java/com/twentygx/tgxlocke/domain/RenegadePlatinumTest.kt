package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Renegade Platinum as the app loads it: data/games/renegade_platinum over Platinum, and its Classic
 * variant over that. Gen 4 damage and the per-move split stay; the type chart is Gen 6's, with Fairy.
 */
class RenegadePlatinumTest {
    private fun load(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }
    private val rp by lazy { load("renegade_platinum") }
    private val classic by lazy { load("renegade_platinum_classic") }

    @Test
    fun `both versions are complete hacks of Platinum, with Gen 4 rules and the Fairy chart`() {
        for (d in listOf(rp, classic)) {
            val g = d.game
            assertEquals(GameStatus.COMPLETE, g.status)
            assertTrue(g.id.value, g.supported && g.isHack)
            assertEquals("platinum", g.versionGroup)
            val m = g.mechanics
            assertEquals(4, m.generation)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(DamageFormula.GEN4, m.damageFormula)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
            assertEquals(listOf("lucas", "dawn"), g.players.map { it.id })
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(493, d.species.size)
        }
        assertEquals(GameId("platinum"), rp.game.hack?.base)
        assertEquals(GameId("renegade_platinum"), classic.game.hack?.base)
    }

    @Test
    fun `a run starts with each starter and player, and every boss on the route has a team for it`() {
        val weakTo = mapOf("turtwig" to "piplup", "chimchar" to "turtwig", "piplup" to "chimchar")
        for (starter in listOf("turtwig", "chimchar", "piplup")) for (player in rp.game.players) {
            val run = RunEdits.create("r", "", rp.game.id, Ruleset.Nuzlocke, starter, rp, 1, player.id)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, rp).filterIsInstance<RouteEntry.BossStop>()
            assertEquals("rival_route_201", bosses.first().boss.id)
            assertTrue(bosses.size >= 40)
            for (b in bosses) {
                val team = b.boss.teamFor(starter, player.id)
                assertTrue("${b.boss.id} for $starter/${player.id}", team.party.isNotEmpty())
            }
            // Lucas or Dawn: the other character, with the starter the player's beats.
            val other = rp.boss("lucas_dawn_route_207")!!.teamFor(starter, player.id)
            assertEquals(player.id, other.player)
            assertEquals(starter, other.playerStarter)
            val family = rp.familyOf(weakTo.getValue(starter))
            assertTrue("${player.id} $starter", other.party.any { rp.familyOf(it.speciesId) == family })
        }
    }

    @Test
    fun `the new battles sit in story order, and the League draws one of four teams`() {
        val order = rp.bosses.sortedBy { it.order }.map { it.id }
        assertTrue(order.indexOf("roark") < order.indexOf("cheryl_eterna_forest"))
        assertTrue(order.indexOf("fantina") < order.indexOf("saturn_route_212"))
        assertTrue(order.indexOf("saturn_route_212") < order.indexOf("maylene"))
        val roark = rp.boss("roark")!!.teamFor(null)
        assertEquals(6, roark.party.size)
        assertEquals("cranidos" to 16, roark.party.last().let { it.speciesId to it.level })
        assertEquals(16, rp.boss("roark")!!.levelCap(null))
        val cynthia = rp.boss("cynthia")!!
        assertEquals(4, cynthia.variants.size)
        assertEquals(78, cynthia.levelCap(null))
        assertTrue(cynthia.variants.all { v -> v.party.any { it.speciesId == "garchomp" && it.level == 78 } })
    }

    @Test
    fun `Route 201 offers the hack's table, and lockout runs over the whole route`() {
        val run = newRun(Ruleset.Nuzlocke, starter = "piplup", game = rp)
        val route = RouteBuilder.build(run, rp)
        val r201 = route.filterIsInstance<RouteEntry.Place>().first { it.locationId == "route_201" }
        val candidates = EncounterOptions.candidates(r201.slots.first { it.key == "route_201" }, run, rp).map { it.species.id }.toSet()
        assertTrue(candidates.containsAll(setOf("starly", "bidoof", "pidgey", "nidoran_m", "nidoran_f")))
        val analysis = EncounterLockout.analyse(run, rp, route)
        assertTrue("${analysis.openSlots} ${analysis.maxEncounters}", analysis.openSlots > 50 && analysis.maxEncounters > 50)
    }

    @Test
    fun `damage keeps Gen 4's per-move split under the Fairy chart`() {
        fun hit(attacker: String, defender: String, move: String) =
            DamageCalc.calculate(DamageInput(Combatant(rp.species(attacker)!!, 50), Combatant(rp.species(defender)!!, 50), rp.move(move)!!), rp)
        val moonblast = hit("clefable", "garchomp", "moonblast") as DamageOutcome.Calculated
        assertEquals(2.0, moonblast.effectiveness, 0.0)
        assertFalse(moonblast.physical)
        val dragon = hit("garchomp", "clefable", "dragon_claw") as DamageOutcome.Calculated
        assertEquals(0.0, dragon.effectiveness, 0.0)
        assertTrue(dragon.rolls.all { it == 0 })
        // Gen 4's split: Fire Punch is physical, Shadow Ball special, whatever their types.
        assertTrue((hit("infernape", "togekiss", "fire_punch") as DamageOutcome.Calculated).physical)
        assertFalse((hit("gengar", "clefable", "shadow_ball") as DamageOutcome.Calculated).physical)
        assertEquals(MoveCategory.PHYSICAL, rp.game.mechanics.categoryOf(rp.move("play_rough")!!))
        // Only Fairy is new to the chart: Steel still resists Ghost and Dark, as in Gen 4.
        assertEquals(0.5, rp.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
        assertEquals(0.5, rp.effectiveness(PokemonType.DARK, listOf(PokemonType.STEEL)), 0.0)
        // Clefairy is Fairy in both versions, so Poison hits it for 2.
        for (d in listOf(rp, classic)) {
            assertEquals(listOf(PokemonType.FAIRY), d.species("clefairy")!!.types)
            assertEquals(2.0, d.effectiveness(PokemonType.POISON, d.species("clefairy")!!.types), 0.0)
        }
    }

    @Test
    fun `Classic keeps Ultra Sun's stats and types where Complete changes them`() {
        assertEquals(listOf(PokemonType.BUG, PokemonType.ELECTRIC), rp.species("volbeat")!!.types)
        assertEquals(listOf(PokemonType.BUG), classic.species("volbeat")!!.types)
        assertEquals(rp.bosses.map { it.id }, classic.bosses.map { it.id })
    }

    @Test
    fun `the changed evolutions read in words, and the gifts are in place`() {
        fun how(from: String, to: String) = EvolutionText.method(rp.species(from)!!.evolutions.first { it.to == to }, rp)
        assertTrue(how("kadabra", "alakazam").contains("36"))
        assertTrue(how("feebas", "milotic").contains("Prism Scale"))
        assertTrue(how("eevee", "glaceon").contains("Ice Stone"))
        val eevee = rp.specials.first { it.id == "gift_eevee" }
        assertEquals(SpecialType.GIFT, eevee.type)
        assertEquals("twinleaf_town", eevee.locationId)
        assertTrue(Movesets.forSpecies(rp, "turtwig").isNotEmpty())
    }

    @Test
    fun `a nuzlocke app renplat save maps the League teams, Lucas and the new battles`() {
        assertEquals(GameId("renegade_platinum"), NzsavImport.games["renplat"])
        assertEquals("roark", NzsavImport.bossId("1", rp))
        assertEquals("aaron", NzsavImport.bossId("e1b", rp))
        assertEquals("cynthia", NzsavImport.bossId("cc", rp))
        assertEquals("lucas_dawn_route_207", NzsavImport.bossId("d1", rp))
        assertEquals("lucas_dawn_route_207", NzsavImport.bossId("l1", rp))
        assertEquals("saturn_route_212", NzsavImport.bossId("sat1", rp))
        assertEquals("cyrus_distortion_world", NzsavImport.bossId("cyr4", rp))
        assertNull(NzsavImport.bossId("cyr3", rp))
    }
}
