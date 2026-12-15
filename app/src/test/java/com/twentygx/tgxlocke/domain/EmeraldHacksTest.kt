package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.Learnsets
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * The Emerald ROM hacks as the app loads them (data/games/emerald_imperium and
 * inclement_emerald, each over Emerald, plus their difficulty variants): a run starts with every
 * starter and player, the route and lockout work over the hack's tables, damage follows the
 * Gen 6+ split and chart, and natures and abilities show with the in-game fallback.
 */
class EmeraldHacksTest {
    private fun load(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }
    private val imperium by lazy { load("emerald_imperium") }
    private val imperiumEasy by lazy { load("emerald_imperium_easy") }
    private val inclement by lazy { load("inclement_emerald") }
    private val inclementStrict by lazy { load("inclement_emerald_strict") }
    private val all by lazy { listOf(imperium, imperiumEasy, inclement, inclementStrict) }

    @Test
    fun `every hack is playable, on Emerald's version group with Gen 6+ rules`() {
        for (d in all) {
            val g = d.game
            assertTrue(g.id.value, g.supported && g.isHack)
            assertEquals("emerald", g.versionGroup)
            assertEquals(CategorySplit.PER_MOVE, g.mechanics.categorySplit)
            assertEquals(TypeChartEra.GEN6_PLUS, g.mechanics.typeChart)
            assertTrue(g.mechanics.natures && g.mechanics.abilities && g.mechanics.genders && g.mechanics.heldItems)
            assertEquals(listOf("brendan", "may"), g.players.map { it.id })
            assertTrue(PokemonType.FAIRY in d.types)
        }
        assertEquals(GameId("emerald_imperium"), imperiumEasy.game.hack?.base)
        assertEquals(GameId("inclement_emerald"), inclementStrict.game.hack?.base)
    }

    @Test
    fun `a run starts with each starter and player, and every boss on its route has a team for it`() {
        for (d in all) {
            val starters = d.specials.single { it.type.name == "STARTER" }.speciesOptions
            assertTrue(d.game.id.value, starters.size >= 3)
            for (starter in starters) for (player in d.game.players) {
                val run = com.twentygx.tgxlocke.domain.logic.RunEdits.create("r", "", d.game.id, Ruleset.Nuzlocke, starter, d, 1, player.id)
                assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
                val route = RouteBuilder.build(run, d)
                val bosses = route.filterIsInstance<RouteEntry.BossStop>()
                assertTrue(bosses.size >= 30)
                for (b in bosses) {
                    val team = b.boss.teamFor(starter, player.id)
                    assertTrue("${d.game.id.value} ${b.boss.id} for $starter", team.party.isNotEmpty())
                    if (b.boss.variants.any { it.playerStarter == starter }) assertEquals(starter, team.playerStarter)
                }
            }
        }
    }

    @Test
    fun `the rival's team follows the player's starter and character`() {
        val rival = inclement.boss("rival_rustboro")!!
        assertEquals(42, rival.variants.size)
        val a = rival.teamFor("bulbasaur", "brendan")
        val b = rival.teamFor("bulbasaur", "may")
        // The rival answers the starter's slot in its trio: Bulbasaur and Chikorita share one team, Charmander another.
        assertEquals(a.party, rival.teamFor("chikorita", "brendan").party)
        val c = rival.teamFor("charmander", "brendan")
        assertEquals("brendan", a.player)
        assertEquals("may", b.player)
        assertTrue(a.party != c.party)
    }

    @Test
    fun `Route 101 offers the hack's own table, and lockout analysis runs over the whole route`() {
        val run = newRun(Ruleset.Nuzlocke, starter = "turtwig", game = imperium)
        val route = RouteBuilder.build(run, imperium)
        val place = route.filterIsInstance<RouteEntry.Place>().first { it.locationId == "route_101" }
        val candidates = EncounterOptions.candidates(place.slots.first { it.key == "route_101" }, run, imperium).map { it.species.id }.toSet()
        assertTrue("shinx" in candidates)
        assertTrue(candidates.size > 3)
        // Lockout matches every open slot against the families left: the hack's tables give it plenty.
        val analysis = EncounterLockout.analyse(run, imperium, route)
        assertTrue(analysis.openSlots > 50 && analysis.maxEncounters > 50)

        // Inclement's Honey table is its own method, gated on the Honey item.
        val honey = inclement.location("route_101")!!.areas.flatMap { it.wild }.filter { it.method.id == "honey" }
        assertTrue(honey.any { it.speciesId == "audino" })
        val inc = newRun(Ruleset.Nuzlocke, starter = "bulbasaur", game = inclement)
        assertTrue(EncounterLockout.analyse(inc, inclement).maxEncounters > 50)
    }

