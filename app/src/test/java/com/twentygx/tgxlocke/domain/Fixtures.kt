package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.data.json.FileGameDataSource
import com.twentygx.tgxlocke.data.json.JsonGameDataRepository
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Ruleset
import kotlinx.coroutines.runBlocking
import org.junit.Assert.fail
import java.io.File

/** The repo's generated data/ folder; Gradle passes its path (see app/build.gradle.kts). */
val dataDir: File = File(System.getProperty("tgx.dataDir") ?: "../data")

/** One repository for the whole test JVM, so the JSON is parsed once. */
val gameDataRepository = JsonGameDataRepository(FileGameDataSource(dataDir))

val leafGreen = GameId("leafgreen")
val fireRed = GameId("firered")

/** The real LeafGreen data, as the app loads it. */
val data by lazy { runBlocking { gameDataRepository.load(leafGreen) } }

/** The real FireRed data, as the app loads it. */
val frData by lazy { runBlocking { gameDataRepository.load(fireRed) } }

/** A run in [game] (LeafGreen unless said otherwise). */
fun newRun(ruleset: Ruleset = Ruleset.Nuzlocke, starter: String? = "bulbasaur", game: com.twentygx.tgxlocke.domain.model.GameData = data): Run =
    RunEdits.create("run-1", "Test", game.game.id, ruleset, starter, game, now = 1)

fun Edit.ok(): Run = when (this) {
    is Edit.Ok -> run
    is Edit.Rejected -> {
        fail("Expected the edit to succeed, was rejected: $reason")
        error("unreachable")
    }
}

fun Edit.rejected(): String = when (this) {
    is Edit.Rejected -> reason
    is Edit.Ok -> {
        fail("Expected the edit to be rejected")
        error("unreachable")
    }
}
