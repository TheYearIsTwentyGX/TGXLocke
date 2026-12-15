package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.BossPrepLogic
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.SourceKind
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Ruby, Sapphire and Emerald resolve through the mechanics model: their game.json names no
 * version group, so the game id picks one, and that group gives the Hoenn badge boosts and day-care.
 */
class HoennMechanicsTest {
    private val hoenn: Map<String, GameData> by lazy {
        listOf("ruby", "sapphire", "emerald").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }

    @Test
    fun `each Hoenn game resolves to its version group with Gen 3 rules`() {
        val groups = mapOf("ruby" to "ruby_sapphire", "sapphire" to "ruby_sapphire", "emerald" to "emerald")
        for ((id, d) in hoenn) {
            val m = d.game.mechanics
            assertEquals(id, groups[id], d.game.versionGroup)
            assertEquals(3, m.generation)
            assertEquals(StatModel.MODERN, m.statModel)
            assertEquals(CategorySplit.BY_TYPE, m.categorySplit)
            assertEquals(DamageFormula.GEN3, m.damageFormula)
            assertEquals(TypeChartEra.GEN2_5, m.typeChart)
            assertTrue(m.natures && m.abilities && m.genders && m.heldItems)
            assertEquals("Smogon ADV", m.smogonLabel)
            assertFalse(PokemonType.FAIRY in d.types)
        }
    }

    @Test
    fun `the Hoenn badges boost stats and every boost names a real badge`() {
        for ((id, d) in hoenn) {
            val boosts = d.game.mechanics.badgeBoosts
            assertEquals(id, mapOf(Stat.ATK to "stone", Stat.SPE to "dynamo", Stat.DEF to "balance", Stat.SPA to "mind", Stat.SPD to "mind"), boosts)
            val badges = d.badges.map { it.id }.toSet()
            assertTrue(id, boosts.values.all { it in badges })
        }
        val emerald = hoenn.getValue("emerald")
        val mon = emerald.boss("roxanne")!!.teamFor(null).party.first()
        val combatant = BossPrepLogic.bossCombatant(mon, emerald.species(mon.speciesId)!!, emerald.game.mechanics)
        assertTrue(combatant.badgeBoosted(Stat.SPE, setOf("dynamo")))
        assertFalse(combatant.badgeBoosted(Stat.SPE, setOf("thunder")))
    }

    @Test
    fun `egg moves wait for the Route 117 Day-Care, and the evil team keeps its own name`() {
        for ((id, d) in hoenn) {
            assertEquals(id, "route_117", d.game.mechanics.breeding?.locationId)
            assertTrue(id, d.location("route_117") != null)
        }
        val emerald = hoenn.getValue("emerald")
        val egg = emerald.learnsets.entries.firstNotNullOf { (sp, moves) ->
            moves.firstOrNull { it.method == com.twentygx.tgxlocke.domain.model.LearnMethod.EGG }?.let { sp to it.moveId }
        }
        val species = emerald.species(egg.first)!!
        val source = Movesets.sources(emerald, species, egg.second).single { it.kind == SourceKind.EGG }
        assertEquals("Egg move: breed it at the Route 117 Day-Care", source.how)
        assertEquals("Team Magma", BossGroup.EVIL_TEAM.labelIn(hoenn.getValue("ruby").game))
        assertEquals("Team Aqua", BossGroup.EVIL_TEAM.labelIn(hoenn.getValue("sapphire").game))
    }
}
