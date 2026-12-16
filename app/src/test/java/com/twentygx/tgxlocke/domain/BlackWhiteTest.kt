package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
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
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Black, White, Black 2 and White 2 end to end, and Black 2's Challenge Mode overlay. */
class BlackWhiteTest {
    private val games: Map<String, GameData> by lazy {
        listOf("black", "white", "black_2", "white_2", "black_2_challenge", "white_2_challenge")
            .associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val black get() = games.getValue("black")
    private val white get() = games.getValue("white")
    private val black2 get() = games.getValue("black_2")
    private val white2 get() = games.getValue("white_2")
    private val challenge get() = games.getValue("black_2_challenge")

    private val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true)

    private fun route(run: Run, d: GameData) = RouteBuilder.build(run, d)

    @Test
    fun `every game resolves to Gen 5 rules and is complete`() {
        for ((id, d) in games) {
            val g = d.game
            assertEquals(id, GameStatus.COMPLETE, g.status)
            assertTrue(id, g.supported)
            assertFalse("$id is listed with its generation, not with the hacks", g.isHack)
            val m = g.mechanics
            assertEquals(5, m.generation)
            assertEquals(StatModel.MODERN, m.statModel)
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(DamageFormula.GEN5, m.damageFormula)
            assertEquals(TypeChartEra.GEN2_5, m.typeChart)
            assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
            assertFalse(PokemonType.FAIRY in d.types)
            assertEquals(listOf("snivy", "tepig", "oshawott"), d.starters)
            assertEquals(649, d.species.size)
            assertEquals(8, d.badges.size)
            assertEquals("Team Plasma", g.evilTeam)
            val players = if (id.startsWith("black_2") || id.startsWith("white_2")) listOf("Nate", "Rosa") else listOf("Hilbert", "Hilda")
            assertEquals(id, players, g.players.map { it.name })
        }
        assertEquals("black_white", black.game.versionGroup)
        assertEquals("black_2_white_2", black2.game.versionGroup)
        assertTrue(challenge.game.hack!!.mode)
    }

    @Test
    fun `every starter and player gets the full line, in timeline order, with every boss`() {
        for ((id, d) in games) for (starter in d.starters) for (player in d.game.players.map { it.id }) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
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
        val bw = route(newRun(starter = "tepig", game = black), black).map { it.id }
        assertEquals(listOf("nuvema_town", "route_1", "route_2", "striaton_city"), bw.filterNot { it.startsWith("boss:") }.take(4))
        assertTrue(bw.indexOf("boss:n_castle") < bw.indexOf("boss:ghetsis"))
        assertTrue(bw.indexOf("boss:ghetsis") < bw.indexOf("boss:alder"))
        val b2 = route(newRun(starter = "tepig", game = black2), black2).map { it.id }
        assertEquals("aspertia_city", b2.first { !it.startsWith("boss:") })
        assertTrue(b2.indexOf("boss:ghetsis") < b2.indexOf("boss:iris"))
    }

    @Test
    fun `the Striaton leader and the rivals follow the player's starter`() {
        val leaderMonkey = mapOf("snivy" to "pansear", "tepig" to "panpour", "oshawott" to "pansage")
        val rivalStarter = mapOf("snivy" to "tepig", "tepig" to "oshawott", "oshawott" to "snivy")
        for (d in listOf(black, white)) for (starter in d.starters) {
            val run = newRun(starter = starter, game = d)
            assertEquals(leaderMonkey.getValue(starter), d.boss("striaton_trio")!!.teamFor(run).party.last().speciesId)
            assertEquals(rivalStarter.getValue(starter), d.boss("cheren_nuvema")!!.teamFor(run).party.single().speciesId)
        }
        for (d in listOf(black2, white2)) for (starter in d.starters) {
            val run = newRun(starter = starter, game = d)
            assertEquals(rivalStarter.getValue(starter), d.boss("hugh_aspertia")!!.teamFor(run).party.single().speciesId)
        }
        // Black and White's champion is N; Alder waits in the postgame.
        assertEquals(BossGroup.CHAMPION, black.boss("n_castle")!!.group)
        assertEquals(52, black.boss("n_castle")!!.levelCap(null))
    }

