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
import com.twentygx.tgxlocke.ui.reference.LocationContent
import com.twentygx.tgxlocke.ui.bosses.BossesTab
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
 * Diamond under Gen 4 rules: the route after Barry's first battle, the bosses tab (Fantina fifth, the caps),
 * and Route 201's tables by time of day. Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class DiamondPearlScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val dp: GameData by lazy { runBlocking { gameDataRepository.load(GameId("diamond")) } }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun state(): RunState {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "chimchar", game = dp).copy(player = "dawn")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Ember", level = 12, moves = listOf("scratch", "leer", "ember", "taunt")) }.ok()
        run = EncounterEdits.log(run, "route_201", "starly", EncounterStatus.CAPTURED, 2, 4).ok()
        run = EncounterEdits.log(run, "route_202", "shinx", EncounterStatus.CAPTURED, 3, 4).ok()
        run = EncounterEdits.log(run, "route_203", "abra", EncounterStatus.DEAD, 4, 5).ok()
        run = RunEdits.beatBoss(run, "rival_route_203", 9)
        val route = RouteBuilder.build(run, dp)
        return RunState(run, dp, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, dp))
    }

    private fun shoot(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val s = state()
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

    private fun route(dark: Boolean) = shoot("dp-route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun bosses(dark: Boolean) = shoot("dp-bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun route201(dark: Boolean) = shoot("dp-location-route-201", dark) { LocationContent(it, "route_201", {}, noop) }

    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
    @Test fun bossesLight() = bosses(false)
    @Test fun bossesDark() = bosses(true)
    @Test fun route201Light() = route201(false)
    @Test fun route201Dark() = route201(true)
}
