package com.twentygx.tgxlocke.domain.repo

import com.twentygx.tgxlocke.domain.model.AppSettings
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.coroutines.flow.Flow

/**
 * Static game data. Today backed by a hand-written LeafGreen sample
 * ([com.twentygx.tgxlocke.data.fake.FakeGameDataRepository]); the bundled JSON under
 * `data/games/<game id>/` (see docs/data-schema.md) replaces it behind this interface.
 */
interface GameDataRepository {
    /** Games a run can be started in. */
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
