package com.twentygx.tgxlocke.data

import com.twentygx.tgxlocke.data.store.AppState
import com.twentygx.tgxlocke.data.store.AppStateSerializer
import com.twentygx.tgxlocke.data.store.StoreJson
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.logic.RunImportException
import com.twentygx.tgxlocke.domain.logic.RunMigrations
import com.twentygx.tgxlocke.domain.model.JournalKind
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream

/** Format version 1 is what shipped before the journal: no `formatVersion`, no journal, no attempt archive. */
class StoreMigrationTest {
    private val v1State = """
        {
          "runs": [{
            "id": "r1", "name": "Old run", "gameId": "leafgreen", "starter": "bulbasaur", "attempts": 3,
            "createdAt": 1000, "updatedAt": 5000,
            "encounters": {
              "starter": {"slotKey": "starter", "speciesId": "bulbasaur", "status": "RECEIVED", "updatedAt": 1100},
              "route_1": {"slotKey": "route_1", "speciesId": "pidgey", "status": "DEAD", "updatedAt": 3000,
                          "death": {"cause": "WILD", "opponentSpeciesId": "rattata", "locationName": "Route 1", "at": 3000}}
            },
            "team": ["starter"],
            "victories": {"brock": {"bossId": "brock", "teamSlotKeys": ["starter"], "at": 4000}}
          }],
          "activeRunId": "r1"
        }
    """.trimIndent()

    private fun read(text: String): AppState = runBlocking { AppStateSerializer.readFrom(ByteArrayInputStream(text.encodeToByteArray())) }

    @Test
    fun `a version 1 file is read, brought forward and stamped`() {
        val state = read(v1State)
        assertEquals(RunMigrations.CURRENT, state.formatVersion)
        val run = state.runs.single()
        assertEquals("Old run", run.name)
        assertEquals("r1", state.activeRunId)
        // The journal is rebuilt from what the run kept, in time order.
        assertEquals(listOf(JournalKind.RUN_STARTED, JournalKind.CAUGHT, JournalKind.DIED, JournalKind.BOSS_BEATEN), run.journal.map { it.kind })
        assertEquals(listOf(1000L, 1100L, 3000L, 4000L), run.journal.map { it.at })
        assertEquals(DeathCauseWild, run.journal[2].cause)
        // Two earlier attempts get placeholders, honest about being unrecorded.
        assertEquals(listOf(1, 2), run.attemptHistory.map { it.number })
        assertTrue(run.attemptHistory.none { it.recorded })
    }

    @Test
    fun `writing stamps the current version and reading it back changes nothing`() {
        val migrated = read(v1State)
        val out = ByteArrayOutputStream()
        runBlocking { AppStateSerializer.writeTo(migrated.copy(formatVersion = 1), out) }
        val text = out.toString(Charsets.UTF_8)
        assertTrue(text.contains("\"formatVersion\":${RunMigrations.CURRENT}"))
        assertEquals(migrated, read(text))
    }

    @Test
    fun `a current file is not migrated twice`() {
        val once = read(v1State)
        val again = AppStateSerializer.migrate(once)
        assertEquals(once, again)
        assertEquals(once.runs.single().journal.size, again.runs.single().journal.size)
    }

    @Test
    fun `an empty install reads as an empty state`() {
        val state = read("{}")
        assertTrue(state.runs.isEmpty())
        assertEquals(RunMigrations.CURRENT, state.formatVersion)
    }

    @Test
    fun `unknown keys from a newer build are ignored`() {
        val state = read("""{"runs": [], "somethingNew": 1}""")
        assertTrue(state.runs.isEmpty())
    }

    // --- run export ---------------------------------------------------------------------------------

    @Test
    fun `an export from version 1 imports with a rebuilt journal`() {
        val run = read(v1State).runs.single().copy(journal = emptyList(), attemptHistory = emptyList())
        val v1Export = StoreJson.encodeToString(
            com.twentygx.tgxlocke.domain.logic.RunFile.serializer(),
            com.twentygx.tgxlocke.domain.logic.RunFile(RunCodec.FORMAT, 1, 9999, run),
        )
        val imported = RunCodec.decode(v1Export)
        assertEquals(4, imported.journal.size)
        assertEquals(2, imported.attemptHistory.size)
    }

    @Test
    fun `a current export round trips with its journal and history intact`() {
        val run = read(v1State).runs.single()
        val decoded = RunCodec.decode(RunCodec.encode(run, 1))
        assertEquals(run, decoded)
    }

    @Test
    fun `an export from a newer build is refused`() {
        val text = RunCodec.encode(read(v1State).runs.single(), 1).replace("\"version\": ${RunCodec.VERSION}", "\"version\": ${RunCodec.VERSION + 1}")
        val e = assertThrows(RunImportException::class.java) { RunCodec.decode(text) }
        assertTrue(e.message!!.contains("newer"))
    }

    private companion object {
        val DeathCauseWild = com.twentygx.tgxlocke.domain.model.DeathCause.WILD
    }
}
