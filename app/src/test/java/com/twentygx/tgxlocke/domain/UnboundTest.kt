package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryTiming
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterConditions
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.LevelCapScope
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
 * Pokémon Unbound as the app loads it: data/games/unbound (Expert) over FireRed, with Difficult and
 * Insane over Expert. Borrius replaces Kanto; CFRU rules (per-move split, Fairy, 1.5x crits); the
 * trainer documentation's teams and level caps per difficulty.
 */
class UnboundTest {
    private val ub by lazy { runBlocking { gameDataRepository.load(GameId("unbound")) } }
    private val difficult by lazy { runBlocking { gameDataRepository.load(GameId("unbound_difficult")) } }
    private val insane by lazy { runBlocking { gameDataRepository.load(GameId("unbound_insane")) } }
    private val starters = listOf("larvitar", "gible", "beldum")

    @Test
    fun `a preview hack of FireRed in Borrius, with CFRU rules`() {
        val g = ub.game
        assertEquals(GameStatus.PREVIEW, g.status)
        assertTrue(g.isHack && g.isPreview)
        assertEquals(GameId("firered"), g.hack?.base)
        assertEquals("borrius", g.region)
        val m = g.mechanics
        assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
        assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
        assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
        assertEquals(1.5, m.critMultiplier, 0.0)
        assertEquals(252, m.maxEv)
        assertTrue(m.badgeBoosts.isEmpty())
        assertTrue(PokemonType.FAIRY in ub.types)
        assertEquals(starters, ub.starters)
        // No Kanto place survives the overlay.
        assertNull(ub.location("pallet_town"))
        assertEquals("frozen_heights", ub.locations.minBy { it.order }.id)
        for (id in listOf("exeggcute_alola", "cubone_alola", "koffing_galar", "mime_jr_galar", "sneasel_hisui")) assertNotNull(id, ub.species(id))
        assertEquals("Team Shadow", g.evilTeam)
    }

    @Test
    fun `learnsets carry the expansion's TMs and tutors, not only level-up moves`() {
        val chomp = ub.learnsets["garchomp"]!!
        assertTrue(chomp.any { it.method == LearnMethod.MACHINE && it.moveId == "earthquake" })
        assertTrue(chomp.any { it.method == LearnMethod.TUTOR && it.moveId == "outrage" })
        assertTrue(ub.learnsets["magikarp"]!!.none { it.method == LearnMethod.MACHINE })
        val withMachines = ub.learnsets.count { (_, l) -> l.any { it.method == LearnMethod.MACHINE } }
        assertTrue("$withMachines species learn a TM", withMachines > 1000)
    }

