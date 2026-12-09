package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.AttackStyle
import com.twentygx.tgxlocke.domain.logic.Gen3
import com.twentygx.tgxlocke.domain.logic.NatureGrade
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.SpeedNeed
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Species
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NatureGradesTest {
    private fun sp(id: String): Species = data.species(id)!!
    private fun nature(name: String) = Natures.byName(name)!!
    private fun grade(speciesId: String, natureName: String) = NatureGrades.forSpecies(data, speciesId, nature(natureName))!!

    @Test
    fun `Jolly is bad on Alakazam because it lowers its main stat`() {
        val g = grade("alakazam", "jolly")
        assertEquals(NatureGrade.BAD, g.grade)
        assertEquals("Jolly lowers Special Attack, Alakazam's main stat", g.best.reason)
    }

    @Test
    fun `Modest and Timid are great on Alakazam`() {
        assertEquals(NatureGrade.GREAT, grade("alakazam", "modest").grade)
        assertEquals(NatureGrade.GREAT, grade("alakazam", "timid").grade)
        // Smogon's sets agree, and say so.
        assertTrue(grade("alakazam", "timid").best.smogonSets.isNotEmpty())
        val best = NatureGrades.bestNatures(data, "alakazam").single()
        assertEquals("alakazam", best.first.id)
        assertEquals(setOf("Modest", "Timid"), best.second.map { it.name }.toSet())
    }

    @Test
    fun `lowering a fast Pokémon's Speed is poor, not fine`() {
        val g = grade("alakazam", "quiet")
        assertEquals(NatureGrade.POOR, g.grade)
        assertTrue(g.best.reason, g.best.reason.contains("Speed"))
    }

    @Test
    fun `Gyarados is graded on the Gen 3 type split, not on its Water typing`() {
        val p = NatureGrades.profile(data, sp("gyarados"))
        // Water and Dragon are special in Gen 3, so its Attack only reaches Normal, Flying and Ground moves.
        assertEquals(AttackStyle.PHYSICAL, p.style)
        assertEquals(SpeedNeed.HIGH, p.speed)
        val physical = p.bestPhysical!!
        assertTrue(Gen3.isPhysical(physical.type))
        assertTrue(physical.type in setOf(PokemonType.NORMAL, PokemonType.FLYING, PokemonType.GROUND))
        assertEquals(PokemonType.WATER, p.bestSpecial!!.type)
        assertEquals("Water is special in Gen 3, so Gyarados's physical attacks are Normal and Ground moves.", p.splitNote)

        assertEquals(NatureGrade.GREAT, grade("gyarados", "adamant").grade)
        assertEquals(NatureGrade.GREAT, grade("gyarados", "jolly").grade)
        assertEquals(NatureGrade.BAD, grade("gyarados", "modest").grade)
        // A Magikarp is graded as the Gyarados it becomes.
        assertEquals(NatureGrade.GREAT, grade("magikarp", "adamant").grade)
    }

    @Test
    fun `Eevee is graded per evolution it can reach in FRLG`() {
        val finals = NatureGrades.finalEvolutions(data, "eevee").map { it.id }
        // Espeon and Umbreon need a clock, which FRLG lacks.
        assertEquals(setOf("vaporeon", "jolteon", "flareon"), finals.toSet())
        val modest = grade("eevee", "modest")
        assertTrue(modest.branched)
        assertEquals(finals.toSet(), modest.branches.map { it.against.id }.toSet())
        // Jolly hurts the special Eeveelutions; the grade is its best branch.
        val jolly = grade("eevee", "jolly")
        assertEquals(NatureGrade.BAD, jolly.branches.first { it.against.id == "vaporeon" }.grade)
        assertEquals(jolly.branches.minOf { it.grade.ordinal }, jolly.grade.ordinal)
    }

    @Test
    fun `other branching lines show each obtainable final form`() {
        assertEquals(setOf("vileplume", "bellossom"), NatureGrades.finalEvolutions(data, "oddish").map { it.id }.toSet())
        assertEquals(setOf("poliwrath", "politoed"), NatureGrades.finalEvolutions(data, "poliwag").map { it.id }.toSet())
        assertEquals(setOf("hitmonlee", "hitmonchan", "hitmontop"), NatureGrades.finalEvolutions(data, "tyrogue").map { it.id }.toSet())
        // Feebas can't become Milotic in FRLG, so it is graded as itself.
        assertEquals(listOf("feebas"), NatureGrades.finalEvolutions(data, "feebas").map { it.id })
    }

    @Test
    fun `an Abra is graded as Alakazam`() {
        val g = grade("abra", "jolly")
        assertFalse(g.branched)
        assertEquals("alakazam", g.best.against.id)
        assertEquals(NatureGrade.BAD, g.grade)
        assertTrue(g.best.reason.contains("Alakazam"))
        assertEquals(
            NatureGrades.ranked(data, "alakazam").map { it.nature to it.grade },
            NatureGrades.ranked(data, "abra").map { it.nature to it.grade },
        )
    }

    @Test
    fun `neutral natures are always neutral`() {
        val neutral = Natures.all.filter { it.neutral }
        assertEquals(setOf("Hardy", "Docile", "Serious", "Bashful", "Quirky"), neutral.map { it.name }.toSet())
        data.species.forEach { s ->
            neutral.forEach { n ->
                val g = NatureGrades.forSpecies(data, s.id, n)!!
                assertEquals("${n.name} ${s.name}", NatureGrade.NEUTRAL, g.grade)
            }
        }
    }

    @Test
    fun `ranking lists all 25 natures, best first`() {
        val ranked = NatureGrades.ranked(data, "gengar")
        assertEquals(25, ranked.size)
        assertEquals(ranked.sortedBy { it.grade.ordinal }.map { it.grade }, ranked.map { it.grade })
        assertEquals(NatureGrade.GREAT, ranked.first().grade)
    }

    @Test
    fun `Smogon's main pick lifts a nature but doesn't overrule the moves`() {
        // Venusaur's special STABs decide its style in-game; Smogon's physical sets can't make Adamant great.
        assertEquals(AttackStyle.SPECIAL, NatureGrades.profile(data, sp("venusaur")).style)
        val adamant = grade("venusaur", "adamant")
        assertTrue(adamant.grade.ordinal > NatureGrade.GOOD.ordinal)
        // Alakazam's minority Physical Trick set (Lonely) lifts Lonely a step, from Poor to Neutral.
        val lonely = grade("alakazam", "lonely")
        assertEquals(NatureGrade.NEUTRAL, lonely.grade)
        assertTrue(lonely.best.reason, lonely.best.reason.contains("Physical Trick"))
    }

    @Test
    fun `nature labels use the short stat names`() {
        assertEquals("+SpAtk −Atk", nature("modest").effect)
        assertEquals("+Spd −SpAtk", nature("jolly").effect)
        assertEquals("+SpDef −Spd", nature("sassy").effect)
        assertEquals("Neutral", nature("hardy").effect)
    }
}
