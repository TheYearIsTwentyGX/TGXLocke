package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Gates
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
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** HeartGold and SoulSilver end to end, from the JSON pokeheartgold built. */
class HeartGoldSoulSilverTest {
    private val games: Map<String, GameData> by lazy {
        listOf("heartgold", "soulsilver").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val hg get() = games.getValue("heartgold")
    private val ss get() = games.getValue("soulsilver")

    private val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true)

    private fun route(run: Run, d: GameData) = RouteBuilder.build(run, d)
    private fun slot(run: Run, d: GameData, key: String) =
        route(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    @Test
    fun `both games resolve to Gen 4 rules and are complete`() {
        for ((id, d) in games) {
            val g = d.game
            assertEquals(id, GameStatus.COMPLETE, g.status)
            assertTrue(id, g.supported)
            assertEquals("heartgold_soulsilver", g.versionGroup)
            val m = g.mechanics
            assertEquals(4, m.generation)
            assertEquals(StatModel.MODERN, m.statModel)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(DamageFormula.GEN4, m.damageFormula)
            assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
            assertEquals(emptyMap<Stat, String>(), m.badgeBoosts)
            assertEquals("route_34", m.breeding?.locationId)
            assertFalse(PokemonType.FAIRY in d.types)
            assertEquals(listOf("Ethan", "Lyra"), g.players.map { it.name })
            assertEquals(listOf("chikorita", "cyndaquil", "totodile"), d.starters)
            assertEquals(493, d.species.size)
            assertEquals(16, d.badges.size)
        }
    }

    @Test
    fun `every starter and player gets the full line, in timeline order, with every boss`() {
        for ((id, d) in games) for (starter in d.starters) for (player in listOf("ethan", "lyra")) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d).copy(player = player)
            val entries = route(run, d)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$id/$starter/$player: line out of order", orders.sorted(), orders)
            assertEquals("$id/$starter", d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val places = entries.filterIsInstance<RouteEntry.Place>()
            assertEquals("$id/$starter: a place twice", places.size, places.map { it.id }.toSet().size)
            val keys = places.flatMap { p -> p.slots.map { it.key } }
            assertEquals("$id/$starter: slot keys collide: ${keys.groupBy { it }.filterValues { it.size > 1 }.keys}", keys.size, keys.toSet().size)
            val wild = d.locations.filter { l -> l.areas.any { it.wild.isNotEmpty() } }.map { it.id }.toSet()
            assertTrue("$id/$starter: ${wild - places.map { it.id }.toSet()}", places.map { it.id }.containsAll(wild))
            assertEquals(RouteBuilder.STARTER_KEY, keys.first())
        }
        val ids = route(newRun(starter = "cyndaquil", game = hg), hg).map { it.id }
        assertEquals(listOf("new_bark_town", "route_29", "cherrygrove_city", "route_30"), ids.filterNot { it.startsWith("boss:") }.take(4))
        assertTrue(ids.indexOf("route_26") < ids.indexOf("boss:will"))
        assertTrue("route_1" in ids && ids.indexOf("boss:lance") < ids.indexOf("route_1"))
        assertTrue(ids.indexOf("boss:blue") < ids.indexOf("boss:red"))
    }

    @Test
    fun `the rival's team follows the player's starter, whoever the player is`() {
        val rivalHas = mapOf("chikorita" to "cyndaquil", "cyndaquil" to "totodile", "totodile" to "chikorita")
        for ((id, d) in games) for (starter in d.starters) for (player in listOf("ethan", "lyra")) {
            val run = newRun(starter = starter, game = d).copy(player = player)
            val rivals = route(run, d).filterIsInstance<RouteEntry.BossStop>().map { it.boss }.filter { it.group == BossGroup.RIVAL && it.id.startsWith("rival_") }
            assertEquals(id, 7, rivals.size)
            val theirs = d.species.filter { d.familyOf(it.id) == rivalHas.getValue(starter) }.map { it.id }.toSet()
            rivals.forEach { boss ->
                val team = boss.teamFor(run)
                assertEquals("$id ${boss.id}", starter, team.playerStarter)
                assertTrue("$id ${boss.id} vs $starter", team.party.any { it.speciesId in theirs })
            }
        }
    }

