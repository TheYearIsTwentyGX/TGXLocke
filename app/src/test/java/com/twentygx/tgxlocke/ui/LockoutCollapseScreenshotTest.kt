package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.hasScrollToIndexAction
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.ui.route.RouteTab
import com.twentygx.tgxlocke.ui.sheets.PickContent
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import com.twentygx.tgxlocke.ui.theme.TgxLockeTheme
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.onAllNodesWithText
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.model.GameId
import kotlinx.coroutines.runBlocking
import java.io.File

/**
 * A place many earlier places can empty (Ruby's Sootopolis City: Magikarp's family is at 21 places before it, on a
 * fresh run): the line says it once at Sootopolis City, and each of those places gets a short marker that opens to
 * the full sentence when tapped. Skipped unless Gradle is run with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h891dp-xxhdpi")
class LockoutCollapseScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun state(): RunState {
        val ruby = runBlocking { gameDataRepository.load(GameId("ruby")) }
        val run = newRun(starter = ruby.starters.first(), game = ruby)
        val route = RouteBuilder.build(run, ruby)
        return RunState(run, ruby, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, ruby))
    }

    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }
    private val actions = RunActions({}, {}, {}, {})

    private fun shoot(name: String, dark: Boolean, scrollTo: String, tapFirstMarker: Boolean = false) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val state = state()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { RouteTab(state, vm, PaddingValues(), actions) }
            }
        }
        compose.waitForIdle()
        compose.onAllNodes(hasScrollToIndexAction()).onFirst().performScrollToNode(hasText(scrollTo))
        compose.waitForIdle()
        if (tapFirstMarker) compose.onAllNodesWithText("Magikarp: empties Sootopolis City").onFirst().performClick()
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    @Test fun markersLight() = shoot("lockout-collapse-markers", false, scrollTo = "Route 104")
    @Test fun markersDark() = shoot("lockout-collapse-markers", true, scrollTo = "Route 104")
    @Test fun openedLight() = shoot("lockout-collapse-opened", false, scrollTo = "Route 104", tapFirstMarker = true)
    @Test fun atRiskLight() = shoot("lockout-collapse-at-risk", false, scrollTo = "Sootopolis City")
    @Test fun atRiskDark() = shoot("lockout-collapse-at-risk", true, scrollTo = "Sootopolis City")
}
