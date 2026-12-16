package com.twentygx.tgxlocke.domain.model

import kotlinx.serialization.Serializable

/**
 * The nuzlocke.app status set. Available statuses keep a Pokémon in play; the
 * unavailable ones grey its row and take it off the team. An encounter with a species
 * but no status is "planned".
 */
@Serializable
enum class EncounterStatus(val label: String, val available: Boolean) {
    CAPTURED("Captured", true),
    RECEIVED("Received", true),
    SHINY("Shiny", true),
    TRADED("Traded", true),
    MISSED("Missed", false),
    DEAD("Dead", false),
    TRASH("Released", false),
}

@Serializable
enum class Gender(val symbol: String) { MALE("♂"), FEMALE("♀"), GENDERLESS("–") }

@Serializable
enum class DeathCause(val label: String) { BOSS("Boss"), TRAINER("Trainer"), WILD("Wild"), OTHER("Other") }

@Serializable
data class Death(
    val cause: DeathCause,
    /** Boss id when [cause] is BOSS. */
    val bossId: String? = null,
    /** Trainer or boss name as the player wants it remembered. */
    val opponentName: String = "",
    val opponentSpeciesId: String? = null,
    val locationName: String = "",
    val level: Int? = null,
    val epitaph: String = "",
    val at: Long = 0,
)

@Serializable
data class Encounter(
    val slotKey: String,
    /** Species id from the game data (`bulbasaur`). */
    val speciesId: String? = null,
    val status: EncounterStatus? = null,
    val nickname: String = "",
    /** Nature id (`adamant`). */
    val nature: String? = null,
    /** Ability id (`overgrow`). */
    val ability: String? = null,
    val gender: Gender? = null,
    val level: Int? = null,
    val metLevel: Int? = null,
    val heldItem: String = "",
    /** Up to four move ids (or free text for moves the data does not know). */
    val moves: List<String> = emptyList(),
    val death: Death? = null,
    val updatedAt: Long = 0,
) {
    val isPlanned: Boolean get() = speciesId != null && status == null
    val isAvailable: Boolean get() = speciesId != null && status?.available == true
}

@Serializable
data class CustomLocation(
    val id: String,
    val name: String,
    /** The location (game or custom) this one follows; null puts it first. */
    val afterLocationId: String?,
)

@Serializable
data class BossVictory(
    val bossId: String,
    /** Slot keys of the team that won, in team order. */
    val teamSlotKeys: List<String>,
    val at: Long = 0,
)

@Serializable
data class Run(
    val id: String,
    val name: String,
    val gameId: GameId,
    val ruleset: Ruleset = Ruleset(),
    /** The player's starter species id: it picks rival and Champion variants. */
    val starter: String? = null,
    /** The player character ([PlayerCharacter.id], `brendan`) in games that have them; it picks rival variants. Null: the game's first. */
    val player: String? = null,
    /** The rival's path ([RivalPath.id], `jolteon`) in games that have them; it picks rival variants. Null: the game's first. */
    val rivalPath: String? = null,
    val attempts: Int = 1,
    val createdAt: Long = 0,
    val updatedAt: Long = 0,
    val encounters: Map<String, Encounter> = emptyMap(),
    /** Slot keys of the team, in order; at most [com.twentygx.tgxlocke.domain.logic.Party.MAX]. */
    val team: List<String> = emptyList(),
    val victories: Map<String, BossVictory> = emptyMap(),
    /** Boss id to the index of the alternate team the player picked to prepare for (see [Boss.alternates]). Absent: the first. */
    val teamPicks: Map<String, Int> = emptyMap(),
    val customLocations: List<CustomLocation> = emptyList(),
    val hiddenLocationIds: Set<String> = emptySet(),
    val renamedLocations: Map<String, String> = emptyMap(),
    /** Per sub-area-group override of [Ruleset.subAreas]. */
    val subAreaOverrides: Map<String, SubAreaMode> = emptyMap(),
    /** Gate tokens the player has marked as done (`item:old_rod`, `flag:national_dex`). Badges also come from beaten bosses. */
    val obtained: Set<String> = emptySet(),
    /** The run's timeline, oldest first. Written by `Journal.record` after each edit. */
    val journal: List<JournalEntry> = emptyList(),
    /** Finished attempts, oldest first. The running attempt is [attempts]. */
    val attemptHistory: List<AttemptRecord> = emptyList(),
    /**
     * The player's own order for the route line, in games whose story is free ([Game.freeOrder]):
     * route entry ids, a location's id or `boss:<id>`. Empty: the game's recommended order.
     * `StoryOrder` reads it; ids it lacks keep their recommended place.
     */
    val storyOrder: List<String> = emptyList(),
) {
    fun encounter(key: String): Encounter? = encounters[key]

    fun subAreaMode(groupId: String): SubAreaMode = subAreaOverrides[groupId] ?: ruleset.subAreas
}

/** Per-app preferences, not part of any run. */
@Serializable
enum class ThemeMode(val label: String) { SYSTEM("Match system"), LIGHT("Light"), DARK("Dark") }

@Serializable
data class AppSettings(
    val theme: ThemeMode = ThemeMode.SYSTEM,
)