    @Test
    fun `level caps walk the rival, then Falkner, and end with Red at 88`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "totodile", hg)
        assertEquals("rival_cherrygrove" to 5, LevelCaps.next(run, hg)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "rival_cherrygrove", 2)
        // Elder Li is optional: the next cap is Falkner's.
        assertEquals("falkner" to 13, LevelCaps.next(run, hg)!!.let { it.boss.id to it.level })
        assertEquals(88, hg.boss("red")!!.levelCap(null))
        assertEquals(50, hg.boss("lance")!!.levelCap(null))
    }

    @Test
    fun `Route 29 keeps each time of day, and the radio's sounds need the National Dex`() {
        val run = newRun(game = hg, starter = "chikorita")
        val candidates = EncounterOptions.candidates(slot(run, hg, "route_29"), run, hg).associateBy { it.species.id }
        val night = EncounterTable(EncounterMethod.LAND, listOf("time:night"))
        assertEquals(85, candidates.getValue("hoothoot").oddsAfterDupes[night])
        assertNull(candidates.getValue("hoothoot").oddsAfterDupes[EncounterTable(EncounterMethod.LAND, listOf("time:day"))])

        val methods = LocationReference.tables(hg.location("route_29")!!, null, hg).single().methods
        val labels = methods.filter { it.method == EncounterMethod.LAND }.map { it.conditionLabel(hg.game::nameOf) }
        assertEquals(listOf("Morning", "Day", "Night", "Radio: Hoenn Sound", "Radio: Sinnoh Sound"), labels)
        val hoenn = methods.first { it.conditions == listOf("radio:hoenn_sound") }
        assertTrue(hoenn.requires.any { it.token == "flag:national_dex" })
        assertTrue(hoenn.rows.any { it.species.id == "plusle" })
        // Headbutt has a common and a rare tree.
        assertEquals(listOf(null, "Rare tree"), methods.filter { it.method == EncounterMethod("headbutt") }.map { it.conditionLabel(hg.game::nameOf) })
        assertTrue(WhereToFind.of(hg, "plusle").wild.any { it.locationId == "route_29" })
    }

    @Test
    fun `swarms wait for the National Dex, which waits for the Champion`() {
        val swarm = LocationReference.tables(hg.location("route_35")!!, null, hg).single().methods.first { it.conditions == listOf("swarm") }
        assertEquals("yanma", swarm.rows.first().species.id)
        val run = newRun(game = hg, starter = "chikorita")
        assertTrue(Gates.missing(swarm.requires, run, hg).any { it.token == "flag:national_dex" })
        assertEquals(listOf("flag:champion"), hg.storyFlags.first { it.id == "national_dex" }.implies)
    }

    @Test
    fun `the Bug-Catching Contest gets its own slot, one pick across its four sets`() {
        for ((id, d) in games) {
            val contests = d.specials.filter { it.type == SpecialType.BUG_CONTEST }
            assertEquals(id, 4, contests.size)
            assertEquals(setOf("bug_contest"), contests.map { it.choiceGroup }.toSet())
            val contest = contests.first()
            assertEquals(SpecialTreatment.OWN_SLOT, LocationReference.treatment(contest, Ruleset.Nuzlocke))
            val run = newRun(game = d, starter = "totodile")
            val candidates = EncounterOptions.candidates(slot(run, d, "special:bug_contest"), run, d).associateBy { it.species.id }
            assertTrue(id, candidates.keys.containsAll(setOf("caterpie", "scyther", "pinsir")))
            contests.forEach { assertEquals(100, it.pool.sumOf { p -> p.rate }) }
            // The contest map's own placeholder table is not a wild table.
            assertTrue(d.location("national_park")!!.areas.none { it.id == "national_park_bug_catching_contest" && it.wild.isNotEmpty() })
        }
    }

    @Test
    fun `the versions differ in mascots, exclusives, orbs and bells`() {
        fun level(d: GameData, species: String) = d.specials.first { species in it.speciesOptions && it.type == SpecialType.STATIC }.level
        assertEquals(45, level(hg, "ho_oh"))
        assertEquals(70, level(hg, "lugia"))
        assertEquals(45, level(ss, "lugia"))
        assertEquals(70, level(ss, "ho_oh"))
        assertTrue(hg.specials.any { "kyogre" in it.speciesOptions } && hg.specials.none { "groudon" in it.speciesOptions })
        assertTrue(ss.specials.any { "groudon" in it.speciesOptions } && ss.specials.none { "kyogre" in it.speciesOptions })
        assertTrue(hg.itemLocations.any { it.itemId == "clear_bell" } && hg.itemLocations.none { it.itemId == "tidal_bell" })
        assertTrue(ss.itemLocations.any { it.itemId == "tidal_bell" } && ss.itemLocations.none { it.itemId == "clear_bell" })
        fun wild(d: GameData) = d.locations.flatMap { l -> l.areas.flatMap { a -> a.wild.map { it.speciesId } } }.toSet()
        assertTrue("growlithe" in wild(hg) && "growlithe" !in wild(ss))
        assertTrue("vulpix" in wild(ss) && "vulpix" !in wild(hg))
        // Ho-Oh in HeartGold waits for the Clear Bell, the Rainbow Wing and the Kimono Girls.
        val hoOh = hg.specials.first { it.id == "ho_oh" }.requires.map { it.token }
        assertTrue(hoOh.containsAll(listOf("item:clear_bell", "item:rainbow_wing", "boss:kimono_girls")))
    }

    @Test
    fun `roamers, trades, Game Corner, fossils and event-only specials`() {
        val sp = hg.specials
        assertEquals(setOf("raikou", "entei", "latias"), sp.filter { it.type == SpecialType.ROAMER }.flatMap { it.speciesOptions }.toSet())
        assertEquals(setOf("raikou", "entei", "latios"), ss.specials.filter { it.type == SpecialType.ROAMER }.flatMap { it.speciesOptions }.toSet())
        assertTrue(sp.any { it.type == SpecialType.TRADE && "onix" in it.speciesOptions })
        assertEquals(setOf("abra", "ekans", "dratini", "mr_mime", "eevee", "porygon"), sp.filter { it.type == SpecialType.GAME_CORNER }.flatMap { it.speciesOptions }.toSet())
        assertEquals(setOf("omanyte", "aerodactyl", "anorith"), sp.filter { it.type == SpecialType.FOSSIL }.flatMap { it.speciesOptions }.toSet())
        assertTrue(sp.first { it.id == "celebi" }.eventOnly)
        assertFalse(hg.species("celebi")!!.obtainable)
        assertTrue(sp.first { it.id == "togepi_egg" }.requires.any { it.token == "boss:falkner" })
        // Snorlax waits for the Poké Flute channel.
        assertTrue(sp.first { it.id == "snorlax" }.requires.any { it.token == "flag:expn_card" })
    }

    @Test
    fun `items, machines and tutors`() {
        assertTrue(hg.itemLocations.any { it.itemId == "tm51" && it.hint == "Received from Falkner" })
        assertTrue(hg.itemLocations.any { it.itemId == "hm01" && it.locationId == "ilex_forest" })
        assertTrue(hg.itemLocations.any { it.method == com.twentygx.tgxlocke.domain.model.ItemMethod.GAME_CORNER })
        assertTrue(hg.itemLocations.any { it.method == com.twentygx.tgxlocke.domain.model.ItemMethod.HIDDEN })
        val placed = hg.itemLocations.map { it.itemId }.toSet()
        assertTrue("every HM is placed", hg.machines.keys.filter { it.startsWith("hm") }.all { it in placed })
        assertTrue(hg.tutors.any { it.moveId == "headbutt" && it.locationId == "ilex_forest" })
        assertTrue(hg.tutors.any { it.moveId == "draco_meteor" && "dragonite" in it.species })
    }

    @Test
    fun `places wait for their gates`() {
        val run = newRun(game = hg, starter = "chikorita")
        val ilex = hg.location("ilex_forest")!!.requires
        assertEquals(listOf("boss:proton_slowpoke_well"), Gates.missing(ilex, run, hg).map { it.token })
        val beaten = run.copy(victories = mapOf("proton_slowpoke_well" to BossVictory("proton_slowpoke_well", emptyList())))
        assertTrue(Gates.missing(ilex, beaten, hg).isEmpty())
        assertEquals("Beat Executive Proton (Slowpoke Well)", hg.requirementLabel(Requirement("boss:proton_slowpoke_well")))
        val vr = hg.location("victory_road")!!.requires.map { it.token }
        assertTrue(vr.containsAll(listOf("field_move:waterfall", "badge:rising")))
        assertTrue(hg.locations.filter { it.region == "kanto" }.all { l -> l.requires.any { it.token == "flag:champion" } })
    }

    @Test
    fun `lockout - with Magikarp claimed, Poliwag anywhere else empties Blackthorn City`() {
        // Blackthorn City's water has only Magikarp and Poliwag.
        val run = EncounterEdits.log(newRun(game = hg, starter = "totodile"), "lake_of_rage", "magikarp", EncounterStatus.CAPTURED, 20).ok()
        val analysis = EncounterLockout.analyse(run, hg)
        assertEquals("poliwag", analysis.slot("blackthorn_city")!!.lastFamily)
        val cost = analysis.cost("route_30", "poliwag", hg)
        assertNotNull(cost)
        assertTrue(cost!!.emptied.contains("blackthorn_city"))
        assertFalse(analysis.cost("route_30", "pidgey", hg)?.emptied.orEmpty().contains("blackthorn_city"))
    }

    @Test
    fun `the Gen 4 split and the Gen 4 damage formula`() {
        val m = hg.game.mechanics
        assertEquals(MoveCategory.PHYSICAL, m.categoryOf(hg.move("bite")!!))
        assertEquals(MoveCategory.SPECIAL, m.categoryOf(hg.move("shadow_ball")!!))
        fun hit(attacker: String, move: String) = DamageCalc.calculate(
            DamageInput(Combatant(hg.species(attacker)!!, 50, Spread.neutral(m)), Combatant(hg.species("gengar")!!, 50, Spread.neutral(m)), hg.move(move)!!),
            hg,
        ) as DamageOutcome.Calculated
        assertTrue(hit("feraligatr", "bite").physical)
        assertFalse(hit("feraligatr", "shadow_ball").physical)
        // Feraligatr's Attack (105) beats its Special Attack (79).
        assertTrue(hit("feraligatr", "bite").attackStat > hit("feraligatr", "shadow_ball").attackStat)
        assertEquals(16, hit("feraligatr", "bite").rolls.size)
    }

    @Test
    fun `nuzlocke app saves for HeartGold and SoulSilver are recognised`() {
        assertEquals(GameId("heartgold"), NzsavImport.gameOf("""{"__meta":{"game":"hg"}}"""))
        assertEquals(GameId("soulsilver"), NzsavImport.gameOf("""{"__meta":{"game":"ss"}}"""))
    }
}
