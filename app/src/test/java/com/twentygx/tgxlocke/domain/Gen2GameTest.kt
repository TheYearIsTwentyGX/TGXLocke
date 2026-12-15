package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SpecialTreatment
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.logic.WhereToFind
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterConditions
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Gold, Silver and Crystal end to end, from the JSON the decomps built. */
class Gen2GameTest {
    private val games: Map<String, GameData> by lazy {
        listOf("gold", "silver", "crystal").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val gold get() = games.getValue("gold")
    private val crystal get() = games.getValue("crystal")

    private val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true)

    private fun route(run: Run, d: GameData) = RouteBuilder.build(run, d)
    private fun slot(run: Run, d: GameData, key: String) =
        route(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    @Test
    fun `each game resolves to Gen 2 rules, with no natures or abilities`() {
        val groups = mapOf("gold" to "gold_silver", "silver" to "gold_silver", "crystal" to "crystal")
        for ((id, d) in games) {
            val m = d.game.mechanics
            assertEquals(id, groups[id], d.game.versionGroup)
            assertEquals(2, m.generation)
            assertEquals(StatModel.GEN2_DV, m.statModel)
            assertEquals(CategorySplit.BY_TYPE, m.categorySplit)
            assertEquals(DamageFormula.GEN2, m.damageFormula)
            assertEquals(TypeChartEra.GEN2_5, m.typeChart)
            assertFalse(id, m.natures || m.abilities)
            assertTrue(id, m.genders && m.heldItems)
            assertEquals("Smogon GSC", m.smogonLabel)
            assertTrue(PokemonType.DARK in d.types && PokemonType.STEEL in d.types)
            assertFalse(PokemonType.FAIRY in d.types)
            assertEquals("route_34", m.breeding?.locationId)
            assertEquals(Stat.ATK to "zephyr", m.badgeBoosts.entries.first { it.key == Stat.ATK }.toPair())
            assertEquals(setOf("chikorita", "cyndaquil", "totodile"), d.starters.toSet())
        }
        // Only Crystal lets the player pick who they are.
        assertEquals(listOf("Chris", "Kris"), crystal.game.players.map { it.name })
        assertTrue(gold.game.players.isEmpty())
    }

    @Test
    fun `every starter gets the full line, in timeline order, with every boss`() {
        for ((id, d) in games) for (starter in d.starters) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d)
            val entries = route(run, d)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$id/$starter: line out of order", orders.sorted(), orders)
            assertEquals("$id/$starter", d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val places = entries.filterIsInstance<RouteEntry.Place>()
            assertEquals("$id/$starter: a place twice", places.size, places.map { it.id }.toSet().size)
            val keys = places.flatMap { p -> p.slots.map { it.key } }
            assertEquals("$id/$starter: slot keys collide", keys.size, keys.toSet().size)
            // Every wild location is on the line, Kanto included.
            val wild = d.locations.filter { l -> l.areas.any { it.wild.isNotEmpty() } }.map { it.id }.toSet()
            assertTrue("$id/$starter: ${wild - places.map { it.id }.toSet()}", places.map { it.id }.containsAll(wild))
            assertEquals(RouteBuilder.STARTER_KEY, keys.first())
        }
        val ids = route(newRun(starter = "cyndaquil", game = gold), gold).map { it.id }
        assertEquals(listOf("new_bark_town", "route_29", "cherrygrove_city", "route_30"), ids.filterNot { it.startsWith("boss:") }.take(4))
        // Routes 26 and 27 lead to the League; Kanto comes after Lance.
        assertTrue(ids.indexOf("route_26") < ids.indexOf("boss:will"))
        assertTrue("route_1" in ids && ids.indexOf("boss:lance") < ids.indexOf("route_1"))
        assertEquals("boss:red", ids.filter { it.startsWith("boss:") }.last())
    }

    @Test
    fun `the rival's team follows the player's starter`() {
        // The rival steals the starter strong against the player's.
        val rivalHas = mapOf("chikorita" to "cyndaquil", "cyndaquil" to "totodile", "totodile" to "chikorita")
        for ((id, d) in games) for (starter in d.starters) {
            val run = newRun(starter = starter, game = d)
            val rivals = route(run, d).filterIsInstance<RouteEntry.BossStop>().map { it.boss }.filter { it.group == BossGroup.RIVAL && it.id.startsWith("rival_") }
            assertEquals(id, 7, rivals.size)
            val theirs = d.species.filter { d.familyOf(it.id) == rivalHas.getValue(starter) }.map { it.id }.toSet()
            rivals.forEach { boss ->
                val team = boss.teamFor(run.starter)
                assertEquals("$id ${boss.id}", starter, team.playerStarter)
                assertTrue("$id ${boss.id} vs $starter", team.party.any { it.speciesId in theirs })
            }
        }
    }

