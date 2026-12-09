package com.twentygx.tgxlocke.data.store

import android.content.Context
import androidx.datastore.core.CorruptionException
import androidx.datastore.core.DataStore
import androidx.datastore.core.DataStoreFactory
import androidx.datastore.core.Serializer
import androidx.datastore.dataStoreFile
import com.twentygx.tgxlocke.domain.logic.RunMigrations
import com.twentygx.tgxlocke.domain.model.AppSettings
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.repo.RunRepository
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import kotlinx.serialization.SerializationException
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.InputStream
import java.io.OutputStream

/**
 * Everything the player owns, as one document. A run is a few KB of JSON at most, and
 * the export format is the same JSON, so a document store beats a relational schema
 * here: see docs/architecture.md, "Why DataStore".
 */
@Serializable
data class AppState(
    val runs: List<Run> = emptyList(),
    val activeRunId: String? = null,
    val settings: AppSettings = AppSettings(),
    /** [RunMigrations.CURRENT] when written. A file without it predates versioning and is version 1. */
    val formatVersion: Int = 1,
)

internal val StoreJson = Json {
    ignoreUnknownKeys = true
    encodeDefaults = false
}

object AppStateSerializer : Serializer<AppState> {
    override val defaultValue: AppState = AppState()

    override suspend fun readFrom(input: InputStream): AppState = try {
        migrate(StoreJson.decodeFromString(AppState.serializer(), input.readBytes().decodeToString()))
    } catch (e: SerializationException) {
        throw CorruptionException("Unreadable app state", e)
    }

    override suspend fun writeTo(t: AppState, output: OutputStream) {
        output.write(StoreJson.encodeToString(AppState.serializer(), t.copy(formatVersion = RunMigrations.CURRENT)).encodeToByteArray())
    }

    /** Brings a state read from disk (or a backup) up to the current format. */
    fun migrate(state: AppState): AppState =
        if (state.formatVersion >= RunMigrations.CURRENT) state
        else state.copy(runs = state.runs.map { RunMigrations.toCurrent(it, state.formatVersion) }, formatVersion = RunMigrations.CURRENT)
}

fun appStateStore(context: Context): DataStore<AppState> = DataStoreFactory.create(
    serializer = AppStateSerializer,
    produceFile = { context.dataStoreFile("app_state.json") },
)

class DataStoreRunRepository(private val store: DataStore<AppState>) : RunRepository {
    override val runs: Flow<List<Run>> = store.data.map { s -> s.runs.sortedByDescending { it.updatedAt } }.distinctUntilChanged()
    override val activeRunId: Flow<String?> = store.data.map { it.activeRunId }.distinctUntilChanged()
    override val settings: Flow<AppSettings> = store.data.map { it.settings }.distinctUntilChanged()

    override fun run(id: String): Flow<Run?> = store.data.map { s -> s.runs.firstOrNull { it.id == id } }.distinctUntilChanged()

    override suspend fun save(run: Run) {
        store.updateData { s ->
            val exists = s.runs.any { it.id == run.id }
            s.copy(runs = if (exists) s.runs.map { if (it.id == run.id) run else it } else s.runs + run)
        }
    }

    override suspend fun update(id: String, transform: (Run) -> Run) {
        store.updateData { s -> s.copy(runs = s.runs.map { if (it.id == id) transform(it) else it }) }
    }

    override suspend fun delete(id: String) {
        store.updateData { s ->
            s.copy(runs = s.runs.filter { it.id != id }, activeRunId = s.activeRunId.takeIf { it != id })
        }
    }

    override suspend fun setActive(id: String?) {
        store.updateData { it.copy(activeRunId = id) }
    }

    override suspend fun updateSettings(transform: (AppSettings) -> AppSettings) {
        store.updateData { it.copy(settings = transform(it.settings)) }
    }
}
