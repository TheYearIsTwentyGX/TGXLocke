package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.TeamAnalysis
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * The synthetic ROM hack (fixtures/games/tiny_hack, over LeafGreen) and its difficulty variant
 * (tiny_hack_hard, over tiny_hack): every patched file reaches the domain, mechanics are
 * overridden per game, and LeafGreen itself is untouched.
 */
class HackMechanicsTest {
    @Test
    fun `the registry lists both hacks with their resolved mechanics`() {
        val games = hackRepository.games().associateBy { it.id.value }
        val hack = games.getValue("tiny_hack")
        assertEquals(GameId.LeafGreen, hack.hack?.base)
        assertEquals(GameStatus.PREVIEW, hack.status)
        assertEquals("firered_leafgreen", hack.versionGroup)
        assertEquals(CategorySplit.PER_MOVE, hack.mechanics.categorySplit)
        assertEquals(TypeChartEra.GEN6_PLUS, hack.mechanics.typeChart)
        assertEquals("boulder", hack.mechanics.badgeBoosts[com.twentygx.tgxlocke.domain.model.Stat.ATK])
        assertEquals("Team Tiny", hack.evilTeam)
        val hard = games.getValue("tiny_hack_hard")
        assertEquals(GameId("tiny_hack"), hard.hack?.base)
        assertEquals("Tiny Hack (Hard)", hard.name)
        assertEquals(hack.mechanics, hard.mechanics)
        assertEquals(CategorySplit.BY_TYPE, games.getValue("leafgreen").mechanics.categorySplit)
    }

    @Test
    fun `Fairy exists only in the hack, with the Gen 6 chart`() {
        assertTrue(PokemonType.FAIRY in tinyHack.types)
        assertFalse(PokemonType.FAIRY in data.types)
        val dratini = tinyHack.species("dratini")!!.types
        assertEquals(2.0, tinyHack.effectiveness(PokemonType.FAIRY, dratini), 0.0)
        assertEquals(0.0, tinyHack.effectiveness(PokemonType.DRAGON, listOf(PokemonType.FAIRY)), 0.0)
        assertEquals(1.0, tinyHack.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
        assertEquals(0.5, data.effectiveness(PokemonType.GHOST, listOf(PokemonType.STEEL)), 0.0)
    }

    @Test
    fun `species, abilities, moves and learnsets are patched and new ones added`() {
        assertEquals(listOf(PokemonType.FAIRY), tinyHack.species("clefairy")!!.types)
        val bulbasaur = tinyHack.species("bulbasaur")!!.baseStats!!
        assertEquals(80, bulbasaur.spa)
        assertEquals(45, bulbasaur.hp)
        val tinymon = tinyHack.species("tinymon")!!
        assertEquals(387, tinymon.dex)
        assertEquals("Pixilate", tinyHack.abilityName("pixilate"))
        assertEquals(PokemonType.FAIRY, tinyHack.move("play_rough")!!.type)
        assertTrue(tinyHack.learnsets["bulbasaur"]!!.any { it.moveId == "play_rough" && it.level == 5 })
        assertTrue(tinyHack.learnsets["tinymon"]!!.any { it.moveId == "moonblast" })
        assertEquals(386, data.species.size)
        assertEquals(387, tinyHack.species.size)
    }

    @Test
    fun `the split is per move in the hack, so Bite hits with Attack`() {
        val bite = tinyHack.move("bite")!!
        assertEquals(MoveCategory.PHYSICAL, tinyHack.game.mechanics.categoryOf(bite))
        assertEquals(MoveCategory.SPECIAL, data.game.mechanics.categoryOf(data.move("bite")!!))
        fun hit(d: GameData) = DamageCalc.calculate(
            DamageInput(Combatant(d.species("mightyena")!!, 30), Combatant(d.species("gengar")!!, 30), d.move("bite")!!),
            d,
        ) as DamageOutcome.Calculated
        assertTrue(hit(tinyHack).physical)
        assertFalse(hit(data).physical)
    }

    @Test
    fun `team analysis gains a Fairy row in the hack only`() {
        val run = newRun(game = tinyHack)
        assertTrue(TeamAnalysis.analyse(TeamAnalysis.members(run, tinyHack, false), tinyHack).defense.any { it.type == PokemonType.FAIRY })
        assertFalse(TeamAnalysis.analyse(TeamAnalysis.members(newRun(), data, false), data).defense.any { it.type == PokemonType.FAIRY })
    }

    @Test
    fun `Route 1 uses the patched tables, with a night table and a new method`() {
        val run = newRun(Ruleset.Nuzlocke, game = tinyHack)
        val place = RouteBuilder.build(run, tinyHack).filterIsInstance<RouteEntry.Place>().first { it.locationId == "route_1" }
        val slot = place.slots.first { it.key == "route_1" }
        val candidates = EncounterOptions.candidates(slot, run, tinyHack).associateBy { it.species.id }
        assertEquals(setOf("tinymon", "pidgey", "rattata", "spearow"), candidates.keys)
        val tinymon = candidates.getValue("tinymon")
        assertEquals(60, tinymon.oddsAfterDupes[EncounterTable(EncounterMethod.LAND)])
        assertEquals(30, tinymon.oddsAfterDupes[EncounterTable(EncounterMethod.LAND, listOf("time:night"))])
        assertEquals("Headbutt", EncounterMethod("headbutt").label)
        assertEquals("Grass or cave, Night", EncounterTable(EncounterMethod.LAND, listOf("time:night")).label)
    }

    @Test
    fun `enforced caps win, and the hard variant inherits the hack and raises them`() {
        val brock = tinyHack.boss("brock")!!
        assertEquals(13, brock.levelCap(null))
        assertEquals(15, brock.teamFor(null).party.maxOf { it.level })
        assertEquals(14, data.boss("brock")!!.levelCap(null))
        val hard = tinyHackHard.boss("brock")!!
        assertEquals(18, hard.levelCap(null))
        assertEquals(listOf(18, 20), hard.teamFor(null).party.map { it.level })
        // Everything else comes from tiny_hack.
        assertNotNull(tinyHackHard.species("tinymon"))
        assertEquals(listOf(PokemonType.FAIRY), tinyHackHard.species("clefairy")!!.types)
        assertEquals(CategorySplit.PER_MOVE, tinyHackHard.game.mechanics.categorySplit)
        val run = newRun(Ruleset.Nuzlocke.copy(levelCaps = com.twentygx.tgxlocke.domain.model.LevelCapScope.GYMS), game = tinyHackHard)
        assertEquals("brock" to 18, LevelCaps.next(run, tinyHackHard)!!.let { it.boss.id to it.level })
    }
}
