package com.twentygx.tgxlocke.domain.model

import kotlinx.serialization.Serializable

/** What happened, for the run journal. Entries are written by `domain.logic.Journal`, never by hand. */
@Serializable
enum class JournalKind {
    RUN_STARTED,
    CAUGHT,
    MISSED,
    RELEASED,
    DIED,
    EVOLVED,
    BOSS_BEATEN,
    BOSS_UNMARKED,
    TEAM_JOINED,
    TEAM_LEFT,
    ATTEMPT_ENDED,
    /** The run came in from another tracker; [JournalEntry.detail] names it. */
    IMPORTED,
}

/**
 * One event on a run's timeline. It keeps ids and the names the player had at the time, so
 * the story still reads after a Pokémon is renamed, cleared or evolved.
 */
@Serializable
data class JournalEntry(
    val at: Long,
    val kind: JournalKind,
    /** The attempt this happened in; 1 for a run that never wiped. */
    val attempt: Int = 1,
    val slotKey: String? = null,
    val speciesId: String? = null,
    /** For [JournalKind.EVOLVED]: the species it became. */
    val toSpeciesId: String? = null,
    /** The nickname when the event happened. */
    val nickname: String = "",
    val bossId: String? = null,
    val cause: DeathCause? = null,
    /** The place, as the route named it. */
    val place: String = "",
    /** A sentence of extra context: how it died, what status it was caught as, why the attempt ended. */
    val detail: String = "",
)

/** A Pokémon remembered in an archived attempt. */
@Serializable
data class ArchivedMon(
    val speciesId: String,
    val nickname: String = "",
    val level: Int? = null,
)

/** A finished attempt: how far it got and why it ended. */
@Serializable
data class AttemptRecord(
    val number: Int,
    val startedAt: Long = 0,
    val endedAt: Long = 0,
    /** Why the attempt ended, in the player's words ("Wiped to Brock's Onix"). */
    val cause: String = "",
    val bossesBeaten: Int = 0,
    val lastBossId: String? = null,
    val badges: Int = 0,
    val caught: Int = 0,
    val deaths: Int = 0,
    /** The team when it ended. */
    val team: List<ArchivedMon> = emptyList(),
    /** Everything that fell, most recent first. */
    val fallen: List<ArchivedMon> = emptyList(),
    /** False for a placeholder made when an older save is brought forward: the details were never logged. */
    val recorded: Boolean = true,
)
