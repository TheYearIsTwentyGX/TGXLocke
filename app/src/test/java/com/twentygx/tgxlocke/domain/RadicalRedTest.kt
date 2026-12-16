package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SetKind
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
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
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Radical Red as the app loads it: data/games/radical_red over FireRed, and its Hardcore mode over
 * that. The per-move split, the Gen 6 chart with Fairy, Gen 9 species and the hack's own caps.
 */
class RadicalRedTest {
    private fun load(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }
    private val rr by lazy { load("radical_red") }
    private val hard by lazy { load("radical_red_hardcore") }

    private val starters = listOf(
        "bulbasaur", "chikorita", "treecko", "turtwig", "snivy", "chespin", "rowlet", "grookey", "sprigatito",
        "charmander", "cyndaquil", "torchic", "chimchar", "tepig", "fennekin", "litten", "scorbunny", "fuecoco",
        "squirtle", "totodile", "mudkip", "piplup", "oshawott", "froakie", "popplio", "sobble", "quaxly",
    )

    @Test
    fun `both modes are complete hacks of FireRed, with the modern split and the Fairy chart`() {
        for (d in listOf(rr, hard)) {
            val g = d.game
            assertEquals(GameStatus.COMPLETE, g.status)
            assertTrue(g.id.value, g.supported && g.isHack)
            assertEquals("firered_leafgreen", g.versionGroup)
            val m = g.mechanics
            assertEquals(CategorySplit.PER_MOVE, m.categorySplit)
            assertEquals(DamageFormula.GEN6_PLUS, m.damageFormula)
            assertEquals(TypeChartEra.GEN6_PLUS, m.typeChart)
            assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
            assertTrue(PokemonType.FAIRY in d.types)
            assertEquals(starters, d.starters)
            assertNotNull(d.species("sprigatito"))
            assertNotNull(d.species("terapagos"))
            assertNotNull(d.species("ursaluna_bloodmoon"))
        }
        assertEquals(GameId("firered"), rr.game.hack?.base)
        assertEquals(GameId("radical_red"), hard.game.hack?.base)
        // Hardcore shares everything but the trainers.
        assertEquals(rr.species.size, hard.species.size)
        assertEquals(rr.bosses.map { it.id }, hard.bosses.map { it.id })
    }

    @Test
    fun `a run starts with each of the 27 starters, and every boss on the route has a team for it`() {
        val beats = mapOf(PokemonType.GRASS to PokemonType.FIRE, PokemonType.FIRE to PokemonType.WATER, PokemonType.WATER to PokemonType.GRASS)
        for (starter in starters) {
            val run = RunEdits.create("r", "", rr.game.id, Ruleset.Nuzlocke, starter, rr, 1)
            assertEquals(starter, run.encounter(RouteBuilder.STARTER_KEY)?.speciesId)
            val bosses = RouteBuilder.build(run, rr).filterIsInstance<RouteEntry.BossStop>()
            assertEquals("rival_oaks_lab", bosses.first().boss.id)
            assertEquals("champion", bosses.last().boss.id)
            assertEquals(rr.bosses.size, bosses.size)
            for (b in bosses) assertTrue("${b.boss.id} for $starter", b.boss.teamFor(starter).party.isNotEmpty())
            // The rival takes a starter of the type that beats the player's.
            val mine = rr.species(starter)!!.types.first()
            val rivals = rr.boss("rival_oaks_lab")!!.teamFor(starter).party
            assertTrue(starter, rivals.any { beats.getValue(mine) in rr.species(it.speciesId)!!.types })
        }
    }

    @Test
    fun `bosses follow the official order, and the caps differ between Normal and Hardcore`() {
        val order = rr.bosses.sortedBy { it.order }.map { it.id }
        assertTrue(order.indexOf("brock") < order.indexOf("misty"))
        assertTrue(order.indexOf("lt_surge") < order.indexOf("erika"))
        assertTrue(order.indexOf("koga") < order.indexOf("blaine"))
        assertTrue(order.indexOf("clair") < order.indexOf("lorelei"))
        val brock = rr.boss("brock")!!.teamFor(null)
        assertEquals(listOf("geodude_alola", "varoom", "onix", "archen"), brock.party.map { it.speciesId })
        assertEquals(15, rr.boss("brock")!!.levelCap(null))
        assertEquals(16, hard.boss("brock")!!.levelCap(null))
        assertEquals(85, rr.boss("champion")!!.levelCap("bulbasaur"))
        // Earth Badge is Clair's in this hack.
        assertEquals("clair", rr.badges.single { it.id == "earth" }.bossId)
        // Hardcore's teams differ from Normal's.
        assertTrue(rr.boss("brock")!!.teamFor(null).party != hard.boss("brock")!!.teamFor(null).party)
    }

