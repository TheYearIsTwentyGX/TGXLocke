package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Blaze Black 2 and Volt White 2 Redux as the app loads them: each an overlay on Black 2 or White 2,
 * with a Challenge Mode variant over it. Gen 5 rules under the Gen 6 type chart, with Fairy; the
 * documentation's teams, caps and wild tables.
 */
class ReduxTest {
    private fun load(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }
    private val blaze by lazy { load("blaze_black_2_redux") }
    private val volt by lazy { load("volt_white_2_redux") }
    private val blazeChallenge by lazy { load("blaze_black_2_redux_challenge") }
    private val voltChallenge by lazy { load("volt_white_2_redux_challenge") }
    private val starters = listOf("snivy", "tepig", "oshawott")

    @Test
    fun `both versions are preview hacks of Black 2 and White 2, with the Fairy chart and every species`() {
        for ((d, base) in listOf(blaze to "black_2", volt to "white_2")) {
            val g = d.game
            assertEquals(GameStatus.PREVIEW, g.status)
            assertTrue(g.id.value, g.isHack && g.isPreview && !g.supported)
            assertEquals(GameId(base), g.hack?.base)
            assertEquals(5, g.mechanics.generation)
            assertEquals(TypeChartEra.GEN6_PLUS, g.mechanics.typeChart)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(649, d.species.size)
            assertEquals(starters.toSet(), d.starters.toSet())
            assertEquals(listOf(PokemonType.FAIRY), d.species("clefairy")!!.types)
            assertEquals(listOf(PokemonType.FIRE, PokemonType.DRAGON), d.species("charizard")!!.types)
            assertNull("Lance waits only in Challenge Mode", d.boss("lance"))
            assertNotNull(d.location("anville_town"))
        }
    }

    @Test
    fun `the Fairy chart and the hack's moves drive the damage maths`() {
        assertEquals(2.0, blaze.effectiveness(PokemonType.FAIRY, listOf(PokemonType.DRAGON)), 0.0)
        assertEquals(0.0, blaze.effectiveness(PokemonType.DRAGON, listOf(PokemonType.FAIRY)), 0.0)
        assertEquals(1.0, blaze.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
        val playRough = blaze.move("play_rough")!!
        assertEquals(PokemonType.FAIRY, playRough.type)
        assertEquals(MoveCategory.PHYSICAL, blaze.game.mechanics.categoryOf(playRough))
        assertNull("Submission is replaced by Play Rough", blaze.move("submission"))
        assertEquals(PokemonType.FAIRY, blaze.move("charm")!!.type)
    }

    @Test
    fun `a run starts with each starter, and every boss on the route has a team for it`() {
        // Hugh takes the starter that beats yours.
        val hugh = mapOf("snivy" to "tepig", "tepig" to "oshawott", "oshawott" to "snivy")
        for (d in listOf(blaze, volt, blazeChallenge)) for (starter in starters) {
            val run = RunEdits.create("r", "", d.game.id, Ruleset.Nuzlocke, starter, d, 1)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, d).filterIsInstance<RouteEntry.BossStop>()
            assertEquals("hugh_aspertia", bosses.first().boss.id)
            assertEquals(d.bosses.size, bosses.size)
            for (b in bosses) assertTrue("${d.game.id.value} ${b.boss.id} for $starter", b.boss.teamFor(starter).party.isNotEmpty())
            val ranch = d.boss("hugh_floccesy")!!.teamFor(starter).party
            assertTrue(ranch.any { it.speciesId == hugh.getValue(starter) })
        }
        assertEquals(listOf("taillow" to 8, "oshawott" to 10, "pansear" to 9),
            blaze.boss("hugh_floccesy")!!.teamFor("tepig").party.map { it.speciesId to it.level })
    }

