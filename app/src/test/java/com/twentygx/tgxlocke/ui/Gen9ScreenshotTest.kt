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
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.bosses.BossDetailContent
import com.twentygx.tgxlocke.ui.bosses.BossesTab
import com.twentygx.tgxlocke.ui.calc.CalcStart
import com.twentygx.tgxlocke.ui.calc.DamageCalcPanel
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
 * Gen 9: Scarlet as Juliana with Fuecoco, Tera Raids allowed, Kofu moved ahead of Katy in the run's own order. The route
 * (Nemona's mid-game battles placed by gym count), the Bosses tab in Reorder mode, South Province (Area One)'s biome and
 * time tables, Iono's card with Tera Types, and the calculator with Mismagius Terastallized.
 * Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class Gen9ScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val scarlet: GameData by lazy { runBlocking { gameDataRepository.load(GameId("scarlet")) } }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun state(): RunState {
        val d = scarlet
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING, teraRaids = true), starter = "fuecoco", game = d)
        run = run.copy(player = d.game.players.last().id)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Ember", level = 14, moves = listOf("ember", "bite", "round", "leer")) }.ok()
        run = EncounterEdits.log(run, "poco_path", "lechonk", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.log(run, "south_province_area_one", "pawmi", EncounterStatus.CAPTURED, 3, 4).ok()
        run = EncounterEdits.log(run, "inlet_grotto", "wingull", EncounterStatus.DEAD, 4, 5).ok()
        run = RunEdits.beatBoss(run, d, "nemona_cabo_poco", 2)
        run = RunEdits.beatBoss(run, d, "nemona_south_province", 3)
        run = StoryOrder.moveBefore(run, d, StoryOrder.bossKey("kofu"), StoryOrder.bossKey("katy"), 5).ok()
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(name: String, dark: Boolean, after: () -> Unit = {}, content: @Composable (RunState) -> Unit) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val s = state()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(s) }
            }
        }
        compose.waitForIdle()
        after()
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private val actions = RunActions({}, {}, {}, {})
    private val noop: (String, Boolean) -> Unit = { _, _ -> }

    private fun route(dark: Boolean) = shoot("gen9-route-scarlet", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun bosses(dark: Boolean) = shoot("gen9-bosses-scarlet", dark) {
        BossesTab(it, PaddingValues(), actions, onEdit = {}, startReordering = true)
    }
    private fun area(dark: Boolean) = shoot("gen9-location-south-province-area-one", dark) { LocationContent(it, "south_province_area_one", {}, noop) }
    private fun iono(dark: Boolean) = shoot("gen9-boss-iono", dark) { BossDetailContent(it, scarlet.boss("iono")!!, vm, {}) }
    private fun calc(dark: Boolean) = shoot("gen9-calc-tera", dark, after = { compose.onNodeWithText("Mismagius Terastallized (Electric)").performClick() }) {
        DamageCalcPanel(it, scarlet.boss("iono"), CalcStart("m:${RouteBuilder.STARTER_KEY}", "b:3", "bite"))
    }

    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
    @Test fun bossesLight() = bosses(false)
    @Test fun bossesDark() = bosses(true)
    @Test fun areaLight() = area(false)
    @Test fun areaDark() = area(true)
    @Test fun ionoLight() = iono(false)
    @Test fun ionoDark() = iono(true)
    @Test fun calcLight() = calc(false)
    @Test fun calcDark() = calc(true)
}