    @Test
    fun `Route 1 offers the hack's day and night tables, and lockout runs over the whole route`() {
        val run = newRun(Ruleset.Nuzlocke, starter = "bulbasaur", game = rr)
        val route = RouteBuilder.build(run, rr)
        val r1 = route.filterIsInstance<RouteEntry.Place>().first { it.locationId == "route_1" }
        val candidates = EncounterOptions.candidates(r1.slots.first { it.key == "route_1" }, run, rr).map { it.species.id }.toSet()
        assertTrue(candidates.toString(), candidates.containsAll(setOf("bidoof", "zigzagoon", "mienfoo", "smoliv", "poochyena", "zigzagoon_galar")))
        val analysis = EncounterLockout.analyse(run, rr, route)
        assertTrue("${analysis.openSlots} ${analysis.maxEncounters}", analysis.openSlots > 40 && analysis.maxEncounters > 40)
    }

    @Test
    fun `damage uses the per-move split under the Gen 6 chart with Fairy`() {
        fun hit(attacker: String, defender: String, move: String) =
            DamageCalc.calculate(DamageInput(Combatant(rr.species(attacker)!!, 50), Combatant(rr.species(defender)!!, 50), rr.move(move)!!), rr)
        val moonblast = hit("clefable", "dragonite", "moonblast") as DamageOutcome.Calculated
        assertEquals(2.0, moonblast.effectiveness, 0.0)
        assertFalse(moonblast.physical)
        val dragon = hit("dragonite", "clefable", "dragon_claw") as DamageOutcome.Calculated
        assertEquals(0.0, dragon.effectiveness, 0.0)
        assertTrue(dragon.rolls.all { it == 0 })
        // FireRed's type split is gone: Fire Punch is physical, Shadow Ball special.
        assertTrue((hit("charizard", "venusaur", "fire_punch") as DamageOutcome.Calculated).physical)
        assertFalse((hit("gengar", "alakazam", "shadow_ball") as DamageOutcome.Calculated).physical)
        assertEquals(MoveCategory.PHYSICAL, rr.game.mechanics.categoryOf(rr.move("play_rough")!!))
        // Gen 6: Steel no longer resists Ghost or Dark.
        assertEquals(1.0, rr.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
        assertEquals(1.0, rr.effectiveness(PokemonType.DARK, listOf(PokemonType.STEEL)), 0.0)
        assertEquals(listOf(PokemonType.FAIRY), rr.species("clefairy")!!.types)
        assertEquals(2.0, rr.effectiveness(PokemonType.POISON, rr.species("clefairy")!!.types), 0.0)
    }

    @Test
    fun `the new evolutions read in words, and the gifts are in place`() {
        fun how(from: String, to: String) = EvolutionText.method(rr.species(from)!!.evolutions.first { it.to == to }, rr)
        assertEquals("Level 32 with a Dark-type in the party", how("pancham", "pangoro"))
        assertTrue(how("toxel", "toxtricity"), how("toxel", "toxtricity").contains("Amped"))
        val lapras = rr.specials.first { it.id == "lapras_silph" }
        assertEquals(SpecialType.GIFT, lapras.type)
        assertEquals("silph_co", lapras.locationId)
        assertEquals(SpecialType.EGG, rr.specials.first { it.id == "starter_eggs" }.type)
        assertTrue(rr.specials.any { it.type == SpecialType.TRADE })
    }

    @Test
    fun `natures and movesets fall back to the in-game heuristic over the expanded movepool`() {
        assertNotNull(NatureGrades.noSetsNote(rr))
        assertNotNull(Movesets.noSetsNote(rr))
        for (id in listOf("sprigatito", "garchomp", "kingambit", "dragapult")) {
            assertTrue(id, NatureGrades.ranked(rr, id).isNotEmpty())
            val sets = Movesets.forSpecies(rr, id)
            assertTrue(id, sets.isNotEmpty() && sets.all { it.smogon.isEmpty() && it.inGame.kind == SetKind.IN_GAME })
            assertTrue(id, sets.all { s -> s.inGame.moves.isNotEmpty() && s.inGame.moves.all { it.sources.isNotEmpty() } })
        }
        // Meowscarada's pick uses moves FireRed never had.
        val meow = Movesets.forSpecies(rr, "sprigatito").single().inGame.moves.map { it.move.id }
        val firered = load("firered")
        assertTrue(meow.toString(), meow.any { firered.move(it) == null })
    }

    @Test
    fun `nuzlocke app radred saves map to Normal and Hardcore`() {
        assertEquals(GameId("radical_red"), NzsavImport.games["radred"])
        assertEquals(GameId("radical_red_hardcore"), NzsavImport.games["radred_hard"])
        assertEquals("brock", NzsavImport.bossId("1", rr))
        assertEquals("brock", NzsavImport.bossId("1_hard", hard))
        assertEquals("champion", NzsavImport.bossId("ec", rr))
    }
}
