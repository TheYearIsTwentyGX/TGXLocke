package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.CapCheck
import com.twentygx.tgxlocke.domain.logic.Drafts
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.QuickLevel
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Gender
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Ruleset
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class QuickLevelTest {
    private val starter = RouteBuilder.STARTER_KEY

    /** Bulbasaur at [level], under Brock's cap of 14 when caps are on. */
    private fun run(level: Int?, caps: LevelCapScope = LevelCapScope.OFF, hard: Boolean = false): Run {
        val r = newRun(Ruleset.Nuzlocke.copy(levelCaps = caps, hardLevelCaps = hard))
        // Beat the lab rival so Brock (14) sets the cap in every scope.
        val past = RunEdits.beatBoss(r, "rival_oaks_lab", 2)
        return EncounterEdits.update(past, starter, 3) { it.copy(level = level) }.ok()
    }

    @Test fun `one tap is one level`() {
        val after = QuickLevel.apply(run(9), data, starter, 1, 10).ok()
        assertEquals(10, after.encounter(starter)!!.level)
    }

    @Test fun `a long press takes a level back, down to 1`() {
        assertEquals(8, QuickLevel.apply(run(9), data, starter, -1, 10).ok().encounter(starter)!!.level)
        assertEquals("Level 1 is as low as it goes.", QuickLevel.apply(run(1), data, starter, -1, 10).rejected())
    }

    @Test fun `no level yet starts from the met level`() {
        // The starter is logged met at 5 with level 5; drop the level to see the fallback.
        val r = run(null)
        assertEquals(5, r.encounter(starter)!!.metLevel)
        assertEquals(6, QuickLevel.apply(r, data, starter, 1, 10).ok().encounter(starter)!!.level)
    }

    @Test fun `no level and no met level asks for one`() {
        val r = EncounterEdits.update(run(null), starter, 4) { it.copy(metLevel = null) }.ok()
        assertEquals("Set its level first: tap Edit.", QuickLevel.apply(r, data, starter, 1, 10).rejected())
    }

    @Test fun `level 100 is the top`() {
        assertEquals("It's already level 100.", QuickLevel.apply(run(100), data, starter, 1, 10).rejected())
    }

    @Test fun `the dead and the missed don't level`() {
        val dead = EncounterEdits.markDead(run(9), starter, Death(DeathCause.WILD), 5).ok()
        assertEquals("Only a Pokémon you have can level up.", QuickLevel.apply(dead, data, starter, 1, 10).rejected())
        val missed = EncounterEdits.log(run(9), "route_1", "pidgey", EncounterStatus.MISSED, 5, 3).ok()
        assertEquals("Only a Pokémon you have can level up.", QuickLevel.apply(missed, data, "route_1", 1, 10).rejected())
    }

    @Test fun `with caps off there is no cap and no warning`() {
        val step = QuickLevel.step(run(30), data, starter)!!
        assertNull(step.cap)
        assertEquals(CapCheck.UNDER, step.check)
        assertTrue(step.allowed)
    }

    @Test fun `a hard cap allows reaching the cap and refuses passing it`() {
        val toCap = QuickLevel.step(run(13, LevelCapScope.GYMS, hard = true), data, starter)!!
        assertEquals(CapCheck.AT, toCap.check)
        assertTrue(toCap.allowed)

        val past = QuickLevel.apply(run(14, LevelCapScope.GYMS, hard = true), data, starter, 1, 10).rejected()
        assertEquals("Hard level cap: nothing goes past level 14 before Brock.", past)
    }

    @Test fun `a hard cap still lets a Pokemon over it come back down`() {
        val after = QuickLevel.apply(run(16, LevelCapScope.GYMS, hard = true), data, starter, -1, 10).ok()
        assertEquals(15, after.encounter(starter)!!.level)
    }

    @Test fun `a soft cap allows passing it and says so`() {
        val r = run(14, LevelCapScope.GYMS, hard = false)
        val step = QuickLevel.step(r, data, starter)!!
        assertTrue(step.allowed)
        assertTrue(step.overCap)
        assertEquals(15, QuickLevel.apply(r, data, starter, 1, 10).ok().encounter(starter)!!.level)
        assertTrue(QuickLevel.message("Sprout", step, data).endsWith("That's over the level cap of 14."))
    }

    @Test fun `the hint names the move the next level teaches`() {
        // Bulbasaur learns Vine Whip at 10 and Razor Leaf at 20 in FRLG.
        val step = QuickLevel.step(run(9), data, starter)!!
        assertEquals(listOf("vine_whip"), step.learns)
        assertEquals("Learns Vine Whip", QuickLevel.hint(step, data))
        assertEquals("Learns Razor Leaf", QuickLevel.hint(QuickLevel.step(run(19), data, starter), data))
        assertEquals("Sprout is level 20 and learns Razor Leaf.", QuickLevel.message("Sprout", QuickLevel.step(run(19), data, starter)!!, data))
    }

    @Test fun `two moves at one level are both named`() {
        // Poisonpowder (as the data spells it) and Sleep Powder both arrive at 15.
        assertEquals("Learns Poisonpowder and Sleep Powder", QuickLevel.hint(QuickLevel.step(run(14), data, starter), data))
    }

    @Test fun `quiet levels have no hint`() {
        assertNull(QuickLevel.hint(QuickLevel.step(run(11), data, starter), data))
    }

    @Test fun `the evolution level is called out`() {
        val step = QuickLevel.step(run(15), data, starter)!!
        assertEquals(listOf("ivysaur"), step.evolvesInto)
        assertEquals("Can evolve into Ivysaur", QuickLevel.hint(step, data))
        assertEquals("Sprout is level 16. It can evolve into Ivysaur.", QuickLevel.message("Sprout", step, data))
    }

    @Test fun `a refused step has no hint`() {
        assertNull(QuickLevel.hint(QuickLevel.step(run(14, LevelCapScope.GYMS, hard = true), data, starter), data))
    }

    @Test fun `levelling journals nothing, so the timeline isn't flooded`() {
        val before = run(9)
        val after = QuickLevel.apply(before, data, starter, 1, 10).ok()
        assertEquals(before.journal, Journal.record(before, after, data, 10).journal)
    }

    @Test fun `a Pokemon's own journal lists only its entries`() {
        var r = newRun()
        r = Journal.record(r, EncounterEdits.log(r, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok(), data, 2)
        r = Journal.record(r, EncounterEdits.log(r, "route_2", "caterpie", EncounterStatus.CAPTURED, 3, 4).ok(), data, 3)
        r = Journal.record(r, EncounterEdits.evolve(r, "route_2", "metapod", 4).ok(), data, 4)
        val mine = Journal.about(r, "route_2")
        assertEquals(listOf(JournalKind.CAUGHT, JournalKind.EVOLVED), mine.map { it.kind })
    }
}

class DraftsTest {
    private val saved = Encounter("route_1", "pidgey", EncounterStatus.CAPTURED, nickname = "Gale", level = 12, metLevel = 3, moves = listOf("gust", "tackle"))

    @Test fun `an untouched draft is clean`() {
        assertFalse(Drafts.isDirty(saved, saved))
    }

    @Test fun `empty move slots and stray spaces are not changes`() {
        assertFalse(Drafts.isDirty(saved.copy(moves = listOf("gust", "tackle", "", "")), saved))
        assertFalse(Drafts.isDirty(saved.copy(nickname = "Gale "), saved))
        assertFalse(Drafts.isDirty(saved.copy(updatedAt = 99), saved))
    }

    @Test fun `any changed detail makes it dirty`() {
        assertTrue(Drafts.isDirty(saved.copy(nickname = "Breeze"), saved))
        assertTrue(Drafts.isDirty(saved.copy(level = 13), saved))
        assertTrue(Drafts.isDirty(saved.copy(gender = Gender.FEMALE), saved))
        assertTrue(Drafts.isDirty(saved.copy(nature = "jolly"), saved))
        assertTrue(Drafts.isDirty(saved.copy(heldItem = "Oran Berry"), saved))
        assertTrue(Drafts.isDirty(saved.copy(moves = listOf("gust", "quick_attack")), saved))
    }

    @Test fun `a rebase keeps the player's edits and follows the rest`() {
        val draft = saved.copy(nickname = "Breeze")
        // Meanwhile the saved Pokémon levelled up and evolved.
        val now = saved.copy(speciesId = "pidgeotto", level = 18)
        val rebased = Drafts.rebase(draft, base = saved, now = now)
        assertEquals("Breeze", rebased.nickname)
        assertEquals(18, rebased.level)
        assertEquals("pidgeotto", rebased.speciesId)
        assertTrue(Drafts.isDirty(rebased, now))
        // With no edits, a rebase is just the new saved state.
        assertFalse(Drafts.isDirty(Drafts.rebase(saved, saved, now), now))
    }

    @Test fun `saving writes the details and leaves status and death alone`() {
        val dead = saved.copy(status = EncounterStatus.DEAD, death = Death(DeathCause.WILD))
        val draft = saved.copy(nickname = "Breeze", status = EncounterStatus.CAPTURED, death = null, moves = listOf("gust", ""))
        val out = Drafts.applyDetails(dead, draft)
        assertEquals("Breeze", out.nickname)
        assertEquals(EncounterStatus.DEAD, out.status)
        assertEquals(DeathCause.WILD, out.death!!.cause)
        assertEquals(listOf("gust"), out.moves)
    }
}
