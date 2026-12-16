package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.isRoot
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.bosses.BossDetailContent
import com.twentygx.tgxlocke.ui.bosses.BossesTab
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.TgxLockeTheme
import kotlinx.coroutines.runBlocking
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/** Boss detail with alternate teams, and the bosses tab with its mini-boss group. Skipped unless Gradle runs with -Pscreenshots. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h1700dp-xhdpi")
class BossAlternatesScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun load(id: String): GameData = runBlocking { gameDataRepository.load(GameId(id)) }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun stateOf(d: GameData, starter: String, player: String?, configure: (com.twentygx.tgxlocke.domain.model.Run) -> com.twentygx.tgxlocke.domain.model.Run): RunState {
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter, d, 1, player)
        run = configure(run)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(name: String, dark: Boolean, content: @Composable () -> Unit) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content() }
            }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onNode(isRoot()).captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    /** A Renegade Platinum run with a small team, Flint's third team picked. */
    private fun renegade() = load("renegade_platinum").let { d ->
        stateOf(d, "piplup", "dawn") { r0 ->
            var r = EncounterEdits.update(r0, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Pip", level = 70, nature = "modest", moves = listOf("surf", "ice_beam", "drill_peck", "aqua_jet")) }.ok()
            r = EncounterEdits.log(r, "route_201", "starly", EncounterStatus.CAPTURED, 2, 4).ok()
            r = EncounterEdits.update(r, "route_201", 3) { it.copy(nickname = "Gale", level = 68, nature = "jolly", moves = listOf("brave_bird", "close_combat", "u_turn")) }.ok()
            r = EncounterEdits.log(r, "route_202", "shinx", EncounterStatus.CAPTURED, 5, 5).ok()
            r = EncounterEdits.update(r, "route_202", 6) { it.copy(nickname = "Spark", level = 69, nature = "adamant", moves = listOf("wild_charge", "crunch", "ice_fang")) }.ok()
            r.copy(teamPicks = mapOf("flint" to 2))
        }
    }

    private fun runBun() = load("run_and_bun").let { d -> stateOf(d, "turtwig", "may") { RunEdits.beatBoss(it, "rival_route_103", 4) } }

    private fun detail(dark: Boolean) { val s = renegade(); shoot("boss-alternates", dark) { BossDetailContent(s, s.data.boss("flint")!!, vm, {}) } }
    private fun tab(dark: Boolean) { val s = runBun(); shoot("bosses-mini-boss", dark) { BossesTab(s, PaddingValues(), RunActions({}, {}, {}, {})) } }

    @Test fun detailLight() = detail(false)
    @Test fun detailDark() = detail(true)
    @Test fun tabLight() = tab(false)
    @Test fun tabDark() = tab(true)
}