    @Test
    fun `a run starts with each starter, and every boss on the route has a team for it`() {
        // The rival takes the starter that beats yours: Gible -> Larvitar, Beldum -> Gible, Larvitar -> Beldum.
        val rival = mapOf("gible" to "larvitar", "beldum" to "gible", "larvitar" to "beldum")
        for (starter in starters) {
            val run = RunEdits.create("r", "", ub.game.id, Ruleset.Nuzlocke, starter, ub, 1)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, ub).filterIsInstance<RouteEntry.BossStop>()
            assertEquals("rival_frozen_heights", bosses.first().boss.id)
            assertEquals(ub.bosses.size, bosses.size)
            for (b in bosses) assertTrue("${b.boss.id} for $starter", b.boss.teamFor(starter).party.isNotEmpty())
            val first = ub.boss("rival_frozen_heights")!!.teamFor(starter)
            assertEquals(listOf(rival.getValue(starter) to 17), first.party.map { it.speciesId to it.level })
        }
    }

    @Test
    fun `the story runs Frozen Heights to the League, then the post-game`() {
        val order = ub.bosses.sortedBy { it.order }.map { it.id }
        assertEquals(listOf("mirskle", "vega", "alice", "mel", "galavan", "big_mo", "tessy", "benjamin"), order.filter { id -> ub.badges.any { it.bossId == id } })
        assertTrue(order.indexOf("maxima") in order.indexOf("mel")..order.indexOf("galavan"))
        assertTrue(order.indexOf("benjamin") < order.indexOf("moleman") && order.indexOf("penny") < order.indexOf("jax"))
        assertEquals("aklove_ruins_of_void", order.last())
        assertTrue(ub.boss("aklove_ruins_of_void")!!.postgame)
        // The HMs are the gates: Surf comes from Route 12 after Maxima, Rock Climb on Route 16.
        val timing = StoryTiming.of(ub)
        val route13 = ub.location("route_13")!!
        assertTrue(timing.position(route13.id, route13.requires)!! > ub.boss("maxima")!!.order)
        assertTrue(ub.boss("mirskle")!!.teamFor(null).doubleBattle)
    }

    @Test
    fun `caps are the trainer documentation's, and the next cap moves as bosses fall`() {
        val caps = mapOf("mirskle" to 20, "vega" to 26, "alice" to 32, "mel" to 36, "maxima" to 40, "galavan" to 45, "big_mo" to 52,
            "tessy" to 57, "benjamin" to 61, "jax" to 75)
        for (game in listOf(ub, difficult, insane)) for ((id, cap) in caps) assertEquals("${game.game.id} $id", cap, game.boss(id)!!.levelCap(null))
        var run = RunEdits.create("r", "", ub.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "gible", ub, 1)
        assertEquals("rival_frozen_heights", LevelCaps.next(run, ub)!!.boss.id)
        assertEquals(20, LevelCaps.next(run, ub)!!.level)
        for (id in listOf("rival_frozen_heights", "rival_icicle_cave", "mirskle")) run = RunEdits.beatBoss(run, id, 2)
        assertEquals(26, LevelCaps.next(run, ub)!!.level)
    }

    @Test
    fun `the difficulties share Borrius and differ in their teams`() {
        assertEquals(ub.locations.map { it.id }, difficult.locations.map { it.id })
        assertEquals(ub.species.size, insane.species.size)
        assertEquals(listOf("larvitar" to 10), difficult.boss("rival_frozen_heights")!!.teamFor("gible").party.map { it.speciesId to it.level })
        assertEquals(listOf("larvitar" to 18), insane.boss("rival_frozen_heights")!!.teamFor("gible").party.map { it.speciesId to it.level })
        assertEquals(3, difficult.boss("mirskle")!!.teamFor(null).party.size)
        assertEquals(4, ub.boss("mirskle")!!.teamFor(null).party.size)
        assertNotEquals(ub.boss("jax")!!.teamFor(null).party.map { it.speciesId }, insane.boss("jax")!!.teamFor(null).party.map { it.speciesId })
        assertEquals(GameId("unbound"), difficult.game.hack?.base)
    }

    @Test
    fun `Route 2 offers day, night and swarm tables, and lockout runs over the whole route`() {
        val run = newRun(Ruleset.Nuzlocke, starter = "gible", game = ub)
        val route = RouteBuilder.build(run, ub)
        val r2 = route.filterIsInstance<RouteEntry.Place>().first { it.locationId == "route_2" }
        val candidates = EncounterOptions.candidates(r2.slots.first { it.key == "route_2" }, run, ub).map { it.species.id }.toSet()
        assertTrue(candidates.toString(), candidates.containsAll(setOf("pikipek", "hoothoot", "inkay")))
        val tables = ub.location("route_2")!!.areas.flatMap { it.wild }.filter { it.method.id == "land" }
        assertEquals(setOf(listOf("time:day"), listOf("time:night"), listOf("swarm:poochyena")), tables.map { it.conditions }.toSet())
        assertEquals("Swarm: Poochyena", EncounterConditions.label("swarm:poochyena"))
        val analysis = EncounterLockout.analyse(run, ub, route)
        assertTrue("${analysis.openSlots} ${analysis.maxEncounters}", analysis.openSlots > 50 && analysis.maxEncounters > 50)
    }

    @Test
    fun `damage uses the per-move split under the Fairy chart, with Unbound's own moves`() {
        fun hit(attacker: String, defender: String, move: String) =
            DamageCalc.calculate(DamageInput(Combatant(ub.species(attacker)!!, 50), Combatant(ub.species(defender)!!, 50), ub.move(move)!!), ub)
        val moonblast = hit("clefable", "garchomp", "moonblast") as DamageOutcome.Calculated
        assertEquals(2.0, moonblast.effectiveness, 0.0)
        assertFalse(moonblast.physical)
        assertTrue((hit("garchomp", "clefable", "dragon_claw") as DamageOutcome.Calculated).rolls.all { it == 0 })
        assertTrue((hit("tyranitar", "alakazam", "crunch") as DamageOutcome.Calculated).physical)
        // Leech Fang: Bug, physical, 80 power.
        val fang = hit("scizor", "alakazam", "leech_fang") as DamageOutcome.Calculated
        assertTrue(fang.physical)
        assertEquals(2.0, fang.effectiveness, 0.0)
        assertEquals(80, ub.move("leech_fang")!!.power)
        val plain = hit("metagross", "tyranitar", "meteor_mash") as DamageOutcome.Calculated
        val crit = DamageCalc.calculate(
            DamageInput(Combatant(ub.species("metagross")!!, 50), Combatant(ub.species("tyranitar")!!, 50), ub.move("meteor_mash")!!, critical = true), ub,
        ) as DamageOutcome.Calculated
        assertEquals(plain.rolls.max() * 1.5, crit.rolls.max().toDouble(), 2.0)
    }

    @Test
    fun `nuzlocke app saves map Difficult and Expert, with every league id`() {
        // The registry carries the keys; import offers them once the games are complete (AppViewModel reads supported games' keys).
        val keys = gameDataRepository.games().mapNotNull { e -> e.nzsav?.let { it to e.id } }.toMap()
        assertEquals(GameId("unbound_difficult"), keys["unbound"])
        assertEquals(GameId("unbound"), keys["unbound_exp"])
        assertNull(NzsavImport.games["unbound"])
        assertEquals("mirskle", NzsavImport.bossId("1_exp", ub))
        assertEquals("jax", NzsavImport.bossId("c_exp", ub))
        assertEquals("maxima", NzsavImport.bossId("mb1_exp", ub))
        assertEquals("mirskle", NzsavImport.bossId("1", difficult))
        assertEquals("zeph_shadow_base", NzsavImport.bossId("sh6", difficult))
        assertEquals("aklove_ruins_of_void", NzsavImport.bossId("lr5", difficult))
    }
}
