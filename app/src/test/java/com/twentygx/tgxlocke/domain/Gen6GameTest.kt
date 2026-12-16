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
import com.twentygx.tgxlocke.domain.logic.PlannedSlot
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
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
import org.junit.Assert.assertTrue
import org.junit.Test

/** X, Y, Omega Ruby and Alpha Sapphire: the Gen 6 rules, hordes, the rivals and the bosses' order. */
class Gen6GameTest {
    private val games: Map<String, GameData> by lazy {
        listOf("x", "y", "omega_ruby", "alpha_sapphire").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val x get() = games.getValue("x")
    private val y get() = games.getValue("y")
    private val or get() = games.getValue("omega_ruby")
    private val black by lazy { runBlocking { gameDataRepository.load(GameId("black")) } }

    private fun slot(run: Run, d: GameData, key: String): PlannedSlot =
        RouteBuilder.build(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    @Test
    fun `every game resolves to Gen 6 rules`() {
        for ((id, d) in games) {
            val m = d.game.mechanics
            assertEquals(id, 6, m.generation)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
            assertEquals(1.5, m.critMultiplier, 0.0)
            assertEquals(252, m.maxEv)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(721, d.species.size)
            assertEquals(8, d.badges.size)
            assertFalse(d.game.isHack)
            assertTrue(id, d.game.ruleHints.any { "Exp. Share" in it })
        }
        // X and Y meet the two-source bar; Omega Ruby and Alpha Sapphire ship as a preview.
        assertEquals(GameStatus.COMPLETE, x.game.status)
        assertEquals(GameStatus.COMPLETE, y.game.status)
        assertEquals(GameStatus.PREVIEW, or.game.status)
        assertFalse(or.game.supported)
        assertEquals(listOf("Calem", "Serena"), x.game.players.map { it.name })
        assertEquals(listOf("Brendan", "May"), or.game.players.map { it.name })
        assertEquals(listOf("chespin", "fennekin", "froakie"), x.starters)
        assertEquals(listOf("treecko", "torchic", "mudkip"), or.starters)
    }

    @Test
    fun `every starter and player gets the full line, in timeline order, with every boss`() {
        val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true)
        for ((id, d) in games) for (starter in d.starters) for (player in d.game.players.map { it.id }) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d).copy(player = player)
            val entries = RouteBuilder.build(run, d)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$id/$starter/$player: line out of order", orders.sorted(), orders)
            assertEquals("$id/$starter", d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val places = entries.filterIsInstance<RouteEntry.Place>()
            val keys = places.flatMap { p -> p.slots.map { it.key } }
            assertEquals("$id/$starter: slot keys collide: ${keys.groupBy { it }.filterValues { it.size > 1 }.keys}", keys.size, keys.toSet().size)
            val wild = d.locations.filter { l -> l.areas.any { it.wild.isNotEmpty() } }.map { it.id }.toSet()
            assertTrue("$id/$starter: ${wild - places.map { it.id }.toSet()}", places.map { it.id }.containsAll(wild))
            assertEquals(RouteBuilder.STARTER_KEY, keys.first())
            for (b in d.bosses) assertTrue("$id/${b.id}", b.teamFor(run).party.isNotEmpty())
        }
    }

    @Test
    fun `the Gen 6 type chart has Fairy and a weaker Steel`() {
        fun eff(d: GameData, a: PokemonType, vararg def: PokemonType) = d.effectiveness(a, def.toList())
        assertEquals(2.0, eff(x, PokemonType.FAIRY, PokemonType.DRAGON), 0.0)
        assertEquals(0.0, eff(x, PokemonType.DRAGON, PokemonType.FAIRY), 0.0)
        assertEquals(2.0, eff(x, PokemonType.POISON, PokemonType.FAIRY), 0.0)
        assertEquals(0.5, eff(x, PokemonType.FAIRY, PokemonType.STEEL), 0.0)
        assertEquals(0.5, eff(x, PokemonType.BUG, PokemonType.FAIRY), 0.0)
        // Steel no longer resists Ghost and Dark; in Gen 5 it did.
        assertEquals(1.0, eff(x, PokemonType.GHOST, PokemonType.STEEL), 0.0)
        assertEquals(1.0, eff(x, PokemonType.DARK, PokemonType.STEEL), 0.0)
        assertEquals(0.5, eff(black, PokemonType.GHOST, PokemonType.STEEL), 0.0)
        // The Fairy retypes: Gardevoir and Azumarill pick it up, Clefairy is pure Fairy.
        assertEquals(listOf(PokemonType.PSYCHIC, PokemonType.FAIRY), x.species("gardevoir")!!.types)
        assertEquals(listOf(PokemonType.FAIRY), x.species("clefairy")!!.types)
        assertEquals(PokemonType.FAIRY, x.move("moonblast")!!.type)
        assertEquals(PokemonType.FAIRY, x.move("charm")!!.type)
    }

