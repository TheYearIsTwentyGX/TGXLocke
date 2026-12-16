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
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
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
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.bosses.BossesTab
import com.twentygx.tgxlocke.ui.reference.LocationContent
import com.twentygx.tgxlocke.ui.reference.SpeciesContent
import com.twentygx.tgxlocke.ui.route.RouteTab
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

/**
 * Gen 6: X's route as Serena with Froakie, its bosses (the rival is Calem), Route 10 (hordes and
 * flower beds) and Inkay's page (Dark and Psychic, evolving with the system upside down).
 * Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class Gen6ScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun load(id: String): GameData = runBlocking { gameDataRepository.load(GameId(id)) }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun state(game: String): RunState {
        val d = load(game)
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "froakie", game = d)
        run = run.copy(player = d.game.players.last().id)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Bubbles", level = 14, moves = listOf("pound", "growl", "bubble", "quick_attack")) }.ok()
        run = EncounterEdits.log(run, "route_2", "fletchling", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.log(run, "santalune_forest", "pikachu", EncounterStatus.CAPTURED, 3, 4).ok()
        run = EncounterEdits.log(run, "route_3", "azurill", EncounterStatus.DEAD, 4, 5).ok()
        run = RunEdits.beatBoss(run, "shauna_aquacorde", 5)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(name: String, game: String, dark: Boolean, content: @Composable (RunState) -> Unit) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val s = state(game)
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(s) }
            }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private val actions = RunActions({}, {}, {}, {})
    private val noop: (String, Boolean) -> Unit = { _, _ -> }

    private fun route(dark: Boolean) = shoot("gen6-route-x", "x", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun bosses(dark: Boolean) = shoot("gen6-bosses-x", "x", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun route10(dark: Boolean) = shoot("gen6-location-route-10", "x", dark) { LocationContent(it, "route_10", {}, noop) }
    private fun inkay(dark: Boolean) = shoot("gen6-species-inkay", "x", dark) { SpeciesContent(it, "inkay", null, {}, noop) }

    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
    @Test fun bossesLight() = bosses(false)
    @Test fun bossesDark() = bosses(true)
    @Test fun route10Light() = route10(false)
    @Test fun route10Dark() = route10(true)
    @Test fun inkayLight() = inkay(false)
    @Test fun inkayDark() = inkay(true)
}