    @Test
    fun `level caps walk Falkner, then Whitney`() {
        for ((id, d) in games) {
            var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "totodile", d)
            assertEquals(id, "falkner" to 9, LevelCaps.next(run, d)!!.let { it.boss.id to it.level })
            run = RunEdits.beatBoss(run, "falkner", 2)
            run = RunEdits.beatBoss(run, "bugsy", 3)
            assertEquals(id, "whitney" to 20, LevelCaps.next(run, d)!!.let { it.boss.id to it.level })
        }
    }

    @Test
    fun `Route 29 offers the day table by day and Hoothoot at night, each with its own odds`() {
        val run = newRun(game = gold, starter = "chikorita")
        val slot = slot(run, gold, "route_29")
        val candidates = EncounterOptions.candidates(slot, run, gold).associateBy { it.species.id }
        val morning = EncounterTable(EncounterMethod.LAND, listOf("time:morning"))
        val night = EncounterTable(EncounterMethod.LAND, listOf("time:night"))
        assertEquals(55, candidates.getValue("pidgey").oddsAfterDupes[morning])
        assertNull(candidates.getValue("pidgey").oddsAfterDupes[night])
        assertEquals(85, candidates.getValue("hoothoot").oddsAfterDupes[night])
        assertEquals(listOf("Grass or cave, Night"), candidates.getValue("hoothoot").options.map { it.label }.distinct())
        assertEquals(15, candidates.getValue("rattata").oddsAfterDupes[night])

        // Pidgey is a dupe once caught: the morning table re-weighs without it.
        val caught = EncounterEdits.log(run, "route_46", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        val after = EncounterOptions.candidates(slot(caught, gold, "route_29"), caught, gold).associateBy { it.species.id }
        assertTrue(after.getValue("pidgey").isDupe)
        assertEquals(89, after.getValue("sentret").oddsAfterDupes[morning])
    }

    @Test
    fun `the place screen labels each time of day's table`() {
        val tables = LocationReference.tables(gold.location("route_29")!!, newRun(game = gold, starter = "chikorita"), gold)
        val land = tables.single().methods.filter { it.method == EncounterMethod.LAND }
        assertEquals(listOf("Morning", "Day", "Night"), land.map { it.conditionLabel(gold.game::nameOf) })
        assertEquals(listOf("hoothoot", "rattata"), land.last().rows.map { it.species.id })
        val headbutt = tables.single().methods.filter { it.method == EncounterMethod("headbutt") }.map { it.conditionLabel(gold.game::nameOf) }
        assertEquals(listOf(null, "Rare tree"), headbutt)
        assertEquals("Grass or cave, Night", land.last().table.label)
        // The Pokémon page names the table too.
        val hoothoot = WhereToFind.of(gold, "hoothoot").wild.filter { it.locationId == "route_29" }
        assertEquals(listOf("Grass or cave, Night"), hoothoot.map { it.label })
        assertTrue(WhereToFind.of(gold, "heracross").wild.any { it.label == "Headbutt, Rare tree" })
        // The picker orders a method's tables the way the day runs, the default table first.
        val order = listOf(listOf("time:night"), listOf("time:day"), emptyList(), listOf("time:morning")).sortedBy(EncounterConditions::sortKey)
        assertEquals(listOf(emptyList(), listOf("time:morning"), listOf("time:day"), listOf("time:night")), order)
    }

    @Test
    fun `Gold and Silver differ in their exclusives, Crystal in its tables`() {
        fun wild(d: GameData) = d.locations.flatMap { l -> l.areas.flatMap { a -> a.wild.map { it.speciesId } } }.toSet()
        val g = wild(gold)
        val s = wild(games.getValue("silver"))
        assertTrue("spinarak" in g && "spinarak" !in s)
        assertTrue("ledyba" in s && "ledyba" !in g)
        assertTrue("teddiursa" in g && "phanpy" in s)
        // Crystal changed the tables: Hoppip on Route 29, and no Mareep in the wild.
        val c = LocationReference.tables(crystal.location("route_29")!!, null, crystal).single().methods
        assertTrue(c.any { m -> m.rows.any { it.species.id == "hoppip" } })
        assertFalse("mareep" in wild(crystal))
    }

    @Test
    fun `the Bug-Catching Contest gets its own slot, with the contest's odds`() {
        for ((id, d) in games) {
            val contest = d.specials.single { it.type == SpecialType.BUG_CONTEST }
            assertEquals(id, "national_park", contest.locationId)
            assertEquals(SpecialTreatment.OWN_SLOT, LocationReference.treatment(contest, Ruleset.Nuzlocke))
            val run = newRun(game = d, starter = "totodile")
            val slot = slot(run, d, "special:${contest.choiceGroup ?: contest.id}")
            val candidates = EncounterOptions.candidates(slot, run, d).associateBy { it.species.id }
            assertEquals(contest.pool.map { it.speciesId }.toSet(), candidates.keys)
            assertEquals(100, contest.pool.sumOf { it.rate })
            val scyther = contest.pool.single { it.speciesId == "scyther" }
            assertEquals(scyther.rate, candidates.getValue("scyther").options.single().rate)
            assertEquals(scyther.minLevel, candidates.getValue("scyther").options.single().minLevel)
        }
    }

    @Test
    fun `a Gen 2 damage roll uses DVs, the by-type split and the 217 to 255 spread`() {
        // Bite is Dark, which is special until Gen 4.
        assertEquals(MoveCategory.SPECIAL, gold.game.mechanics.categoryOf(gold.move("bite")!!))
        assertEquals(MoveCategory.PHYSICAL, gold.game.mechanics.categoryOf(gold.move("steel_wing")!!))
        // Level 20 Quilava's Ember into level 20 Bayleef, both with DVs of 8 and no stat experience:
        // SpA and SpD are (80+8)*2*20/100+5 = 40; base damage (10*40*40/40)/50+2 = 10; STAB 15; ×2 = 30.
        val quilava = Combatant(gold.species("quilava")!!, 20, Spread(8, 0))
        val bayleef = Combatant(gold.species("bayleef")!!, 20, Spread(8, 0))
        val r = DamageCalc.calculate(DamageInput(quilava, bayleef, gold.move("ember")!!), gold) as DamageOutcome.Calculated
        assertFalse(r.physical)
        assertEquals(40, r.attackStat)
        assertEquals(40, r.defenseStat)
        assertEquals(39, r.rolls.size)
        assertEquals(30 * 217 / 255, r.rolls.first())
        assertEquals(30, r.rolls.last())
    }

    @Test
    fun `lockout - Rattata on Route 29 leaves Sprout Tower down to Gastly`() {
        val run = EncounterEdits.log(newRun(game = gold, starter = "totodile"), "route_29", "rattata", EncounterStatus.CAPTURED, 2).ok()
        val analysis = EncounterLockout.analyse(run, gold)
        assertEquals("gastly", analysis.slot("sprout_tower")!!.lastFamily)
        // Gastly anywhere else would now empty Sprout Tower.
        val cost = analysis.cost("tin_tower", "gastly", gold)
        assertNotNull(cost)
        assertTrue(cost!!.emptied.contains("sprout_tower"))
    }

    @Test
    fun `a Crystal nuzlocke app save maps places, the contest and Rocket executives`() {
        val text = javaClass.getResourceAsStream("/nzsav/crystal-synthetic.nzsav")!!.readBytes().decodeToString()
        assertEquals(GameId("crystal"), NzsavImport.gameOf(text))
        assertEquals(GameId("gold"), NzsavImport.gameOf("""{"__meta":{"game":"gold"}}"""))
        assertEquals(GameId("silver"), NzsavImport.gameOf("""{"__meta":{"game":"silv"}}"""))
        val result = NzsavImport.import(text, crystal, "imported", now = 99)
        assertEquals(emptyList<String>(), result.report)
        val run = result.run
        assertEquals("cyndaquil", run.starter)
        assertEquals("hoothoot", run.encounter("route_29")!!.speciesId)
        assertEquals("gastly", run.encounter("sprout_tower")!!.speciesId)
        assertEquals(EncounterStatus.DEAD, run.encounter("route_30")!!.status)
        assertEquals(setOf("rival_cherrygrove", "falkner", "bugsy", "whitney", "executive_rocket_hq_b3f"), run.victories.keys)
    }
}
