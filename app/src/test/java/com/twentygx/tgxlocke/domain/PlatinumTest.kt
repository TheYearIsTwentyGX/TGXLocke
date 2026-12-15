package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.StoryTiming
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
import com.twentygx.tgxlocke.domain.model.EncounterConditions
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
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.Stat
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Platinum, the first Gen 4 game: its data runs through the same logic as Gen 3. */
class PlatinumTest {
    private val pt: GameData by lazy { runBlocking { gameDataRepository.load(GameId("platinum")) } }
    private fun run(starter: String = "turtwig"): Run =
        newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = starter, game = pt)
    private fun places(run: Run) = RouteBuilder.build(run, pt).filterIsInstance<RouteEntry.Place>()

    @Test
    fun `Platinum resolves to Gen 4 rules and is complete`() {
        val g = pt.game
        assertEquals(GameStatus.COMPLETE, g.status)
        assertTrue(g.supported)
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

        // Radar and dual-slot tables are opt-in: a default run leaves them out.
        fun labels(run: Run?) = LocationReference.tables(pt.location("route_201")!!, run, pt).single().methods.map { it.conditionLabel(pt.game::nameOf) }
        assertEquals(listOf("Morning", "Day", "Night", "Swarm"), labels(r))
        val optIn = r.copy(ruleset = r.ruleset.copy(radarAndDualSlot = true))
        val all = listOf("Morning", "Day", "Night", "Swarm", "Poké Radar", "With FireRed inserted")
        assertEquals(all, labels(optIn))
        assertEquals(all, labels(null)) // the reference without a run shows everything
        // The swarm and the radar wait for the National Dex and the Poké Radar.
        val tables = LocationReference.tables(pt.location("route_201")!!, optIn, pt).single().methods
        assertTrue(tables.first { it.conditions == listOf("radar") }.locked)
        assertFalse(tables.first { it.conditions == listOf("time:day") }.locked)
    }

    @Test
    fun `radar and dual-slot species join a place's slot only when the ruleset opts in`() {
        fun candidates(run: Run) = places(run).flatMap { p -> p.slots.flatMap { it.candidates } }
        val off = candidates(run())
        assertTrue(off.none { o -> o.conditions.any { it == "radar" || it.startsWith("dual_slot:") } })
        val on = candidates(run().let { it.copy(ruleset = it.ruleset.copy(radarAndDualSlot = true)) })
        assertTrue(on.any { "radar" in it.conditions })
        assertTrue(on.any { o -> o.conditions.any { it.startsWith("dual_slot:") } })
        // Route 203 gains radar-only species with the toggle and loses none.
        fun route203(cands: List<com.twentygx.tgxlocke.domain.logic.EncounterOption>) = cands.map { it.speciesId }.toSet()
        val r203Off = route203(places(run()).first { it.locationId == "route_203" }.slots.flatMap { it.candidates })
        val r203On = route203(places(run().let { it.copy(ruleset = it.ruleset.copy(radarAndDualSlot = true)) }).first { it.locationId == "route_203" }.slots.flatMap { it.candidates })
        assertEquals(setOf<String>(), r203Off - r203On)
        assertTrue((r203On - r203Off).isNotEmpty())
    }

    @Test
    fun `trainer natures, genders and abilities follow the Gen 4 personality`() {
        // TrainerData_BuildParty: Roark is trainer 246 of class 62; the PIDs are pinned in tools/data/tests/test_gen4_trainers.py.
        val roark = pt.boss("roark")!!.teamFor(null).party
        assertEquals(listOf("lax", "bold", "jolly"), roark.map { it.nature })
        assertEquals(listOf("male", "male", "male"), roark.map { it.gender })
        assertEquals(listOf("rock_head", "rock_head", "mold_breaker"), roark.map { it.ability })
        assertEquals(6, roark.first().iv)
        // Every trainer is there, not only bosses, and every boss Pokémon has a nature.
        assertTrue(pt.trainers.size > 500)
        assertTrue(pt.bosses.all { b -> b.variants.all { v -> v.party.all { it.nature != null && it.ability != null } } })
        assertEquals("Barry", pt.trainers.first { it.id == "rival_route_201_piplup" }.name)
    }

    @Test
    fun `honey trees, daily Pokémon and Feebas are tables of their own`() {
        val r = run()
        val route205 = LocationReference.tables(pt.location("route_205")!!, null, pt).first { it.area.id == "route_205_south" }.methods
        val honey = route205.filter { it.method == EncounterMethod("honey_tree") }
        assertEquals(listOf(emptyList(), listOf("munchlax_tree")), honey.map { it.conditions })
        assertEquals(listOf("combee", "burmy", "wurmple", "cherubi", "aipom", "heracross"), honey.first().rows.map { it.species.id })
        assertTrue(honey.last().rows.any { it.species.id == "munchlax" })
        assertEquals("Munchlax tree", EncounterConditions.label(honey.last().conditions))
        // The Great Marsh's daily pool changes with the National Pokédex.
        val marsh = LocationReference.tables(pt.location("great_marsh")!!, null, pt).flatMap { it.methods }
        assertTrue(marsh.first { it.conditions == listOf("daily:great_marsh") }.requires.none { it.token == "flag:national_dex" })
        assertTrue(marsh.first { it.conditions == listOf("daily:great_marsh", "story:national_dex") }.requires.any { it.token == "flag:national_dex" })
        assertEquals("Daily: Great Marsh, National Pokédex", marsh.first { it.conditions.size == 2 }.conditionLabel(pt.game::nameOf))
        // Feebas: a Mt. Coronet B1F variant reached by fishing.
        val coronet = pt.location("mt_coronet")!!.areas.first { it.id == "mt_coronet_b1f" }
        assertTrue(coronet.wild.any { it.speciesId == "feebas" && it.method.isRod })
    }

    @Test
    fun `Team Galactic's battles gate the places behind them`() {
        val r = run()
        val forest = pt.location("eterna_forest")!!.requires
        assertEquals(listOf("boss:mars_valley_windworks"), Gates.missing(forest, r, pt).map { it.token }.filter { it.startsWith("boss:") })
        assertEquals("Beat Commander Mars (Valley Windworks)", pt.requirementLabel(com.twentygx.tgxlocke.domain.model.Requirement("boss:mars_valley_windworks")))
        val beaten = r.copy(victories = mapOf("mars_valley_windworks" to BossVictory("mars_valley_windworks", emptyList())))
        assertTrue(Gates.missing(forest, beaten, pt).none { it.kind == "boss" })
        // StoryTiming words the gate by the boss it waits for.
        assertEquals(pt.boss("mars_valley_windworks")!!.order, StoryTiming.of(pt).position(com.twentygx.tgxlocke.domain.model.Requirement("boss:mars_valley_windworks")))
        // Uxie and Azelf wait for the Distortion World; Cycling Road for the Bicycle.
        assertEquals(listOf("boss:cyrus_distortion_world"), pt.specials.first { it.id == "static_uxie" }.requires.filter { it.kind == "boss" }.map { it.token })
        assertTrue(pt.location("route_206")!!.requires.any { it.token == "item:bicycle" })
    }

    @Test
    fun `roamers, trades, fossils, event-only statics, items and tutors`() {
        val sp = pt.specials
        assertEquals(setOf("mesprit", "cresselia", "articuno", "zapdos", "moltres"), sp.filter { it.type == SpecialType.ROAMER }.flatMap { it.speciesOptions }.toSet())
        assertEquals(setOf("abra", "chatot", "haunter", "magikarp"), sp.filter { it.type == SpecialType.TRADE }.flatMap { it.speciesOptions }.toSet())
        assertEquals(7, sp.count { it.type == SpecialType.FOSSIL })
        assertEquals(setOf("darkrai", "shaymin", "arceus"), sp.filter { it.eventOnly }.flatMap { it.speciesOptions }.toSet())
        assertFalse(pt.species("arceus")!!.obtainable)
        // Every TM and HM has a placement except the three only Battle Points buy.
        val placed = pt.itemLocations.map { it.itemId }.toSet()
        assertEquals(setOf("tm08", "tm61", "tm73"), pt.machines.keys - placed)
        assertTrue(pt.itemLocations.any { it.itemId == "tm76" && it.hint == "Received TM76 from Roark" })
        assertTrue(pt.itemLocations.any { it.method == com.twentygx.tgxlocke.domain.model.ItemMethod.GAME_CORNER })
        // Shard tutors on Route 212, plus Draco Meteor.
        val tutors = pt.tutors.filter { it.locationId == "route_212" }
        assertTrue(tutors.any { it.moveId == "thunder_punch" && it.notes!!.contains("Red Shard") })
        assertTrue(pt.tutors.any { it.moveId == "draco_meteor" && "garchomp" in it.species })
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
