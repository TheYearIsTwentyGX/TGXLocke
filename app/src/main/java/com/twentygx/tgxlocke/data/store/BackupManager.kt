package com.twentygx.tgxlocke.data.store

import androidx.datastore.core.DataStore
import com.twentygx.tgxlocke.domain.logic.BackupInfo
import com.twentygx.tgxlocke.domain.logic.BackupPolicy
import com.twentygx.tgxlocke.domain.logic.BackupReason
import com.twentygx.tgxlocke.domain.logic.BackupRunInfo
import com.twentygx.tgxlocke.domain.logic.RunMigrations
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.FlowPreview
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.debounce
import kotlinx.coroutines.flow.drop
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import java.io.File

/** The envelope of a snapshot file. [version] is the envelope's own; the state inside carries its format version. */
@Serializable
data class BackupFile(
    val format: String = FORMAT,
    val version: Int = 1,
    val createdAt: Long,
    val reason: BackupReason,
    val state: AppState,
) {
    companion object {
        const val FORMAT = "tgxlocke-backup"
    }
}

/**
 * Rolling local snapshots of everything the player owns: one JSON file each in [dir], newest
 * [BackupPolicy.KEEP] kept. They are taken automatically while you play, and before anything that
 * overwrites or deletes (a delete, an import, a restore), so a mistake there can be walked back.
 */
class BackupManager(
    private val store: DataStore<AppState>,
    private val dir: File,
    private val clock: () -> Long,
) {
    private val lock = Mutex()
    private val _backups = MutableStateFlow<List<BackupInfo>>(emptyList())
    val backups: StateFlow<List<BackupInfo>> = _backups.asStateFlow()

    private var lastState: AppState? = null
    private var lastAt: Long? = null

    /** Reads the snapshots on disk, and remembers the newest so an unchanged state is not saved twice. */
    suspend fun refresh() = lock.withLock { reload() }

    private suspend fun reload() = withContext(Dispatchers.IO) {
        val files = readAll()
        _backups.value = files.map { it.first }.sortedByDescending { it.createdAt }
        val newest = files.maxByOrNull { it.first.createdAt }
        lastState = newest?.second?.state
        lastAt = newest?.first?.createdAt
    }

    /**
     * Writes a snapshot of the current state. Automatic ones are skipped when nothing changed since
     * the newest snapshot. Returns what was written, or null when skipped.
     */
    suspend fun snapshot(reason: BackupReason): BackupInfo? = lock.withLock {
        val state = store.data.first()
        if (reason == BackupReason.AUTO && state == lastState) return@withLock null
        if (state.runs.isEmpty() && reason != BackupReason.MANUAL) return@withLock null
        withContext(Dispatchers.IO) {
            dir.mkdirs()
            val now = clock()
            val file = BackupFile(createdAt = now, reason = reason, state = state.copy(formatVersion = RunMigrations.CURRENT))
            val name = uniqueName(now, reason)
            val target = File(dir, "$name.json")
            val tmp = File(dir, "$name.tmp")
            tmp.writeText(StoreJson.encodeToString(BackupFile.serializer(), file))
            check(tmp.renameTo(target)) { "Could not save the backup." }
            prune()
            lastState = state
            lastAt = now
            _backups.value = readAll().map { it.first }.sortedByDescending { it.createdAt }
            info(name, file)
        }
    }

    /** Replaces every run with the snapshot's. Settings (the theme) stay as they are. The current state is saved first. */
    suspend fun restoreAll(id: String): Boolean {
        val file = load(id) ?: return false
        snapshot(BackupReason.BEFORE_RESTORE)
        val restored = AppStateSerializer.migrate(file.state)
        store.updateData { current -> restored.copy(settings = current.settings) }
        return true
    }

    /** Brings back one run from a snapshot, replacing the run with that id or adding it. Other runs are untouched. */
    suspend fun restoreRun(id: String, runId: String): Boolean {
        val file = load(id) ?: return false
        val run = AppStateSerializer.migrate(file.state).runs.firstOrNull { it.id == runId } ?: return false
        snapshot(BackupReason.BEFORE_RESTORE)
        store.updateData { current ->
            val exists = current.runs.any { it.id == runId }
            current.copy(runs = if (exists) current.runs.map { if (it.id == runId) run else it } else current.runs + run, activeRunId = runId)
        }
        return true
    }

    suspend fun delete(id: String) = lock.withLock {
        withContext(Dispatchers.IO) { File(dir, "$id.json").delete() }
        reload()
    }

    /**
     * Snapshots on launch if anything changed, then after each quiet spell of changes, at most once
     * per [BackupPolicy.MIN_GAP_MS]. Runs until [scope] ends.
     */
    @OptIn(FlowPreview::class)
    fun start(scope: CoroutineScope) {
        scope.launch(Dispatchers.IO) {
            refresh()
            snapshot(BackupReason.AUTO)
            store.data.drop(1).debounce(BackupPolicy.SETTLE_MS).collect { state ->
                val now = clock()
                if (BackupPolicy.shouldAutoSnapshot(lastAt, now, changedSinceLast = state != lastState)) snapshot(BackupReason.AUTO)
            }
        }
    }

    private fun uniqueName(now: Long, reason: BackupReason): String {
        var name = "backup-%013d-%s".format(now, reason.name.lowercase())
        var n = 1
        while (File(dir, "$name.json").exists()) name = "backup-%013d-%s-%d".format(now, reason.name.lowercase(), n++)
        return name
    }

    private fun prune() {
        BackupPolicy.toPrune(readAll().map { it.first }).forEach { File(dir, "${it.id}.json").delete() }
    }

    private suspend fun load(id: String): BackupFile? = withContext(Dispatchers.IO) { read(File(dir, "$id.json"))?.second }

    private fun readAll(): List<Pair<BackupInfo, BackupFile>> =
        dir.listFiles { f -> f.name.endsWith(".json") }.orEmpty().mapNotNull { read(it) }

    private fun read(f: File): Pair<BackupInfo, BackupFile>? = try {
        val file = StoreJson.decodeFromString(BackupFile.serializer(), f.readText())
        if (file.format != BackupFile.FORMAT) null else info(f.nameWithoutExtension, file) to file
    } catch (_: SerializationException) {
        null
    } catch (_: java.io.IOException) {
        null
    }

    private fun info(id: String, file: BackupFile) = BackupInfo(
        id = id,
        createdAt = file.createdAt,
        reason = file.reason,
        runs = file.state.runs.map { BackupRunInfo(it.id, it.name, it.updatedAt, it.attempts, it.encounters.values.count { e -> e.speciesId != null }) },
    )
}
