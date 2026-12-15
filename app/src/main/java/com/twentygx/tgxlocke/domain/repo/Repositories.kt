package com.twentygx.tgxlocke.domain.repo

import com.twentygx.tgxlocke.domain.model.AppSettings
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.coroutines.flow.Flow

/**
 * Static game data: the generated JSON under `data/games/<game id>/` (docs/data-schema.md),
 * bundled as assets and read by [com.twentygx.tgxlocke.data.json.JsonGameDataRepository].
 */
interface GameDataRepository {
    /**
     * Every game the app knows, in picker order: bundled games and the registry's. Each has a
     * [Game.status]; a run can be started in the ones with [Game.supported].
     */
    fun games(): List<Game>

    /** Loads one game's data. May parse files, so it suspends; implementations cache. */
    suspend fun load(id: GameId): GameData
}

/** The player's runs and app settings. */
interface RunRepository {
    val runs: Flow<List<Run>>
    val activeRunId: Flow<String?>
    val settings: Flow<AppSettings>

    fun run(id: String): Flow<Run?>

    suspend fun save(run: Run)

    /** Applies [transform] to the stored run atomically; does nothing if it is gone. */
    suspend fun update(id: String, transform: (Run) -> Run)

    suspend fun delete(id: String)

    suspend fun setActive(id: String?)

    suspend fun updateSettings(transform: (AppSettings) -> AppSettings)
}
