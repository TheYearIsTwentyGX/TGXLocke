package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.AttemptHistory
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.Party
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.UndoHistory
import com.twentygx.tgxlocke.domain.logic.UndoStep
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.domain.model.Run
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class JournalTest {
    private val place = { key: String -> if (key == "route_1") "Route 1" else null }

    /** An edit journaled the way the app does it. */
    private fun Run.journaled(now: Long, next: Run): Run = Journal.record(this, next, data, now, place)

    private fun fresh() = newRun(starter = "bulbasaur")

    private fun kinds(run: Run) = run.journal.map { it.kind }

    @Test
    fun `a new run opens with its starter`() {
        val run = fresh()
        assertEquals(listOf(JournalKind.RUN_STARTED), kinds(run))
        assertEquals("Starter: Bulbasaur", run.journal.single().detail)
        assertEquals("Run started", Journal.describe(run.journal.single(), data))
    }

    @Test
    fun `a catch is one entry, not a catch plus a team change`() {
        val before = fresh()
        val after = before.journaled(10, EncounterEdits.log(before, "route_1", "pidgey", EncounterStatus.CAPTURED, 10, 3).ok())
        val added = after.journal.drop(before.journal.size)
        assertEquals(listOf(JournalKind.CAUGHT), added.map { it.kind })
        assertEquals("Route 1", added.single().place)
        assertEquals(10L, added.single().at)
        assertEquals("Caught Pidgey", Journal.describe(added.single(), data))
    }

    @Test
    fun `statuses map to their own entries`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.MISSED, 1).ok())
        run = run.journaled(2, EncounterEdits.log(run, "route_2", "rattata", EncounterStatus.TRASH, 2).ok())
        run = run.journaled(3, EncounterEdits.log(run, "route_22", "mankey", EncounterStatus.SHINY, 3).ok())
        run = run.journaled(4, EncounterEdits.log(run, "viridian_forest", "pikachu", EncounterStatus.TRADED, 4).ok())
        assertEquals(
            listOf(JournalKind.RUN_STARTED, JournalKind.MISSED, JournalKind.RELEASED, JournalKind.CAUGHT, JournalKind.CAUGHT),
            kinds(run),
        )
        assertEquals("Found a shiny Mankey", Journal.describe(run.journal[3], data))
        assertEquals("Got Pikachu in a trade", Journal.describe(run.journal[4], data))
    }

    @Test
    fun `a death records its cause and how it happened`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok())
        val death = Death(DeathCause.TRAINER, opponentName = "Bug Catcher Rick", opponentSpeciesId = "weedle", locationName = "Viridian Forest", level = 7)
        run = run.journaled(9, EncounterEdits.markDead(run, "route_1", death, 9).ok())
        val e = run.journal.last()
        assertEquals(JournalKind.DIED, e.kind)
        assertEquals(DeathCause.TRAINER, e.cause)
        assertEquals("Viridian Forest", e.place)
        assertEquals("Fell to Bug Catcher Rick's Weedle at Viridian Forest, level 7.", e.detail)
        assertEquals("Pidgey died", Journal.describe(e, data))
        // Leaving the team by dying is not a separate team change.
        assertEquals(0, run.journal.count { it.kind == JournalKind.TEAM_LEFT })
    }

    @Test
    fun `an evolution is told apart from swapping the species`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "caterpie", EncounterStatus.CAPTURED, 1, 3).ok())
        run = run.journaled(2, EncounterEdits.evolve(run, "route_1", "metapod", 2).ok())
        val evolved = run.journal.last()
        assertEquals(JournalKind.EVOLVED, evolved.kind)
        assertEquals("caterpie", evolved.speciesId)
        assertEquals("metapod", evolved.toSpeciesId)
        assertEquals("Caterpie evolved into Metapod", Journal.describe(evolved, data))
        // Logging an unrelated species over the slot is a catch.
        run = run.journaled(3, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 3).ok())
        assertEquals(JournalKind.CAUGHT, run.journal.last().kind)
    }

    @Test
    fun `beating a boss records the team that did it`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok())
        run = run.journaled(2, EncounterEdits.update(run, "route_1", 2) { it.copy(nickname = "Gale") }.ok())
        run = run.journaled(3, RunEdits.beatBoss(run, "brock", 3))
        val e = run.journal.last()
        assertEquals(JournalKind.BOSS_BEATEN, e.kind)
        assertEquals("brock", e.bossId)
        assertTrue("Gale" in e.detail)
        assertEquals("Beat Brock", Journal.describe(e, data))
        run = run.journaled(4, RunEdits.unbeatBoss(run, "brock", 4))
        assertEquals(JournalKind.BOSS_UNMARKED, run.journal.last().kind)
    }

    @Test
    fun `moving a Pokémon to or from the team is a team change`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok())
        run = run.journaled(2, Party.removeFromTeam(run, "route_1"))
        assertEquals(JournalKind.TEAM_LEFT, run.journal.last().kind)
        assertEquals("Pidgey moved to the box", Journal.describe(run.journal.last(), data))
        run = run.journaled(3, (Party.addToTeam(run, "route_1") as com.twentygx.tgxlocke.domain.logic.Edit.Ok).run)
        assertEquals(JournalKind.TEAM_JOINED, run.journal.last().kind)
    }

    @Test
    fun `reordering the team or editing a nickname writes nothing`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok())
        val size = run.journal.size
        run = run.journaled(2, Party.move(run, "route_1", 0))
        run = run.journaled(3, EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Gale", level = 9) }.ok())
        assertEquals(size, run.journal.size)
    }

    @Test
    fun `a record the edit wrote itself is not doubled`() {
        val before = fresh()
        val after = AttemptHistory.endAttempt(before, data, "Wiped to Brock", fresh = false, now = 5)
        val recorded = Journal.record(before, after, data, 5)
        assertEquals(after.journal, recorded.journal)
        assertEquals(1, recorded.journal.count { it.kind == JournalKind.ATTEMPT_ENDED })
    }

    // --- attempts ---------------------------------------------------------------------------------

    @Test
    fun `ending an attempt archives how far it got and why it ended`() {
        var run = fresh()
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok())
        run = run.journaled(2, EncounterEdits.log(run, "route_2", "rattata", EncounterStatus.CAPTURED, 2, 3).ok())
        run = run.journaled(3, RunEdits.beatBoss(run, "rival_oaks_lab", 3))
        run = run.journaled(4, RunEdits.beatBoss(run, "brock", 4))
        run = run.journaled(5, EncounterEdits.markDead(run, "route_2", Death(DeathCause.BOSS, bossId = "misty", opponentName = "Misty", locationName = "Cerulean City"), 5).ok())
        val ended = AttemptHistory.endAttempt(run, data, "  Wiped to Misty's Starmie ", fresh = false, now = 100)
        val a = ended.attemptHistory.single()
        assertEquals(1, a.number)
        assertEquals("Wiped to Misty's Starmie", a.cause)
        assertEquals(2, a.bossesBeaten)
        assertEquals("brock", a.lastBossId)
        assertEquals(1, a.badges)
        assertEquals(1, a.deaths)
        assertEquals(listOf("rattata"), a.fallen.map { it.speciesId })
        assertEquals(listOf("bulbasaur", "pidgey"), a.team.map { it.speciesId })
        assertEquals(2, ended.attempts)
        assertEquals(100L, a.endedAt)
        // Kept as it was: the run continues.
        assertEquals(run.encounters, ended.encounters)
        assertEquals(listOf(JournalKind.ATTEMPT_ENDED, JournalKind.RUN_STARTED), ended.journal.takeLast(2).map { it.kind })
        assertEquals(2, ended.journal.last().attempt)
        assertEquals("Attempt 2 begins", Journal.describe(ended.journal.last(), data))
    }

    @Test
    fun `a fresh attempt clears the route but keeps the rules and the starter`() {
        var run = newRun(starter = "charmander")
        run = run.copy(ruleset = run.ruleset.copy(permadeath = false), obtained = setOf("item:old_rod"))
        run = run.journaled(1, EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok())
        run = run.journaled(2, RunEdits.beatBoss(run, "brock", 2))
        val next = AttemptHistory.endAttempt(run, data, "Wiped", fresh = true, now = 10)
        assertEquals(setOf("starter"), next.encounters.keys)
        assertEquals(listOf("starter"), next.team)
        assertTrue(next.victories.isEmpty())
        assertTrue(next.obtained.isEmpty())
        assertEquals("charmander", next.starter)
        assertEquals(run.ruleset, next.ruleset)
        // The old attempt's story stays on the timeline.
        assertTrue(next.journal.any { it.kind == JournalKind.BOSS_BEATEN && it.attempt == 1 })
        assertEquals(1, next.attemptHistory.single().bossesBeaten)
    }

    @Test
    fun `the offered wipe cause names the last death`() {
        var run = fresh()
        assertEquals("", AttemptHistory.suggestCause(run, data))
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 1, 3).ok()
        run = EncounterEdits.markDead(run, "route_1", Death(DeathCause.BOSS, opponentName = "Brock", locationName = "Pewter City"), 9).ok()
        assertEquals("Wiped to Brock at Pewter City", AttemptHistory.suggestCause(run, data))
    }

    // --- backfill for runs from before the journal ----------------------------------------------------

    @Test
    fun `an older run gets a timeline rebuilt from what it kept`() {
        var run = newRun(starter = "bulbasaur").copy(journal = emptyList(), createdAt = 1)
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 50, 3).ok()
        run = EncounterEdits.markDead(run, "route_1", Death(DeathCause.WILD, opponentSpeciesId = "rattata"), 70).ok()
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 60)
        val rebuilt = Journal.backfill(run)
        assertEquals(JournalKind.RUN_STARTED, rebuilt.first().kind)
        assertTrue(rebuilt.map { it.at } == rebuilt.map { it.at }.sorted())
        assertTrue(rebuilt.any { it.kind == JournalKind.BOSS_BEATEN && it.bossId == "rival_oaks_lab" && it.at == 60L })
        assertTrue(rebuilt.any { it.kind == JournalKind.DIED && it.speciesId == "pidgey" && it.at == 70L && it.cause == DeathCause.WILD })
        assertTrue(rebuilt.any { it.kind == JournalKind.CAUGHT && it.speciesId == "bulbasaur" })
    }

    // --- undo ---------------------------------------------------------------------------------------

    @Test
    fun `undo restores the run before the edit, journal included`() {
        val history = UndoHistory()
        val before = fresh()
        val after = before.journaled(10, EncounterEdits.log(before, "route_1", "pidgey", EncounterStatus.CAPTURED, 10, 3).ok())
        history.push(UndoStep("Caught Pidgey", before, after))
        assertEquals(before, history.undo(after))
        assertNull(history.peek(before.id))
    }

    @Test
    fun `undo refuses when the run has moved on`() {
        val history = UndoHistory()
        val before = fresh()
        val after = EncounterEdits.log(before, "route_1", "pidgey", EncounterStatus.CAPTURED, 10, 3).ok()
        history.push(UndoStep("Caught Pidgey", before, after))
        val later = EncounterEdits.log(after, "route_2", "rattata", EncounterStatus.CAPTURED, 11, 3).ok()
        assertNull(history.undo(later))
        // The stale step is dropped, not left to fire later.
        assertNull(history.undo(after))
    }

    @Test
    fun `undo walks back through several edits and keeps only the latest few`() {
        val history = UndoHistory(limit = 2)
        var run = fresh()
        val states = mutableListOf(run)
        for ((i, key) in listOf("route_1", "route_2", "route_22").withIndex()) {
            val next = EncounterEdits.log(run, key, "rattata", EncounterStatus.CAPTURED, 10L + i).ok()
            history.push(UndoStep("catch $i", run, next))
            states += next
            run = next
        }
        assertEquals(states[2], history.undo(run))
        assertEquals(states[1], history.undo(states[2]))
        assertNull(history.undo(states[1]))
    }
}
