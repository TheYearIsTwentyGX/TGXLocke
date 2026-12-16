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
 * Gen 5: Black 2's route as Rosa, its Challenge Mode bosses, Black's Route 6 (seasons and phenomena)
 * and Snivy's page with its Hidden Ability. Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class Gen5ScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun load(id: String): GameData = runBlocking { gameDataRepository.load(GameId(id)) }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun state(game: String): RunState {
        val d = load(game)
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "snivy", game = d)
        run = run.copy(player = run.player ?: d.game.players.last().id)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Ivy", level = 12, moves = listOf("tackle", "leer", "vine_whip", "wrap")) }.ok()
        if (game.startsWith("black_2")) {
            run = EncounterEdits.log(run, "route_19", "purrloin", EncounterStatus.CAPTURED, 2, 4).ok()
            run = EncounterEdits.log(run, "floccesy_ranch", "mareep", EncounterStatus.CAPTURED, 3, 6).ok()
            run = RunEdits.beatBoss(run, "hugh_aspertia", 4)
        } else {
            run = EncounterEdits.log(run, "route_1", "lillipup", EncounterStatus.CAPTURED, 2, 4).ok()
            run = EncounterEdits.log(run, "route_2", "purrloin", EncounterStatus.DEAD, 3, 5).ok()
        }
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

    private fun route(dark: Boolean) = shoot("gen5-route-black-2", "black_2", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun bosses(dark: Boolean) = shoot("gen5-bosses-black-2-challenge", "black_2_challenge", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun route6(dark: Boolean) = shoot("gen5-location-route-6", "black", dark) { LocationContent(it, "route_6", {}, noop) }
    private fun cave(dark: Boolean) = shoot("gen5-location-wellspring-cave-black-2", "black_2", dark) { LocationContent(it, "wellspring_cave", {}, noop) }
    private fun snivy(dark: Boolean) = shoot("gen5-species-snivy", "black", dark) { SpeciesContent(it, "snivy", null, {}, noop) }

    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
    @Test fun bossesLight() = bosses(false)
    @Test fun bossesDark() = bosses(true)
    @Test fun route6Light() = route6(false)
    @Test fun route6Dark() = route6(true)
    @Test fun caveLight() = cave(false)
    @Test fun caveDark() = cave(true)
    @Test fun snivyLight() = snivy(false)
    @Test fun snivyDark() = snivy(true)
}
