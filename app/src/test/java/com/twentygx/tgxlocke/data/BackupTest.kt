package com.twentygx.tgxlocke.data

import androidx.datastore.core.DataStore
import androidx.datastore.core.DataStoreFactory
import com.twentygx.tgxlocke.data.store.AppState
import com.twentygx.tgxlocke.data.store.AppStateSerializer
import com.twentygx.tgxlocke.data.store.BackupManager
import com.twentygx.tgxlocke.domain.logic.BackupInfo
import com.twentygx.tgxlocke.domain.logic.BackupPolicy
import com.twentygx.tgxlocke.domain.logic.BackupReason
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.RunMigrations
import com.twentygx.tgxlocke.domain.model.AppSettings
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.File
import java.nio.file.Files

class BackupPolicyTest {
    private fun info(at: Long) = BackupInfo("b$at", at, BackupReason.AUTO, emptyList())

    @Test
    fun `an automatic snapshot waits for the gap and for a change`() {
        val gap = BackupPolicy.MIN_GAP_MS
        assertTrue(BackupPolicy.shouldAutoSnapshot(null, 0, changedSinceLast = true))
        assertFalse(BackupPolicy.shouldAutoSnapshot(null, 0, changedSinceLast = false))
        assertFalse(BackupPolicy.shouldAutoSnapshot(1_000, 1_000 + gap - 1, changedSinceLast = true))
        assertTrue(BackupPolicy.shouldAutoSnapshot(1_000, 1_000 + gap, changedSinceLast = true))
        assertFalse(BackupPolicy.shouldAutoSnapshot(1_000, 1_000 + gap * 5, changedSinceLast = false))
    }

    @Test
    fun `pruning drops the oldest beyond the newest ten`() {
        val all = (1L..13L).map(::info).shuffled()
        val pruned = BackupPolicy.toPrune(all).map { it.createdAt }.sorted()
        assertEquals(listOf(1L, 2L, 3L), pruned)
        assertTrue(BackupPolicy.toPrune((1L..10L).map(::info)).isEmpty())
    }
}

class BackupManagerTest {
    private lateinit var dir: File
    private lateinit var store: DataStore<AppState>
    private var now = 1_000L
    private lateinit var manager: BackupManager

    @Before
    fun setUp() {
        dir = Files.createTempDirectory("tgx-backup").toFile()
        store = DataStoreFactory.create(serializer = AppStateSerializer, scope = CoroutineScope(Dispatchers.IO), produceFile = { File(dir, "state.json") })
        manager = BackupManager(store, File(dir, "backups")) { now }
    }

    @After
    fun tearDown() {
        dir.deleteRecursively()
    }

    private fun run(id: String, name: String): Run = newRun().copy(id = id, name = name)

    private fun put(vararg runs: Run) = runBlocking { store.updateData { it.copy(runs = runs.toList(), activeRunId = runs.firstOrNull()?.id) } }

    private fun runsNow() = runBlocking { store.data.first().runs }

    private fun tick() { now += 1_000 }

    @Test
    fun `a snapshot lists the runs it holds`() = runBlocking {
        put(run("a", "Kanto"), run("b", "Second"))
        val info = manager.snapshot(BackupReason.MANUAL)!!
        assertEquals(listOf("Kanto", "Second"), info.runs.map { it.name })
        assertEquals(listOf(info.id), manager.backups.value.map { it.id })
        assertEquals(BackupReason.MANUAL, manager.backups.value.single().reason)
    }

    @Test
    fun `an automatic snapshot is skipped when nothing changed`() = runBlocking {
        put(run("a", "Kanto"))
        assertNotNull(manager.snapshot(BackupReason.AUTO))
        tick()
        assertNull(manager.snapshot(BackupReason.AUTO))
        put(run("a", "Kanto, renamed"))
        tick()
        assertNotNull(manager.snapshot(BackupReason.AUTO))
        assertEquals(2, manager.backups.value.size)
    }

    @Test
    fun `nothing is saved for an empty install unless asked`() = runBlocking {
        assertNull(manager.snapshot(BackupReason.AUTO))
        assertNull(manager.snapshot(BackupReason.BEFORE_DELETE))
        assertTrue(manager.backups.value.isEmpty())
    }

    @Test
    fun `only the newest ten are kept`() = runBlocking {
        for (i in 1..13) {
            put(run("a", "Run $i"))
            tick()
            manager.snapshot(BackupReason.AUTO)
        }
        val kept = manager.backups.value
        assertEquals(BackupPolicy.KEEP, kept.size)
        assertEquals("Run 13", kept.first().runs.single().name)
        assertEquals("Run 4", kept.last().runs.single().name)
        assertEquals(BackupPolicy.KEEP, File(dir, "backups").listFiles { f -> f.name.endsWith(".json") }!!.size)
    }

