package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.ArchivedMon
import com.twentygx.tgxlocke.domain.model.AttemptRecord
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.JournalEntry
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.domain.model.Run

/** Run history across attempts: archiving a wipe, and starting the next attempt. */
object AttemptHistory {
    /** The boss the run has most recently beaten in this attempt, by the run's order. */
    private fun lastBoss(run: Run, data: GameData): String? =
        StoryOrder.bosses(run, data).lastOrNull { it.id in run.victories }?.id

    private fun archived(e: Encounter) = ArchivedMon(e.speciesId.orEmpty(), e.nickname, e.level ?: e.metLevel)

    /** What the run has to show for the attempt so far. */
    fun summarise(run: Run, data: GameData, cause: String, now: Long): AttemptRecord {
        val started = run.journal.lastOrNull { it.kind == JournalKind.RUN_STARTED && it.attempt == run.attempts }?.at
            ?: (run.attemptHistory.lastOrNull()?.endedAt?.takeIf { it > 0 } ?: run.createdAt)
        val had = run.encounters.values.filter { it.speciesId != null }
        return AttemptRecord(
            number = run.attempts,
            startedAt = started,
            endedAt = now,
            cause = cause.trim(),
            bossesBeaten = run.victories.size,
            lastBossId = lastBoss(run, data),
            badges = data.badges.count { it.bossId in run.victories },
            caught = had.count { it.status == EncounterStatus.CAPTURED || it.status == EncounterStatus.RECEIVED || it.status == EncounterStatus.SHINY || it.status == EncounterStatus.TRADED || it.status == EncounterStatus.DEAD },
            deaths = had.count { it.status == EncounterStatus.DEAD },
            team = Party.team(run).filter { it.speciesId != null }.map(::archived),
            fallen = Party.graveyard(run).map(::archived),
        )
    }

    /** A wipe cause to offer: the most recent death, in words. Empty when nothing has died. */
    fun suggestCause(run: Run, data: GameData): String {
        val last = Party.graveyard(run).firstOrNull()?.death ?: return ""
        val foe = last.opponentName.takeIf { it.isNotBlank() }
            ?: last.opponentSpeciesId?.let { data.species(it)?.name }
        val place = last.locationName.takeIf { it.isNotBlank() }
        return when {
            foe != null && place != null -> "Wiped to $foe at $place"
            foe != null -> "Wiped to $foe"
            place != null -> "Wiped at $place"
            else -> ""
        }
    }

    /**
     * Archives the running attempt and starts the next. With [fresh] the run is reset to an
     * empty route: encounters, team, wins and progress go, while the rules, custom places and
     * starter stay. Without it everything stays, as the old "Count a wipe" did.
     */
    fun endAttempt(run: Run, data: GameData, cause: String, fresh: Boolean, now: Long): Run {
        val record = summarise(run, data, cause, now)
        var next = run.copy(
            attempts = run.attempts + 1,
            attemptHistory = run.attemptHistory + record,
            updatedAt = now,
        )
        if (fresh) {
            next = next.copy(encounters = emptyMap(), team = emptyList(), victories = emptyMap(), obtained = emptySet())
            val starter = run.starter
            if (starter != null) next = (RunEdits.setStarter(next, starter, data, now) as? Edit.Ok)?.run ?: next
        }
        val ended = JournalEntry(now, JournalKind.ATTEMPT_ENDED, run.attempts, detail = record.cause)
        return next.copy(journal = next.journal + ended + Journal.started(next, data, now))
    }

    /** Placeholders for attempts a run lived through before the archive existed. */
    fun backfill(run: Run): List<AttemptRecord> =
        (1 until run.attempts).map { AttemptRecord(number = it, cause = "", recorded = false) }
}
