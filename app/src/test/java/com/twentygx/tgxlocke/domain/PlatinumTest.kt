package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.model.BossVictory
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Stat
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Platinum is the multi-generation proof of concept: the Gen 4 data runs through the same logic as Gen 3. */
class PlatinumTest {
    private val pt: GameData by lazy { runBlocking { gameDataRepository.load(GameId("platinum")) } }
    private fun run(starter: String = "turtwig"): Run =
        newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = starter, game = pt)
    private fun places(run: Run) = RouteBuilder.build(run, pt).filterIsInstance<RouteEntry.Place>()

    @Test
    fun `Platinum resolves to Gen 4 rules and is a preview`() {
        val g = pt.game
        assertEquals(GameStatus.PREVIEW, g.status)
        assertFalse(g.supported)
        assertEquals("platinum", g.versionGroup)
        val m = g.mechanics
        assertEquals(4, m.generation)
        assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
        assertEquals(DamageFormula.GEN4, m.damageFormula)
        assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
        assertEquals(emptyMap<Stat, String>(), m.badgeBoosts)
        assertEquals("Smogon DPP", m.smogonLabel)
        assertFalse(PokemonType.FAIRY in pt.types)
        assertEquals(listOf("lucas", "dawn"), g.players.map { it.id })
        assertEquals(493, pt.species.size)
    }

    @Test
    fun `the route runs from Twinleaf Town to the League with every boss in between`() {
        val entries = RouteBuilder.build(run(), pt)
        assertEquals("twinleaf_town", entries.first().id)
        val bosses = entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id }
        assertEquals("rival_route_201", bosses.first())
        assertEquals("cynthia", bosses.last())
        assertEquals(29, bosses.size)
        // The starter has its own slot, and Route 201's slot offers every time of day's species.
        val r201 = places(run()).first { it.locationId == "route_201" }
        val wild = r201.slots.first { it.key == "route_201" }.candidates.map { it.speciesId }.toSet()
        assertTrue(wild.containsAll(setOf("starly", "bidoof", "kricketot")))
    }

    @Test
    fun `Route 201's odds are kept per time of day`() {
        val r = run()
        val slot = places(r).first { it.locationId == "route_201" }.slots.first { it.key == "route_201" }
        val kricketot = EncounterOptions.candidates(slot, r, pt).first { it.species.id == "kricketot" }
        assertEquals(10, kricketot.oddsAfterDupes[EncounterTable(EncounterMethod.LAND, listOf("time:morning"))])
        assertEquals(10, kricketot.oddsAfterDupes[EncounterTable(EncounterMethod.LAND, listOf("time:night"))])
        assertNull(kricketot.oddsAfterDupes[EncounterTable(EncounterMethod.LAND, listOf("time:day"))])

        val tables = LocationReference.tables(pt.location("route_201")!!, r, pt).single().methods
        val labels = tables.map { it.conditionLabel(pt.game::nameOf) }
        assertEquals(listOf("Morning", "Day", "Night", "Swarm", "Poké Radar", "With FireRed inserted"), labels)
        // The swarm and the radar wait for the National Dex and the Poké Radar.
        assertTrue(tables.first { it.conditions == listOf("radar") }.locked)
        assertFalse(tables.first { it.conditions == listOf("time:day") }.locked)
    }

    @Test
    fun `lockout - with Zubat and Geodude claimed, Onix in Wayward Cave empties Oreburgh Mine`() {
        // Oreburgh Mine has Geodude, Onix and Zubat only (no water, no rods).
        val r = EncounterEdits.log(run(), "route_203", "zubat", EncounterStatus.CAPTURED, 5).ok()
            .let { EncounterEdits.log(it, "oreburgh_gate", "geodude", EncounterStatus.CAPTURED, 6).ok() }
        val analysis = EncounterLockout.analyse(r, pt)
        assertEquals("onix", analysis.slot("oreburgh_mine")!!.lastFamily)
        assertTrue(analysis.cost("wayward_cave", "onix", pt)!!.emptied.contains("oreburgh_mine"))
        assertFalse(analysis.cost("wayward_cave", "gible", pt)?.emptied.orEmpty().contains("oreburgh_mine"))
    }

    @Test
    fun `the Gen 4 split - Bite hits with Attack, Shadow Ball with Special Attack`() {
        val m = pt.game.mechanics
        assertEquals(MoveCategory.PHYSICAL, m.categoryOf(pt.move("bite")!!))
        assertEquals(MoveCategory.SPECIAL, m.categoryOf(pt.move("shadow_ball")!!))
        assertEquals(MoveCategory.PHYSICAL, m.categoryOf(pt.move("fire_punch")!!))
        fun hit(move: String) = DamageCalc.calculate(
            DamageInput(Combatant(pt.species("luxray")!!, 50, Spread.neutral(m)), Combatant(pt.species("gengar")!!, 50, Spread.neutral(m)), pt.move(move)!!),
            pt,
        ) as DamageOutcome.Calculated
        assertTrue(hit("bite").physical)
        assertFalse(hit("shadow_ball").physical)
        // Luxray's Attack (120) beats its Special Attack (95): physical Bite reads the higher stat.
        assertTrue(hit("bite").attackStat > hit("shadow_ball").attackStat)
    }

    @Test
    fun `level caps start at Barry and reach Roark at 14`() {
        val r = run()
        assertEquals("rival_route_201" to 5, LevelCaps.next(r, pt)!!.let { it.boss.id to it.level })
        val after = r.copy(victories = listOf("rival_route_201", "rival_route_203").associateWith { BossVictory(it, emptyList()) })
        assertEquals("roark" to 14, LevelCaps.next(after, pt)!!.let { it.boss.id to it.level })
        // Barry's team follows the player's starter.
        assertEquals("chimchar", pt.boss("rival_route_201")!!.teamFor("turtwig").party.single().speciesId)
        assertEquals("turtwig", pt.boss("rival_route_201")!!.teamFor("piplup").party.single().speciesId)
    }

    @Test
    fun `natures and abilities are there, and natures are graded on the Gen 4 split`() {
        val luxray = pt.species("luxray")!!
        assertTrue(luxray.abilities.isNotEmpty())
        assertEquals("Rivalry", pt.abilityName(luxray.abilities.first()))
        val best = NatureGrades.bestNatures(pt, "shinx")
        assertTrue(best.isNotEmpty())
        // Luxray hits physically in Gen 4 (Spark, Crunch), so Adamant is among its best.
        assertTrue(best.first { it.first.id == "luxray" }.second.any { it.name == "Adamant" })
    }

    @Test
    fun `Gen 4 evolution methods are worded`() {
        fun text(from: String, to: String) = EvolutionText.method(pt.species(from)!!.evolutions.first { it.to == to }, pt)
        assertEquals("Level up near the Moss Rock", text("eevee", "leafeon"))
        assertEquals("Level up holding Razor Fang at night", text("gligar", "gliscor"))
        assertEquals("Level up knowing Double Hit", text("aipom", "ambipom"))
        assertEquals("Level up with Remoraid in the party", text("mantyke", "mantine"))
        assertEquals("Dawn Stone (female)", text("snorunt", "froslass"))
        assertEquals("Level up in a magnetic field", text("magneton", "magnezone"))
    }
}
