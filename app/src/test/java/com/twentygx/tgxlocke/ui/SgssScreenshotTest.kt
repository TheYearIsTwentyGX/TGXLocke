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
 * Sacred Gold, the hack over HeartGold: the route and bosses tabs with the documentation's teams
 * (the rival's counter-pick, Lyra or Ethan in the Goldenrod Tunnel), and Route 29's tables with
 * the Meridian and Pastoral Sounds. Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class SgssScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val hg: GameData by lazy { runBlocking { gameDataRepository.load(GameId("sacred_gold")) } }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun state(): RunState {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "totodile", game = hg).copy(player = "lyra")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Chomp", level = 14, moves = listOf("scratch", "leer", "water_gun", "rage")) }.ok()
        run = EncounterEdits.log(run, "route_29", "sentret", EncounterStatus.CAPTURED, 2, 4).ok()
        run = EncounterEdits.log(run, "route_30", "caterpie", EncounterStatus.CAPTURED, 3, 4).ok()
        run = EncounterEdits.log(run, "route_31", "bellsprout", EncounterStatus.DEAD, 4, 5).ok()
        run = RunEdits.beatBoss(run, "rival_cherrygrove", 5)
        val route = RouteBuilder.build(run, hg)
        return RunState(run, hg, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, hg))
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

    private fun route(dark: Boolean) = shoot("sgss-route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun bosses(dark: Boolean) = shoot("sgss-bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun route29(dark: Boolean) = shoot("sgss-location-route-29", dark) { LocationContent(it, "route_29", {}, noop) }

    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
    @Test fun bossesLight() = bosses(false)
    @Test fun bossesDark() = bosses(true)
    @Test fun route29Light() = route29(false)
    @Test fun route29Dark() = route29(true)
}
