package com.twentygx.tgxlocke.ui

import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.hasScrollToNodeAction
import com.twentygx.tgxlocke.TgxLockeApp
import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.AttemptHistory
import com.twentygx.tgxlocke.domain.logic.BackupInfo
import com.twentygx.tgxlocke.domain.logic.BackupReason
import com.twentygx.tgxlocke.domain.logic.BackupRunInfo
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.MoveSuggestions
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.analysis.TeamAnalysisContent
import com.twentygx.tgxlocke.ui.bosses.BossDetailContent
import com.twentygx.tgxlocke.ui.calc.CalcStart
import com.twentygx.tgxlocke.ui.calc.DamageCalcPanel
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.journal.JournalContent
import com.twentygx.tgxlocke.ui.party.PokemonContent
import com.twentygx.tgxlocke.ui.sheets.DiscardDialog
import com.twentygx.tgxlocke.ui.settings.BackupsContent
import com.twentygx.tgxlocke.ui.sheets.MovePickerContent
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.TgxLockeTheme
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * Renders the run-strategy screens (team analysis, boss prep, calculator, journal, backups) on the
 * JVM, from a mid-run sample on the real LeafGreen data. Skipped unless Gradle runs with -Pscreenshots.
 * The qualifiers make the screen tall so a whole scrolling screen fits in one picture.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h1500dp-xhdpi")
class StrategyScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val now = 1_796_817_600_000L // 2026-12-09 12:00 UTC
    private val hour = 3_600_000L
    private val place = { key: String -> data.locations.firstOrNull { it.id == key }?.name ?: key.replace('_', ' ').replaceFirstChar { it.uppercase() } }

    private fun step(run: Run, at: Long, edit: (Run) -> Run): Run = Journal.record(run, edit(run), data, at, place)

    private fun mon(run: Run, at: Long, key: String, species: String, status: EncounterStatus, level: Int, nick: String, moves: List<String>, nature: String? = null, met: Int = 4): Run {
        var r = step(run, at) { EncounterEdits.log(it, key, species, status, at, met).ok() }
        r = step(r, at + 1) { EncounterEdits.update(it, key, at + 1) { e -> e.copy(nickname = nick, level = level, moves = moves, nature = nature) }.ok() }
        return r
    }

    /** A run a few days in: six on the team, one in the box, a death, two wins and a wiped first attempt. */
    private fun sample(): Run {
        var r = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS_AND_RIVAL), starter = "bulbasaur").copy(name = "Kanto, take two", createdAt = now - 70 * hour)
        val t = now - 70 * hour
        r = r.copy(journal = r.journal.map { it.copy(at = t) })
        r = step(r, t) { EncounterEdits.update(it, RouteBuilder.STARTER_KEY, t) { e -> e.copy(nickname = "Sprout", level = 14, nature = "modest", moves = listOf("vine_whip", "poison_powder", "tackle")) }.ok() }
        r = mon(r, t + 2 * hour, "route_1", "pidgey", EncounterStatus.CAPTURED, 13, "Gale", listOf("gust", "quick_attack", "sand_attack"), "jolly", 3)
        r = mon(r, t + 5 * hour, "route_2", "caterpie", EncounterStatus.CAPTURED, 7, "Chip", listOf("tackle", "string_shot"), null, 4)
        r = step(r, t + 6 * hour) { EncounterEdits.markDead(it, "route_2", Death(DeathCause.TRAINER, opponentName = "Bug Catcher Rick", opponentSpeciesId = "weedle", locationName = "Viridian Forest", level = 7), t + 6 * hour).ok() }
        r = mon(r, t + 9 * hour, "viridian_forest", "pikachu", EncounterStatus.SHINY, 15, "Volt", listOf("thunder_shock", "quick_attack", "growl"), "timid", 4)
        r = step(r, t + 12 * hour) { RunEdits.beatBoss(it, "rival_oaks_lab", t + 12 * hour) }
        r = mon(r, t + 20 * hour, "route_3", "sandshrew", EncounterStatus.CAPTURED, 14, "Dune", listOf("scratch", "sand_attack", "slash"), "adamant", 6)
        r = mon(r, t + 26 * hour, "mt_moon", "zubat", EncounterStatus.CAPTURED, 12, "Echo", listOf("leech_life", "supersonic", "bite"), null, 8)
        r = step(r, t + 27 * hour) { EncounterEdits.evolve(it, "mt_moon", "golbat", t + 27 * hour).ok() }
        r = mon(r, t + 30 * hour, "route_4", "geodude", EncounterStatus.CAPTURED, 13, "Rubble", listOf("tackle", "rock_throw", "defense_curl"), "impish", 9)
        r = step(r, t + 40 * hour) { RunEdits.beatBoss(it, "brock", t + 40 * hour) }
        r = step(r, t + 52 * hour) { EncounterEdits.markDead(it, "route_4", Death(DeathCause.BOSS, bossId = "misty", opponentName = "Misty", opponentSpeciesId = "starmie", locationName = "Cerulean City", level = 18), t + 52 * hour).ok() }
        r = mon(r, t + 55 * hour, "route_24", "oddish", EncounterStatus.CAPTURED, 12, "Moss", listOf("absorb", "acid"), "calm", 12)
        return r
    }

    /** The same run after a wipe on the first attempt, so the attempts screen has history. */
    private fun withHistory(run: Run): Run {
        val first = run.copy(attempts = 1, attemptHistory = emptyList())
        var r = AttemptHistory.endAttempt(first, data, "Wiped to Misty's Starmie", fresh = false, now = now - 30 * hour)
        r = r.copy(attemptHistory = listOf(r.attemptHistory.single().copy(number = 1)))
        r = r.copy(attempts = 2)
        // A second, older wipe that predates the archive.
        return r.copy(attemptHistory = listOf(com.twentygx.tgxlocke.domain.model.AttemptRecord(number = 0, recorded = false)) + r.attemptHistory)
            .let { it.copy(attemptHistory = it.attemptHistory.mapIndexed { i, a -> a.copy(number = i + 1) }, attempts = 3, journal = it.journal.map { e -> e.copy(attempt = e.attempt + 1) }) }
    }

    private fun stateOf(run: Run): RunState {
        val route = RouteBuilder.build(run, data)
        return RunState(run, data, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, data))
    }

    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun enabled() = assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())

    private fun shoot(name: String, dark: Boolean, prepare: () -> Unit = {}, content: @Composable () -> Unit) {
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content() }
            }
        }
        compose.waitForIdle()
        prepare()
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private fun analysis(dark: Boolean, box: Boolean, name: String) {
        val s = stateOf(sample())
        shoot(name, dark) { TeamAnalysisContent(s, box, {}, scopeSwitch = { PillSegments(listOf("Team", "Team and box"), if (box) "Team and box" else "Team", { it }, {}, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) }) }
    }

    @Test fun analysisLight() { enabled(); analysis(false, false, "analysis") }
    @Test fun analysisDark() { enabled(); analysis(true, false, "analysis") }
    @Test fun analysisBoxLight() { enabled(); analysis(false, true, "analysis-box") }

    private fun boss(dark: Boolean, id: String, name: String, box: Boolean = false) {
        val s = stateOf(sample().let { r -> if (id == "brock") r.copy(victories = r.victories - "brock") else r })
        shoot(name, dark) { BossDetailContent(s, data.boss(id)!!, vm, {}, initialScope = if (box) 1 else 0) }
    }

    @Test fun bossBrockLight() { enabled(); boss(false, "brock", "boss-brock") }
    @Test fun bossBrockDark() { enabled(); boss(true, "brock", "boss-brock") }
    @Test fun bossMistyLight() { enabled(); boss(false, "misty", "boss-misty", box = true) }

    private fun calc(dark: Boolean) {
        val s = stateOf(sample())
        shoot("calc", dark) { DamageCalcPanel(s, data.boss("brock"), CalcStart("m:starter", "b:1", "vine_whip")) }
    }

    @Test fun calcLight() { enabled(); calc(false) }
    @Test fun calcDark() { enabled(); calc(true) }

    private fun journal(dark: Boolean, attempts: Boolean) {
        val s = stateOf(withHistory(sample()))
        shoot(if (attempts) "journal-attempts" else "journal", dark) { JournalContent(s, vm, attempts, {}, now) }
    }

    @Test fun journalLight() { enabled(); journal(false, false) }
    @Test fun journalDark() { enabled(); journal(true, false) }
    @Test fun attemptsLight() { enabled(); journal(false, true) }
    @Test fun attemptsDark() { enabled(); journal(true, true) }

    private fun movePicker(dark: Boolean) {
        val moves = MoveSuggestions.of(data, "ivysaur", 25)
        shoot("move-picker", dark) {
            Box(Modifier.fillMaxSize().background(Locke.colors.surface)) { MovePickerContent(data, 0, "vine_whip", moves, 25, {}) }
        }
    }

    @Test fun movePickerLight() { enabled(); movePicker(false) }
    @Test fun movePickerDark() { enabled(); movePicker(true) }

    private fun pokemon(dark: Boolean, key: String, name: String) {
        val s = stateOf(sample())
        shoot(name, dark) { PokemonContent(s, key, onBack = {}, onEdit = {}, onLevel = {}, now = now) }
    }

    @Test fun pokemonLight() { enabled(); pokemon(false, "route_1", "pokemon") }
    @Test fun pokemonDark() { enabled(); pokemon(true, "route_1", "pokemon") }
    /** A run Pokémon's recommended moves: what it knows, and the next one it can get. */
    private fun pokemonMoves(dark: Boolean) {
        val s = stateOf(sample())
        shoot("pokemon-moves", dark, prepare = {
            compose.onNode(hasScrollToNodeAction()).performScrollToNode(hasText("Recommended moves"))
        }) { PokemonContent(s, "viridian_forest", onBack = {}, onEdit = {}, onLevel = {}, now = now) }
    }

    @Test fun pokemonMovesLight() { enabled(); pokemonMoves(false) }
    @Test fun pokemonMovesDark() { enabled(); pokemonMoves(true) }

    /** An Oddish: its nature graded as each of Vileplume and Bellossom. */
    @Test fun pokemonBranchesLight() { enabled(); pokemon(false, "route_24", "pokemon-branches") }
    @Test fun pokemonBranchesDark() { enabled(); pokemon(true, "route_24", "pokemon-branches") }
    @Test fun pokemonDeadLight() { enabled(); pokemon(false, "route_4", "pokemon-dead") }
    @Test fun pokemonDeadDark() { enabled(); pokemon(true, "route_4", "pokemon-dead") }

    /** The question every guarded sheet asks before it drops a draft. */
    private fun discard(dark: Boolean) {
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground))
                DiscardDialog("Your changes to Sprout haven't been saved.", onKeep = {}, onDiscard = {})
            }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "discard-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onNode(isDialog()).captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    @Test fun discardLight() { enabled(); discard(false) }
    @Test fun discardDark() { enabled(); discard(true) }

    private fun backups(dark: Boolean) {
        val runs = listOf(BackupRunInfo("a", "Kanto, take two", now, 2, 9), BackupRunInfo("b", "Hardcore attempt", now - 40 * hour, 1, 3))
        val list = listOf(
            BackupInfo("1", now - hour / 2, BackupReason.AUTO, runs),
            BackupInfo("2", now - 26 * hour, BackupReason.BEFORE_DELETE, runs),
            BackupInfo("3", now - 30 * hour, BackupReason.MANUAL, runs.take(1)),
            BackupInfo("4", now - 9 * 24 * hour, BackupReason.AUTO, runs.take(1)),
        )
        shoot("backups", dark) { BackupsContent(list, now, {}, {}, { true }, { _, _ -> true }, {}) }
    }

    @Test fun backupsLight() { enabled(); backups(false) }
    @Test fun backupsDark() { enabled(); backups(true) }
}
