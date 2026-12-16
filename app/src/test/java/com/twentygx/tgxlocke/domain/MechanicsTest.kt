package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import com.twentygx.tgxlocke.domain.model.VersionGroups
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** The registry and the per-generation mechanics defaults. */
class MechanicsTest {
    @Test
    fun `the registry resolves LeafGreen to the FRLG version group with Gen 3 rules`() {
        val game = gameDataRepository.games().first { it.id == GameId.LeafGreen }
        assertEquals("firered_leafgreen", game.versionGroup)
        assertEquals(GameStatus.COMPLETE, game.status)
        assertNull(game.hack)
        val m = game.mechanics
        assertEquals(StatModel.MODERN, m.statModel)
        assertEquals(CategorySplit.BY_TYPE, m.categorySplit)
        assertEquals(DamageFormula.GEN3, m.damageFormula)
        assertEquals("boulder", m.badgeBoosts[Stat.ATK])
        assertEquals("four_island", m.breeding?.locationId)
        assertTrue(m.natures && m.abilities)
        assertEquals(game.mechanics, data.game.mechanics)
    }

    @Test
    fun `FireRed is complete, and a game with no data is coming soon`() {
        val games = gameDataRepository.games()
        val fr = games.first { it.id == GameId("firered") }
        assertEquals(GameStatus.COMPLETE, fr.status)
        assertTrue(!fr.isPreview && fr.supported)
        assertEquals(GameStatus.COMING_SOON, games.first { it.id == GameId("diamond") }.status)
    }

    @Test
    fun `Gen 1 and 2 have no natures or abilities and use DVs`() {
        val rby = VersionGroups.byId("red_blue")!!.mechanics
        assertEquals(StatModel.GEN1_SPECIAL, rby.statModel)
        assertFalse(rby.natures || rby.abilities || rby.genders || rby.heldItems)
        assertEquals(TypeChartEra.GEN1, rby.typeChart)
        val gsc = VersionGroups.byId("crystal")!!.mechanics
        assertEquals(StatModel.GEN2_DV, gsc.statModel)
        assertFalse(gsc.natures || gsc.abilities)
        assertTrue(gsc.genders && gsc.heldItems)
        assertTrue("time" in gsc.encounterConditions)
        assertEquals("DVs", gsc.ivLabel)
        assertEquals("Stat Exp", gsc.evLabel)
    }

    @Test
    fun `the split follows the type up to Gen 3 and the move from Gen 4`() {
        val bite = data.move("bite")!!
        assertEquals(MoveCategory.SPECIAL, data.game.mechanics.categoryOf(bite))
        val plat = VersionGroups.byId("platinum")!!.mechanics
        assertEquals(MoveCategory.PHYSICAL, plat.categoryOf(bite.copy(category = MoveCategory.PHYSICAL)))
        assertEquals(MoveCategory.STATUS, plat.categoryOf(data.move("growl")!!))
    }

    @Test
    fun `Gen 6 on adds Fairy's chart, a 1·5× crit and 252 EVs`() {
        val xy = Mechanics.forGeneration(6)
        assertEquals(TypeChartEra.GEN6_PLUS, xy.typeChart)
        assertEquals(1.5, xy.critMultiplier, 0.0)
        assertEquals(252, xy.maxEv)
        assertTrue(Mechanics.forGeneration(5).badgeBoosts.isEmpty())
    }

    @Test
    fun `every version group's games are found by id`() {
        VersionGroups.all.forEach { g -> g.games.forEach { assertEquals(g.id, VersionGroups.forGame(it)?.id) } }
        assertNotNull(VersionGroups.forGame("emerald"))
    }
}
