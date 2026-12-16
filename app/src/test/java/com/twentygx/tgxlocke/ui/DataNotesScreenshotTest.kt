package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.platform.testTag
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.ui.components.ApproximateSheetContent
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.ui.reference.LocationContent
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

/** A place screen with the data's notes (Red's Safari Zone) and the approximate marker. Skipped unless -Pscreenshots. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h1500dp-xhdpi")
class DataNotesScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun state(game: String, starter: String, ruleset: Ruleset = Ruleset.Nuzlocke): RunState {
        val d = runBlocking { gameDataRepository.load(GameId(game)) }
        val run = newRun(ruleset, starter = starter, game = d)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(name: String, dark: Boolean, s: () -> RunState, content: @Composable (RunState) -> Unit) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val st = s()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(st) }
            }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            (if (name.contains("sheet")) compose.onNodeWithTag("shot") else compose.onRoot()).captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private fun red() = state("red", "charmander")
    private fun renegade() = state("renegade_platinum", "turtwig", Ruleset.Nuzlocke.copy(radarAndDualSlot = true))

    @Test fun light() = shoot("data-notes", false, ::red) { LocationContent(it, "safari_zone", {}) { _, _ -> } }
    @Test fun dark() = shoot("data-notes", true, ::red) { LocationContent(it, "safari_zone", {}) { _, _ -> } }
    @Test fun approximateLight() = shoot("approximate", false, ::renegade) { LocationContent(it, "route_201", {}) { _, _ -> } }
    @Test fun approximateDark() = shoot("approximate", true, ::renegade) { LocationContent(it, "route_201", {}) { _, _ -> } }
    @Test fun sheetLight() = shoot("approximate-sheet", false, ::red) { Column(Modifier.testTag("shot").background(Locke.colors.surface).padding(top = 24.dp)) { ApproximateSheetContent() } }
    @Test fun sheetDark() = shoot("approximate-sheet", true, ::red) { Column(Modifier.testTag("shot").background(Locke.colors.surface).padding(top = 24.dp)) { ApproximateSheetContent() } }
}
