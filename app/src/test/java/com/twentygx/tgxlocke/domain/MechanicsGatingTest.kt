package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.Matchups
import com.twentygx.tgxlocke.domain.logic.Member
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.SourceKind
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.VersionGroups
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * The rules consult the game's [com.twentygx.tgxlocke.domain.model.Mechanics]: LeafGreen's data
 * read under Crystal's rules (no natures, no abilities) and under the tiny hack's (per-move split).
 */
class MechanicsGatingTest {
    private val crystal = data.withMechanics(VersionGroups.byId("crystal")!!.mechanics)
    private val adamant = Natures.byName("Adamant")!!

    @Test
    fun `no nature grades where the game has no natures`() {
        assertTrue(NatureGrades.ranked(data, "gyarados").isNotEmpty())
        assertNotNull(NatureGrades.forSpecies(data, "gyarados", adamant))
        assertTrue(NatureGrades.ranked(crystal, "gyarados").isEmpty())
        assertNull(NatureGrades.forSpecies(crystal, "gyarados", adamant))
        assertTrue(NatureGrades.bestNatures(crystal, "magikarp").isEmpty())
    }

    @Test
    fun `ability immunities count only where the game has abilities`() {
        val gengar = data.species("gengar")!!
        val member = Member("x", gengar, "", 50, null, "levitate", emptyList(), onTeam = true)
        assertEquals(0.0, Matchups.incoming(data, PokemonType.GROUND, member), 0.0)
        assertEquals(2.0, Matchups.incoming(crystal, PokemonType.GROUND, member), 0.0)
    }

    @Test
    fun `the split note follows the game's split`() {
        // By type (Gen 3): Water is special, so Gyarados's Attack misses its STAB.
        assertNotNull(NatureGrades.profile(data, data.species("gyarados")!!).splitNote)
        // Per move: a type has moves on both sides, so there is nothing to explain.
        assertNull(NatureGrades.profile(tinyHack, tinyHack.species("gyarados")!!).splitNote)
    }

    @Test
    fun `egg moves are timed by the game's day-care`() {
        val egg = Movesets.sources(data, data.species("alakazam")!!, "fire_punch").single { it.kind == SourceKind.EGG }
        assertEquals("Egg move: breed it at the Four Island Day-Care", egg.how)
        val noDayCare = data.withMechanics(data.game.mechanics.copy(breeding = null))
        assertTrue(Movesets.sources(noDayCare, noDayCare.species("alakazam")!!, "fire_punch").none { it.kind == SourceKind.EGG })
    }

    @Test
    fun `labels come from the game, not FRLG`() {
        assertEquals("Team Rocket", BossGroup.EVIL_TEAM.labelIn(data.game))
        assertEquals("Team Tiny", BossGroup.EVIL_TEAM.labelIn(tinyHack.game))
        assertEquals("Gym leaders", BossGroup.GYM_LEADER.labelIn(tinyHack.game))
        val umbreon = data.species("eevee")!!.evolutions.first { it.to == "umbreon" }
        assertEquals("Not possible in LeafGreen", EvolutionText.blocker(umbreon, true, data.game))
    }
}