    @Test
    fun `damage follows the per-move split and the Fairy chart`() {
        fun hit(d: GameData, attacker: String, defender: String, move: String) =
            DamageCalc.calculate(DamageInput(Combatant(d.species(attacker)!!, 50), Combatant(d.species(defender)!!, 50), d.move(move)!!), d)
        val moonblast = hit(imperium, "clefable", "garchomp", "moonblast") as DamageOutcome.Calculated
        assertEquals(2.0, moonblast.effectiveness, 0.0)
        assertFalse(moonblast.physical)
        val dragon = hit(imperium, "garchomp", "clefable", "dragon_claw") as DamageOutcome.Calculated
        assertEquals(0.0, dragon.effectiveness, 0.0)
        assertTrue(dragon.rolls.all { it == 0 })
        assertTrue((hit(imperium, "mightyena", "gengar", "bite") as DamageOutcome.Calculated).physical)
        assertFalse((hit(imperium, "gengar", "mightyena", "shadow_ball") as DamageOutcome.Calculated).physical)
        assertEquals(MoveCategory.SPECIAL, inclement.game.mechanics.categoryOf(inclement.move("moonblast")!!))
        // Imperium's own typing: Luxray is Electric/Dark, so Fighting hits it for 2.
        assertEquals(listOf(PokemonType.ELECTRIC, PokemonType.DARK), imperium.species("luxray")!!.types)
        assertEquals(2.0, imperium.effectiveness(PokemonType.FIGHTING, imperium.species("luxray")!!.types), 0.0)
    }

    @Test
    fun `natures and abilities show, graded without Smogon, and movesets fall back to the in-game pick`() {
        val luxray = imperium.species("luxray")!!
        assertTrue(luxray.abilities.isNotEmpty() && luxray.abilities.all { imperium.abilityName(it) != it })
        val best = NatureGrades.bestNatures(imperium, "shinx")
        assertTrue(best.single().second.isNotEmpty())
        assertNotNull(NatureGrades.noSetsNote(imperium))
        assertNull(NatureGrades.noSetsNote(load("emerald")))
        val lines = Movesets.forSpecies(imperium, "turtwig")
        assertTrue(lines.all { it.smogon.isEmpty() && it.inGame.moves.isNotEmpty() })
        assertEquals("Smogon has no sets for this hack, so this pick is the only one.", Movesets.noSetsNote(inclement))
    }

    @Test
    fun `moves learned on evolving show as Evo, and the new evolution methods read in words`() {
        val evoMove = imperium.learnsets.entries.firstNotNullOf { (sp, moves) -> moves.firstOrNull { it.level == 0 }?.let { sp } }
        assertEquals("Evo", Learnsets.of(imperium, evoMove).levelUp.first().label)
        fun how(d: GameData, from: String, to: String, i: Int = 0) = EvolutionText.method(d.species(from)!!.evolutions.filter { it.to == to }[i], d)
        assertEquals("Level up at New Mauville", how(imperium, "magneton", "magnezone"))
        assertEquals("Level up knowing Ancient Power", how(imperium, "piloswine", "mamoswine", 1))
        assertEquals("Trade for Shelmet", how(inclement, "karrablast", "escavalier", 1))
        assertEquals("Level up with Remoraid in the party", how(inclement, "mantyke", "mantine"))
        assertEquals("Level 50 in fog", how(imperium, "sliggoo", "goodra", 1))
        assertEquals("Level up with Shelmet in the party", how(inclement, "karrablast", "escavalier"))
        assertTrue(how(inclement, "gligar", "gliscor").startsWith("Level up holding Razor Fang at night"))
        assertTrue(imperium.species.none { it.id.endsWith("_mega") || it.id.endsWith("_primal") })
    }

    @Test
    fun `Easy lowers boss levels by 2, Strict lowers the caps, and relative levels show at the cap`() {
        val rox = imperium.boss("roxanne")!!.teamFor(null).party.map { it.level }
        assertEquals(rox.map { it - 2 }, imperiumEasy.boss("roxanne")!!.teamFor(null).party.map { it.level })
        assertEquals(15, imperium.boss("roxanne")!!.levelCap(null))
        assertEquals(16, inclement.boss("roxanne")!!.levelCap(null))
        assertEquals(14, inclementStrict.boss("roxanne")!!.levelCap(null))
        assertEquals(14, inclementStrict.boss("roxanne")!!.teamFor(null).party.maxOf { it.level })
    }

    @Test
    fun `a nuzlocke app Inclement save maps its rival and Meteor Falls ids`() {
        assertEquals(GameId("inclement_emerald"), NzsavImport.games["incem"])
        assertEquals("rival_rustboro", NzsavImport.bossId("r1b", inclement))
        assertEquals("rival_rustboro", NzsavImport.bossId("r1m", inclement))
        assertEquals("courtney_meteor_falls", NzsavImport.bossId("mc1", inclement))
        assertEquals("champion", NzsavImport.bossId("c", inclement))
        assertNull(NzsavImport.bossId("r9b", inclement))
    }
}