    @Test
    fun `restoring everything brings the runs back but keeps the theme`() = runBlocking {
        put(run("a", "Kanto"), run("b", "Second"))
        val snap = manager.snapshot(BackupReason.MANUAL)!!
        tick()
        store.updateData { it.copy(runs = emptyList(), activeRunId = null, settings = AppSettings(ThemeMode.DARK)) }
        assertTrue(manager.restoreAll(snap.id))
        val state = store.data.first()
        assertEquals(listOf("Kanto", "Second"), state.runs.map { it.name })
        assertEquals(ThemeMode.DARK, state.settings.theme)
        // The state it replaced was saved first, but an empty one is not worth a snapshot.
        assertEquals(1, manager.backups.value.size)
    }

    @Test
    fun `restoring saves what it overwrites`() = runBlocking {
        put(run("a", "Before"))
        val snap = manager.snapshot(BackupReason.MANUAL)!!
        tick()
        put(run("a", "After"))
        tick()
        assertTrue(manager.restoreAll(snap.id))
        assertEquals("Before", runsNow().single().name)
        val safety = manager.backups.value.first { it.reason == BackupReason.BEFORE_RESTORE }
        assertEquals("After", safety.runs.single().name)
        // So the restore itself can be walked back.
        tick()
        assertTrue(manager.restoreAll(safety.id))
        assertEquals("After", runsNow().single().name)
    }

    @Test
    fun `restoring one run leaves the others alone`() = runBlocking {
        val original = EncounterEdits.log(run("a", "Kanto"), "route_1", "pidgey", EncounterStatus.CAPTURED, 5, 3).ok()
        put(original, run("b", "Second"))
        val snap = manager.snapshot(BackupReason.MANUAL)!!
        tick()
        put(original.copy(encounters = emptyMap(), name = "Kanto (broken)"), run("b", "Second, newer"))
        assertTrue(manager.restoreRun(snap.id, "a"))
        val runs = runsNow().associateBy { it.id }
        assertEquals("Kanto", runs.getValue("a").name)
        assertEquals(original.encounters, runs.getValue("a").encounters)
        assertEquals("Second, newer", runs.getValue("b").name)
    }

    @Test
    fun `a deleted run can be brought back from a snapshot`() = runBlocking {
        put(run("a", "Kanto"), run("b", "Second"))
        val snap = manager.snapshot(BackupReason.BEFORE_DELETE)!!
        tick()
        put(run("b", "Second"))
        assertTrue(manager.restoreRun(snap.id, "a"))
        assertEquals(setOf("a", "b"), runsNow().map { it.id }.toSet())
    }

    @Test
    fun `restoring from a missing snapshot or run does nothing`() = runBlocking {
        put(run("a", "Kanto"))
        assertFalse(manager.restoreAll("nope"))
        val snap = manager.snapshot(BackupReason.MANUAL)!!
        assertFalse(manager.restoreRun(snap.id, "nope"))
        assertEquals("Kanto", runsNow().single().name)
    }

    @Test
    fun `an old snapshot is migrated when restored`() = runBlocking {
        val backups = File(dir, "backups").apply { mkdirs() }
        File(backups, "backup-0000000000001-manual.json").writeText(
            """{"createdAt": 1, "reason": "MANUAL", "state": {"runs": [{"id": "old", "name": "Old", "gameId": "leafgreen", "attempts": 2, "createdAt": 10}]}}""",
        )
        manager.refresh()
        val id = manager.backups.value.single().id
        assertTrue(manager.restoreAll(id))
        val run = runsNow().single()
        assertEquals("old", run.id)
        assertEquals(1, run.attemptHistory.size)
        assertEquals(1, run.journal.size)
        assertEquals(RunMigrations.CURRENT, store.data.first().formatVersion)
    }

    @Test
    fun `a damaged snapshot file is ignored rather than breaking the list`() = runBlocking {
        put(run("a", "Kanto"))
        manager.snapshot(BackupReason.MANUAL)
        File(dir, "backups").also { it.mkdirs() }.resolve("backup-junk.json").writeText("not json")
        manager.refresh()
        assertEquals(1, manager.backups.value.size)
    }

    @Test
    fun `deleting a snapshot removes its file`() = runBlocking {
        put(run("a", "Kanto"))
        val snap = manager.snapshot(BackupReason.MANUAL)!!
        manager.delete(snap.id)
        assertTrue(manager.backups.value.isEmpty())
    }
}
