package com.twentygx.tgxlocke.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.twentygx.tgxlocke.di.AppContainer
import com.twentygx.tgxlocke.domain.logic.BackupReason
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.RunImportException
import com.twentygx.tgxlocke.domain.model.AppSettings
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.util.UUID

/** Loading is distinct from "no runs" so the start screen does not flash. */
sealed interface Loadable<out T> {
    data object Loading : Loadable<Nothing>
    data class Ready<T>(val value: T) : Loadable<T>
}

class AppViewModel(private val container: AppContainer) : ViewModel() {
    private val repo = container.runs

    val runs: StateFlow<Loadable<List<Run>>> = repo.runs.map { Loadable.Ready(it) }
        .stateIn(viewModelScope, SharingStarted.Eagerly, Loadable.Loading)

    val activeRunId: StateFlow<Loadable<String?>> = repo.activeRunId.map { Loadable.Ready(it) }
        .stateIn(viewModelScope, SharingStarted.Eagerly, Loadable.Loading)

    val settings: StateFlow<AppSettings> = repo.settings
        .stateIn(viewModelScope, SharingStarted.Eagerly, AppSettings())

    /** Every game the app knows, supported or coming soon (the New run picker). */
    val games = container.gameData.games()

    /** The game New run starts on: the one played last, else the first supported. */
    fun defaultGameId(): String {
        val last = (runs.value as? Loadable.Ready)?.value?.maxByOrNull { it.updatedAt }?.gameId?.value
        return last?.takeIf { id -> games.any { it.id.value == id && it.supported } }
            ?: games.first { it.supported }.id.value
    }

    suspend fun gameData(id: GameId): GameData = container.gameData.load(id)

    /** Creates a run, makes it active and returns its id. */
    suspend fun create(name: String, gameId: GameId, ruleset: Ruleset, starterSpeciesId: String?, playerId: String? = null, rivalPathId: String? = null): String {
        val data = container.gameData.load(gameId)
        val run = RunEdits.create(UUID.randomUUID().toString(), name, gameId, ruleset, starterSpeciesId, data, container.clock(), playerId, rivalPathId)
        repo.save(run)
        repo.setActive(run.id)
        return run.id
    }

    fun setActive(id: String) = viewModelScope.launch { repo.setActive(id) }

    fun rename(id: String, name: String) = viewModelScope.launch {
        val now = container.clock()
        repo.update(id) { it.copy(name = name.trim().ifEmpty { it.name }, updatedAt = now) }
    }

    fun delete(id: String) = viewModelScope.launch {
        container.backups.snapshot(BackupReason.BEFORE_DELETE)
        container.undo.clear(id)
        repo.delete(id)
    }

    fun setTheme(mode: ThemeMode) = viewModelScope.launch { repo.updateSettings { it.copy(theme = mode) } }

    /** nuzlocke.app's game keys, from the catalog: only supported games can be imported into. */
    private val nzsavKeys: Map<String, GameId> =
        games.filter { it.supported }.mapNotNull { e -> e.nzsav?.let { it to e.id } }.toMap().ifEmpty { NzsavImport.games }

    /** An imported run, and what could not be carried over (always empty for TGXLocke's own exports). */
    data class Imported(val run: Run, val report: List<String>)

    /**
     * Imports a run as a new run (a fresh id, so it never overwrites one): a TGXLocke
     * export, or a nuzlocke.app save (`.nzsav`).
     */
    suspend fun import(text: String): Result<Imported> = try {
        val incoming = if (NzsavImport.looksLikeNzsav(text)) {
            val data = container.gameData.load(NzsavImport.gameOf(text, nzsavKeys))
            NzsavImport.import(text, data, UUID.randomUUID().toString(), container.clock()).let { Imported(it.run, it.report) }
        } else {
            Imported(RunCodec.decode(text), emptyList())
        }
        val decoded = incoming.run
        val existingIds = repo.runs.first().map { it.id }.toSet()
        val run = decoded.copy(
            id = if (decoded.id in existingIds) UUID.randomUUID().toString() else decoded.id,
            updatedAt = container.clock(),
        )
        container.gameData.load(run.gameId)
        container.backups.snapshot(BackupReason.BEFORE_IMPORT)
        repo.save(run)
        repo.setActive(run.id)
        Result.success(Imported(run, incoming.report))
    } catch (e: RunImportException) {
        Result.failure(e)
    } catch (e: IllegalArgumentException) {
        Result.failure(RunImportException("This run is for a game TGXLocke does not have yet."))
    }
}