    @Test
    fun `critical hits are 1·5x in Gen 6 and 2x in Gen 5`() {
        fun ratio(d: GameData): Double {
            val m = d.game.mechanics
            fun hit(crit: Boolean) = DamageCalc.calculate(
                DamageInput(Combatant(d.species("samurott")!!, 50, Spread.neutral(m)), Combatant(d.species("gigalith")!!, 50, Spread.neutral(m)), d.move("surf")!!, critical = crit),
                d,
            ) as DamageOutcome.Calculated
            return hit(true).rolls.last().toDouble() / hit(false).rolls.last()
        }
        assertEquals(1.5, ratio(x), 0.03)
        assertEquals(2.0, ratio(black), 0.03)
    }

    @Test
    fun `hordes are a place's encounter, in the picker and in lockout`() {
        val run = newRun(starter = "froakie", game = x)
        // Nosepass and Yanma come to Route 10 only in hordes.
        val route10 = slot(run, x, "route_10")
        val nosepass = EncounterOptions.candidates(route10, run, x).first { it.species.id == "nosepass" }
        assertEquals(listOf(EncounterMethod("horde")), nosepass.options.map { it.method })
        assertEquals("Horde", EncounterMethod("horde").label)
        val methods = LocationReference.tables(x.location("route_10")!!, null, x).flatMap { it.methods }.map { it.method.id }
        assertTrue("horde" in methods && "yellow_flowers" in methods)

        // Claim every family Route 10's grass and flowers offer, and Yanma: the horde's Nosepass is all it has left.
        var claimed = run
        listOf("golett", "hawlucha", "sigilyph", "houndour", "snubbull", "eevee", "emolga", "yanma").forEachIndexed { i, s ->
            claimed = EncounterEdits.log(claimed, "elsewhere:$i", s, EncounterStatus.CAPTURED, 2).ok()
        }
        val analysis = EncounterLockout.analyse(claimed, x)
        assertEquals("nosepass", analysis.slot("route_10")!!.lastFamily)
        assertEquals(listOf("nosepass"), EncounterOptions.candidates(slot(claimed, x, "route_10"), claimed, x).filterNot { it.isDupe }.map { it.species.id })
    }

    @Test
    fun `the rival is the other character and their starter beats yours`() {
        val beats = mapOf("chespin" to "delphox", "fennekin" to "greninja", "froakie" to "chesnaught")
        val boss = x.boss("rival_victory_road")!!
        for ((starter, ace) in beats) for (player in listOf("calem", "serena")) {
            val team = boss.teamFor(starter, player)
            assertEquals("$starter/$player", ace, team.party.last().speciesId)
            val rival = if (player == "calem") "serena" else "calem"
            assertTrue("$starter/$player: ${team.trainerId}", team.trainerId!!.startsWith(rival))
        }
        val hoenn = mapOf("treecko" to "torchic", "torchic" to "mudkip", "mudkip" to "treecko")
        for ((starter, rivalStarter) in hoenn) for (player in listOf("brendan", "may")) {
            assertEquals(rivalStarter, or.boss("rival_route_103")!!.teamFor(starter, player).party.single().speciesId)
        }
    }

    @Test
    fun `level caps walk the gyms in badge order`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "chespin", x)
        assertEquals("viola" to 12, LevelCaps.next(run, x)!!.let { it.boss.id to it.level })
        run = RunEdits.beatBoss(run, "viola", 2)
        // Lumiose City comes early, but Clemont's gym waits for the fourth badge.
        assertEquals("grant" to 25, LevelCaps.next(run, x)!!.let { it.boss.id to it.level })
        val order = x.bosses.map { it.id }
        assertTrue(order.indexOf("ramos") < order.indexOf("clemont") && order.indexOf("clemont") < order.indexOf("valerie"))
        assertTrue(order.indexOf("diantha") < order.indexOf("az"))
        val hoenn = or.bosses.map { it.id }
        assertTrue(hoenn.indexOf("flannery") < hoenn.indexOf("norman") && hoenn.indexOf("norman") < hoenn.indexOf("winona"))
        assertEquals(68, x.boss("diantha")!!.levelCap(null))
        assertEquals("gardevoirite", x.boss("diantha")!!.teamFor(null).party.last().heldItem)
    }

    @Test
    fun `gates - Rock Smash is a TM in Kalos, an HM in Hoenn, and Dive opens the seaweed`() {
        val run = newRun(starter = "chespin", game = x)
        val smash = x.locations.flatMap { l -> l.areas.flatMap { it.wild } }.first { it.table.method.id == "rock_smash" }
        assertTrue(Gates.missing(smash.requires, run, x).any { it.token == "item:tm94" })
        val hoennRun = newRun(starter = "mudkip", game = or)
        val seaweed = or.locations.flatMap { l -> l.areas.flatMap { it.wild } }.first { it.table.method.id == "seaweed" }
        assertTrue(Gates.missing(seaweed.requires, hoennRun, or).any { it.token == "field_move:dive" })
        assertEquals("Seaweed", EncounterMethod("seaweed").label)
    }

    @Test
    fun `nuzlocke app saves for X and Y are recognised`() {
        assertEquals(GameId("x"), NzsavImport.gameOf("""{"__meta":{"game":"x"}}"""))
        assertEquals(GameId("y"), NzsavImport.gameOf("""{"__meta":{"game":"y"}}"""))
        assertNotNull(x.boss("viola")!!.nzsav)
        assertEquals("1", x.boss("viola")!!.nzsav)
    }
}
