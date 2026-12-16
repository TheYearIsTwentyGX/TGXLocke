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
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.calc.CalcStart
import com.twentygx.tgxlocke.ui.calc.DamageCalcPanel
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
 * Red, Blue and Yellow under Gen 1 rules: Yellow's route with Pikachu and Jessie and James, a
 * Red place (the Safari Zone, its own method and per-spot Super Rod), a Pokémon page with one
 * Special stat and the damage calc naming it. Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2000dp-xhdpi")
class KantoGen1ScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }
    private fun game(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }

    /** A Yellow run past Brock: Pikachu, a Pidgey and a Spearow, a Caterpie lost in the forest. */
    private fun yellowState(d: GameData): RunState {
        var run = RunEdits.create("y", "Yellow test", GameId("yellow"), Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "pikachu", d, 1, rivalPathId = "flareon")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sparky", level = 14, moves = listOf("thundershock", "growl", "quick_attack")) }.ok()
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Gale", level = 12) }.ok()
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 4)
        run = EncounterEdits.log(run, "viridian_forest", "caterpie", EncounterStatus.DEAD, 5).ok()
        run = EncounterEdits.log(run, "route_22", "spearow", EncounterStatus.CAPTURED, 6, 4).ok()
        run = RunEdits.beatBoss(run, "rival_route_22", 7)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    /** A Red run with Charmander and a Nidoran, Brock beaten. */
    private fun redState(d: GameData): RunState {
        var run = RunEdits.create("r", "Red test", GameId("red"), Ruleset.Nuzlocke, "charmander", d, 1)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Cinder", level = 20, moves = listOf("scratch", "growl", "ember", "leer")) }.ok()
        run = EncounterEdits.log(run, "route_22", "nidoran_m", EncounterStatus.CAPTURED, 2, 4).ok()
        run = RunEdits.beatBoss(run, "brock", 3)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(name: String, dark: Boolean, state: () -> RunState, content: @Composable (RunState) -> Unit) {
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
    private val yellow by lazy { game("yellow") }
    private val red by lazy { game("red") }

    private fun route(dark: Boolean) = shoot("gen1-route-yellow", dark, { yellowState(yellow) }) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun safari(dark: Boolean) = shoot("gen1-location-safari-zone", dark, { redState(red) }) { LocationContent(it, "safari_zone", {}, noop) }
    private fun gengar(dark: Boolean) = shoot("gen1-species-gengar", dark, { redState(red) }) { SpeciesContent(it, "gengar", null, {}, noop) }
    private fun calc(dark: Boolean) = shoot("gen1-calc", dark, { redState(red) }) {
        DamageCalcPanel(it, red.boss("misty"), CalcStart("m:${RouteBuilder.STARTER_KEY}", "b:1", "ember"))
    }

    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
    @Test fun safariLight() = safari(false)
    @Test fun safariDark() = safari(true)
    @Test fun gengarLight() = gengar(false)
    @Test fun gengarDark() = gengar(true)
    @Test fun calcLight() = calc(false)
    @Test fun calcDark() = calc(true)
}