    @Test
    fun `the documentation's teams and caps, and the optional fights are mini-bosses`() {
        assertEquals(listOf("minccino" to 11, "pidove" to 11, "lillipup" to 13, "munchlax" to 11),
            blaze.boss("cheren")!!.teamFor(null).party.map { it.speciesId to it.level })
        val iris = blaze.boss("iris")!!
        assertEquals(75, iris.levelCap(null))
        assertEquals("multiscale", iris.teamFor(null).party.first { it.speciesId == "dragonite" }.ability)
        for (id in listOf("roxanne", "ingo_emmet", "weather_caroll")) {
            val b = blaze.boss(id)!!
            assertEquals(id, BossGroup.MINI_BOSS, b.group)
            assertTrue(id, b.optional)
        }
        // Optional fights never set the cap: after Hugh's two battles the next cap is Cheren's, not Roxanne's 11.
        var run = RunEdits.create("r", "", blaze.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "tepig", blaze, 1)
        assertEquals("hugh_aspertia", LevelCaps.next(run, blaze)!!.boss.id)
        for (id in listOf("hugh_aspertia", "hugh_floccesy")) run = RunEdits.beatBoss(run, id, 2)
        assertEquals("cheren" to 13, LevelCaps.next(run, blaze)!!.let { it.boss.id to it.level })
        val gyms = RunEdits.create("g", "", blaze.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), "tepig", blaze, 1)
        assertEquals("cheren" to 13, LevelCaps.next(gyms, blaze)!!.let { it.boss.id to it.level })
    }

    @Test
    fun `Challenge Mode is the Redux game with harder teams and Lance at the end of Victory Road`() {
        for ((c, base) in listOf(blazeChallenge to blaze, voltChallenge to volt)) {
            assertEquals(base.game.id, c.game.hack?.base)
            assertEquals(GameStatus.PREVIEW, c.game.status)
            assertEquals(base.locations.map { it.id }, c.locations.map { it.id })
            val lance = c.boss("lance")!!
            assertEquals(76, lance.levelCap(null))
            assertFalse(lance.optional)
            assertTrue(c.boss("ghetsis")!!.order < lance.order && lance.order < c.boss("shauntal")!!.order)
        }
        val cheren = blazeChallenge.boss("cheren")!!
        assertEquals(6, cheren.teamFor(null).party.size)
        assertEquals(14, cheren.levelCap(null))
        assertNotEquals(blaze.boss("iris")!!.teamFor(null).party.map { it.speciesId },
            blazeChallenge.boss("iris")!!.teamFor(null).party.map { it.speciesId })
    }

    @Test
    fun `each version keeps its own bird on Route 4`() {
        assertEquals(listOf("mandibuzz"), blaze.specials.single { it.id == "route_4_bird" }.speciesOptions)
        assertEquals(listOf("braviary"), volt.specials.single { it.id == "route_4_bird" }.speciesOptions)
        assertEquals("anville_town", blaze.specials.single { it.id == "hoenn_starter" }.locationId)
    }

    @Test
    fun `nuzlocke app keys are in the registry, and its boss ids map onto the bosses`() {
        // The registry carries the keys; import offers them once the games are complete (AppViewModel reads supported games' keys).
        val keys = gameDataRepository.games().mapNotNull { e -> e.nzsav?.let { it to e.id } }.toMap()
        assertEquals(GameId("blaze_black_2_redux"), keys["blazevolt2"])
        assertEquals(GameId("blaze_black_2_redux_challenge"), keys["blazevolt2_c"])
        assertNull(NzsavImport.games["blazevolt2"])
        assertEquals("cheren", NzsavImport.bossId("1_n", blaze))
        assertEquals("hugh_floccesy", NzsavImport.bossId("r1_n", blaze))
        assertEquals("iris", NzsavImport.bossId("champ_n", blaze))
        assertEquals("roxanne", NzsavImport.bossId("o1_n", blaze))
        // Challenge Mode's ids end in _c; Lance shares the weather trainers' slot.
        assertEquals("cheren", NzsavImport.bossId("1_c", blazeChallenge))
        assertEquals("lance", NzsavImport.bossId("o9_c", blazeChallenge))
    }
}
