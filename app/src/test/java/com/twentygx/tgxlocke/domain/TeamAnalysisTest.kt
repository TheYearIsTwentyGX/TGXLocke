package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Gen3
import com.twentygx.tgxlocke.domain.logic.Matchups
import com.twentygx.tgxlocke.domain.logic.TeamAnalysis
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.PokemonType.*
import com.twentygx.tgxlocke.domain.model.Run
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TeamAnalysisTest {
    private val game = RealBattleData.game

    private fun run(vararg mons: Triple<String, String, List<String>>): Run {
        var r = newRun(starter = null)
        mons.forEachIndexed { i, (key, species, moves) ->
            r = EncounterEdits.log(r, key, species, EncounterStatus.CAPTURED, 10L + i, metLevel = 20).ok()
            r = EncounterEdits.update(r, key, 20L + i) { it.copy(moves = moves) }.ok()
        }
        return r
    }

    private fun report(r: Run, box: Boolean = false) = TeamAnalysis.analyse(TeamAnalysis.members(r, game, box), game)

    // --- the type chart as Gen 3 has it ----------------------------------------------------------

    @Test
    fun `Gen 3 quirks of the type chart`() {
        // Steel resists Ghost and Dark in Gen 3 (it stopped in Gen 6).
        assertEquals(0.5, Gen3.effectiveness(game, GHOST, listOf(STEEL)), 0.0)
        assertEquals(0.5, Gen3.effectiveness(game, DARK, listOf(STEEL)), 0.0)
        assertEquals(0.0, Gen3.effectiveness(game, POISON, listOf(STEEL)), 0.0)
        assertEquals(0.0, Gen3.effectiveness(game, NORMAL, listOf(GHOST)), 0.0)
        assertEquals(0.0, Gen3.effectiveness(game, GROUND, listOf(FLYING)), 0.0)
        // Dual types multiply: Rock is 4x against Fire/Flying, Ice 4x against Grass/Flying.
        assertEquals(4.0, Gen3.effectiveness(game, ROCK, listOf(FIRE, FLYING)), 0.0)
        assertEquals(4.0, Gen3.effectiveness(game, ICE, listOf(GRASS, FLYING)), 0.0)
        assertEquals(0.25, Gen3.effectiveness(game, GRASS, listOf(GRASS, POISON)), 0.0)
        // An immunity wins whatever the other type is.
        assertEquals(0.0, Gen3.effectiveness(game, GROUND, listOf(WATER, FLYING)), 0.0)
    }

    // --- defence ----------------------------------------------------------------------------------

    @Test
    fun `defence rows count weak resisting and immune members`() {
        val r = run(
            Triple("a", "charizard", emptyList()), // Fire/Flying
            Triple("b", "golbat", emptyList()), // Poison/Flying
            Triple("c", "geodude", emptyList()), // Rock/Ground
        )
        val rep = report(r)
        val rock = rep.defense.first { it.type == ROCK }
        assertEquals(listOf("charizard"), rock.doubleWeak.map { it.member.species.id })
        assertEquals(setOf("charizard", "golbat"), rock.weak.map { it.member.species.id }.toSet())
        // Rock against Rock/Ground is 1 x 0.5: Geodude resists it.
        assertEquals(listOf("geodude"), rock.resists.map { it.member.species.id })
        val ground = rep.defense.first { it.type == GROUND }
        assertEquals(setOf("charizard", "golbat"), ground.immune.map { it.member.species.id }.toSet())
        assertEquals(listOf("geodude"), ground.weak.map { it.member.species.id })
    }

    @Test
    fun `shared weaknesses need two members and come worst first`() {
        val rep = report(run(
            Triple("a", "charizard", emptyList()),
            Triple("b", "pidgeot", emptyList()),
            Triple("c", "zubat", emptyList()),
        ))
        val shared = rep.sharedWeaknesses.map { it.type }
        // All three are Flying: Electric, Ice and Rock hit them all.
        assertTrue(shared.containsAll(listOf(ELECTRIC, ICE, ROCK)))
        assertEquals(3, rep.sharedWeaknesses.first().weak.size)
        // Nothing shares Water: only Charizard is weak to it.
        assertFalse(WATER in shared)
    }

    @Test
    fun `an unanswered type hits someone while nobody resists it`() {
        val rep = report(run(Triple("a", "charizard", emptyList()), Triple("b", "pidgeot", emptyList())))
        assertTrue(ELECTRIC in rep.unanswered.map { it.type })
        // Ground is ignored by both flying types: answered.
        assertFalse(GROUND in rep.unanswered.map { it.type })
    }

    @Test
    fun `abilities that grant immunities are counted`() {
        val rep = report(run(Triple("a", "gastly", emptyList())))
        // Gastly is Ghost/Poison with Levitate: Ground does nothing.
        assertEquals(0.0, rep.defense.first { it.type == GROUND }.cells.single().multiplier, 0.0)
        val member = rep.members.single()
        assertEquals(0.0, Matchups.incoming(game, GROUND, member), 0.0)
    }

    @Test
    fun `thick fat halves fire and ice`() {
        var r = run(Triple("a", "snorlax", emptyList()))
        r = EncounterEdits.update(r, "a", 99) { it.copy(ability = "thick_fat") }.ok()
        val m = TeamAnalysis.members(r, game, false).single()
        assertEquals(0.5, Matchups.incoming(game, FIRE, m), 0.0)
        assertEquals(2.0, Matchups.incoming(game, FIGHTING, m), 0.0)
    }

    // --- offence ----------------------------------------------------------------------------------

    @Test
    fun `coverage comes from known damaging moves`() {
        val rep = report(run(Triple("a", "pikachu", listOf("thunderbolt", "growl"))))
        val member = rep.members.single()
        assertTrue(member.attackFromMoves)
        assertEquals(setOf(ELECTRIC), member.attackTypes)
        assertEquals(setOf(WATER, FLYING), rep.coverage.filter { it.covered }.map { it.type }.toSet())
    }

    @Test
    fun `members with no damaging moves fall back to their own types`() {
        val rep = report(run(Triple("a", "bulbasaur", listOf("growl"))))
        val member = rep.members.single()
        assertFalse(member.attackFromMoves)
        assertEquals(setOf(GRASS, POISON), member.attackTypes)
        // Grass hits Water, Ground, Rock; Poison hits Grass.
        assertEquals(setOf(WATER, GROUND, ROCK, GRASS), rep.coverage.filter { it.covered }.map { it.type }.toSet())
    }

    @Test
    fun `uncovered types are the ones nobody hits super-effectively`() {
        val rep = report(run(Triple("a", "pikachu", listOf("thunderbolt")), Triple("b", "squirtle", listOf("water_gun"))))
        val covered = rep.coverage.filter { it.covered }.map { it.type }.toSet()
        assertEquals(setOf(WATER, FLYING, FIRE, GROUND, ROCK), covered)
        assertEquals(PokemonType.entries.toSet() - covered, rep.uncovered.toSet())
    }

    // --- who is in the group ----------------------------------------------------------------------

    @Test
    fun `the box is included only when asked`() {
        var r = run(Triple("a", "pikachu", emptyList()))
        for (i in 0 until 6) r = EncounterEdits.log(r, "t$i", "rattata", EncounterStatus.CAPTURED, 100L + i).ok()
        // Seven catches: six on the team, the seventh is in the box.
        assertEquals(6, TeamAnalysis.members(r, game, false).size)
        val withBox = TeamAnalysis.members(r, game, true)
        assertEquals(7, withBox.size)
        assertEquals(6, withBox.count { it.onTeam })
    }

    @Test
    fun `dead and planned Pokémon are not analysed`() {
        var r = run(Triple("a", "pikachu", emptyList()))
        r = EncounterEdits.log(r, "p", "rattata", null, 50).ok()
        r = EncounterEdits.log(r, "d", "zubat", EncounterStatus.DEAD, 51).ok()
        assertEquals(listOf("pikachu"), TeamAnalysis.members(r, game, true).map { it.species.id })
    }

    @Test
    fun `an empty chart is flagged rather than reported as all neutral`() {
        val bare = com.twentygx.tgxlocke.domain.model.GameData(
            game = game.game, species = game.species, moves = game.moves, learnsets = emptyMap(), locations = emptyList(),
            specials = emptyList(), bosses = emptyList(), starters = emptyList(),
        )
        val r = run(Triple("a", "pikachu", emptyList()))
        val members = TeamAnalysis.members(r, bare, false)
        assertTrue(TeamAnalysis.analyse(members, bare).noChart)
    }
}
