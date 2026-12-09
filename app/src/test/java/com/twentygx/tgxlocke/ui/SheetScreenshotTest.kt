package com.twentygx.tgxlocke.ui

import androidx.compose.ui.test.isPopup
import androidx.compose.ui.test.SemanticsMatcher
import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasScrollToNodeAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.sheets.DeathSheet
import com.twentygx.tgxlocke.ui.sheets.EncounterSheet
import com.twentygx.tgxlocke.ui.sheets.EndAttemptSheet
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
 * Renders the guarded bottom sheets on a phone-sized screen. Skipped unless Gradle runs with
 * -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h891dp-xxhdpi")
class SheetScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun sampleState(): RunState {
        var run = newRun(starter = "bulbasaur")
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Gale", level = 12, nature = "jolly", moves = listOf("gust", "quick_attack", "sand_attack")) }.ok()
        val route = RouteBuilder.build(run, data)
        return RunState(run, data, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, data))
    }

    private fun shoot(name: String, dark: Boolean, sheet: @Composable (RunState) -> Unit, capture: SemanticsMatcher = isDialog(), prepare: () -> Unit = {}) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val state = sampleState()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground))
                sheet(state)
            }
        }
        compose.waitForIdle()
        prepare()
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onNode(capture).captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private val encounter: @Composable (RunState) -> Unit = { EncounterSheet(it, vm, "route_1", {}, {}) }

    /** As it opens: nothing to save yet. */
    private fun opened(dark: Boolean) = shoot("sheet-edit", dark, encounter)

    /** With a change made and the form scrolled to its end, the header still in place. */
    private fun scrolled(dark: Boolean) = shoot("sheet-edit-scrolled", dark, encounter) {
        compose.onNodeWithText("♀ Female").performScrollTo().performClick()
        compose.onNode(hasScrollToNodeAction() and hasAnyAncestor(isDialog())).performScrollToNode(hasText("Clear this encounter"))
    }

    /** The nature picker open: every nature graded for Pidgey as Pidgeot, best first. */
    private fun naturePicker(dark: Boolean) = shoot("sheet-nature-picker", dark, encounter, capture = isPopup()) {
        compose.onNodeWithText("Jolly", substring = true).performScrollTo().performClick()
    }

    private fun death(dark: Boolean) = shoot("sheet-death", dark, { DeathSheet(it, vm, "route_1", {}) })

    private fun endAttempt(dark: Boolean) = shoot("sheet-end-attempt", dark, { EndAttemptSheet(it, vm, {}) })

    @Test fun openedLight() = opened(false)
    @Test fun openedDark() = opened(true)
    @Test fun scrolledLight() = scrolled(false)
    @Test fun scrolledDark() = scrolled(true)
    @Test fun naturePickerLight() = naturePicker(false)
    @Test fun naturePickerDark() = naturePicker(true)
    @Test fun deathLight() = death(false)
    @Test fun deathDark() = death(true)
    @Test fun endAttemptLight() = endAttempt(false)
    @Test fun endAttemptDark() = endAttempt(true)
}