    @Test
    fun `level caps walk the gyms and Challenge Mode raises them`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "snivy", black2)
        assertEquals("cheren" to 13, LevelCaps.next(run, black2)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "cheren", 2)
        assertEquals("roxie" to 18, LevelCaps.next(run, black2)!!.let { it.boss.id to it.level })
        assertEquals(59, black2.boss("iris")!!.levelCap(null))
        // Challenge Mode: Cheren brings a third Pokémon and every level is up.
        val normal = black2.boss("cheren")!!.teamFor(null)
        val hard = challenge.boss("cheren")!!.teamFor(null)
        assertEquals(listOf("patrat", "lillipup"), normal.party.map { it.speciesId })
        assertEquals(listOf("patrat", "pidove", "lillipup"), hard.party.map { it.speciesId })
        assertEquals(14, challenge.boss("cheren")!!.levelCap(null))
        assertEquals(63, challenge.boss("iris")!!.levelCap(null))
        // The wild is the same.
        assertEquals(black2.locations.map { it.id }, challenge.locations.map { it.id })
    }

    @Test
    fun `Black 2 and White 2 place every trainer, item and mart, and the tutors teach their moves`() {
        for (d in listOf(black2, white2)) {
            val plain = d.trainers.filter { !it.isBoss }
            assertTrue("${d.game.id}: ${plain.size} plain trainers", plain.size > 450)
            assertTrue(plain.all { d.location(it.locationId) != null && it.partySize in 1..6 })
            // Route 4's Fisherman Andrew: a Psyduck and a Basculin at Lv16, found on the place's own screen.
            val route4 = LocationReference.trainers(d.location("route_4")!!, d)
            assertEquals(16, route4.first { it.id == "fisherman_andrew" }.maxLevel)
            assertTrue(route4.size > 15)
            // Every kind of placement, with Gen 5's price and coordinates.
            val placed = d.itemLocations
            assertTrue(placed.count { it.method == ItemMethod.ITEM_BALL } > 350)
            assertTrue(placed.count { it.method == ItemMethod.HIDDEN } > 150)
            assertEquals(1200, placed.first { it.itemId == "hyper_potion" && it.locationId == "driftveil_city" }.price)
            assertEquals(90000, placed.first { it.itemId == "tm15" && it.locationId == "shopping_mall_nine" }.price)
            assertTrue(placed.any { it.itemId == "lunar_wing" && it.locationId == "strange_house" })
            // The shard tutors: 60 moves over four towns, each with its price in the notes.
            val shard = d.tutors.filter { it.notes?.contains("Shards") == true }
            assertEquals(60, shard.size)
            assertEquals(setOf("driftveil_city", "lentimas_town", "humilau_city", "nacrene_city"), shard.map { it.locationId }.toSet())
            assertEquals("10 Yellow Shards.", shard.first { it.moveId == "heat_wave" }.notes)
            assertTrue(d.tutors.any { it.moveId == "draco_meteor" && it.locationId == "opelucid_city" && !it.oneTime })
        }
        assertNotNull(black2.location("black_city"))
        assertNull(black2.location("white_forest"))
        assertNotNull(white2.location("white_forest"))
        assertNull(white2.location("black_city"))
    }

    @Test
    fun `Black and White keep their nine free tutor moves, and the event ones need an event Pokemon`() {
        for (d in listOf(black, white)) {
            assertEquals(9, d.tutors.size)
            assertEquals(setOf("frenzy_plant", "blast_burn", "hydro_cannon"), d.tutors.filter { it.locationId == "route_13" }.map { it.moveId }.toSet())
            assertTrue(d.tutors.filter { it.moveId in setOf("relic_song", "secret_sword") }.all { Requirement("flag:event") in it.requires })
        }
    }

    @Test
    fun `seasons are conditions, and phenomena are their own methods`() {
        val methods = LocationReference.tables(black.location("route_6")!!, null, black).flatMap { it.methods }
        val land = methods.filter { it.method == EncounterMethod.LAND }
        assertEquals(listOf("Spring", "Summer", "Autumn", "Winter"), land.map { it.conditionLabel(black.game::nameOf) })
        val all = black.locations.flatMap { l -> l.areas.flatMap { a -> a.wild.map { it.table.method.id } } }.toSet()
        assertTrue(all.containsAll(listOf("land", "dark_grass", "rustling_grass", "dust_cloud", "shadows", "surf", "rippling_water", "super_rod", "fishing_bubbles")))
        // Audino in the rustling grass; fishing waits for the Super Rod, which waits for the postgame.
        assertTrue(black.locations.any { l -> l.areas.any { a -> a.wild.any { it.table.method.id == "rustling_grass" && it.speciesId == "audino" } } })
        val run = newRun(starter = "snivy", game = black)
        val rod = black.locations.flatMap { l -> l.areas.flatMap { it.wild } }.first { it.table.method.id == "super_rod" }
        assertTrue(Gates.missing(rod.requires, run, black).any { it.token == "item:super_rod" })
    }

    @Test
    fun `Hidden Abilities show where the species has one`() {
        val snivy = black.species("snivy")!!
        assertEquals(listOf("overgrow"), snivy.abilities)
        assertEquals("contrary", snivy.hiddenAbility)
        assertEquals(listOf("overgrow", "contrary"), snivy.allAbilities)
        assertEquals(listOf("run_away", "adaptability", "anticipation"), black2.species("eevee")!!.allAbilities)
        // A species with no Hidden Ability has none, not a repeat.
        assertEquals(null, black.species("genesect")!!.hiddenAbility)
    }

    @Test
    fun `Hidden Grottoes, version exclusives and the legendaries`() {
        val grottoes = black2.specials.filter { it.id.startsWith("grotto_") }
        assertEquals(20, grottoes.size)
        assertEquals(15, grottoes.map { it.locationId }.toSet().size)
        assertTrue(grottoes.all { it.type == SpecialType.STATIC && it.speciesOptions.isNotEmpty() })
        assertEquals(SpecialTreatment.OWN_SLOT, LocationReference.treatment(grottoes.first(), everything))
        // Reshiram in Black, Zekrom in White.
        assertTrue("reshiram" in black.specials.first { it.id == "tao_dragon" }.speciesOptions)
        assertTrue("zekrom" in white.specials.first { it.id == "tao_dragon" }.speciesOptions)
        assertEquals(listOf("tornadus"), black.specials.filter { it.type == SpecialType.ROAMER }.flatMap { it.speciesOptions })
        assertEquals(listOf("thundurus"), white.specials.filter { it.type == SpecialType.ROAMER }.flatMap { it.speciesOptions })
        assertTrue(black.specials.first { it.id == "zorua_event" }.eventOnly)
        assertFalse(black2.specials.first { it.id == "zorua" }.eventOnly)
        assertTrue(black2.species("gothita")!!.obtainable && !black2.species("solosis")!!.obtainable)
        assertTrue(white2.species("solosis")!!.obtainable && !white2.species("gothita")!!.obtainable)
        // The Relic Castle fossil is one pick of two.
        assertEquals(setOf("tirtouga", "archen"), black.specials.filter { it.type == SpecialType.FOSSIL }.flatMap { it.speciesOptions }.toSet())
        val run = newRun(starter = "snivy", game = black2)
        val candidates = EncounterOptions.candidates(route(run, black2).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == "route_19" }, run, black2)
        assertTrue(candidates.any { it.species.id == "patrat" })
    }

    @Test
    fun `the Gen 5 split and damage formula`() {
        val m = black.game.mechanics
        assertEquals(MoveCategory.SPECIAL, m.categoryOf(black.move("scald")!!))
        assertEquals(MoveCategory.PHYSICAL, m.categoryOf(black.move("crunch")!!))
        fun hit(attacker: String, move: String) = DamageCalc.calculate(
            DamageInput(Combatant(black.species(attacker)!!, 50, Spread.neutral(m)), Combatant(black.species("gigalith")!!, 50, Spread.neutral(m)), black.move(move)!!),
            black,
        ) as DamageOutcome.Calculated
        assertTrue(hit("samurott", "scald").let { !it.physical && it.rolls.size == 16 })
        assertTrue(hit("samurott", "razor_shell").physical)
    }

    @Test
    fun `nuzlocke app saves for the four games are recognised`() {
        assertEquals(GameId("black"), NzsavImport.gameOf("""{"__meta":{"game":"bl"}}"""))
        assertEquals(GameId("white"), NzsavImport.gameOf("""{"__meta":{"game":"wh"}}"""))
        assertEquals(GameId("black_2"), NzsavImport.gameOf("""{"__meta":{"game":"bl2"}}"""))
        assertEquals(GameId("white_2"), NzsavImport.gameOf("""{"__meta":{"game":"wh2"}}"""))
        assertEquals("1n", black2.boss("cheren")!!.nzsav)
        assertEquals("1c", challenge.boss("cheren")!!.nzsav)
    }
}
