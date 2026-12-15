package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.hasScrollToNodeAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.reference.LocationContent
import com.twentygx.tgxlocke.ui.reference.SpeciesContent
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
 * Gold and Crystal's own data on the reference screens: a Pokémon page under Gen 2 rules, and
 * places with morning, day and night tables, Headbutt trees and the Bug-Catching Contest.
 * Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class JohtoScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun game(id: String) = runBlocking { gameDataRepository.load(GameId(id)) }

    private fun stateOf(d: GameData): RunState {
        var run = newRun(starter = "cyndaquil", game = d)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Ember", level = 12) }.ok()
        run = EncounterEdits.log(run, "route_29", "sentret", EncounterStatus.CAPTURED, 2, 3).ok()
        run = RunEdits.beatBoss(run, "rival_cherrygrove", 4)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(name: String, dark: Boolean, d: GameData, prepare: () -> Unit = {}, content: @Composable (RunState) -> Unit) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val state = stateOf(d)
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(state) }
            }
        }
        compose.waitForIdle()
        prepare()
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private val noop: (String, Boolean) -> Unit = { _, _ -> }

    /** Scrolls to the recommended moves and opens Smogon's GSC sets. */
    private val toSmogon: () -> Unit = {
        compose.onNode(hasScrollToNodeAction()).performScrollToNode(hasText("Recommended moves"))
        compose.onAllNodesWithText("Smogon GSC")[0].performClick()
        compose.waitForIdle()
        compose.onNode(hasScrollToNodeAction()).performScrollToNode(hasText("Recommended moves"))
    }

    private fun heracross(dark: Boolean) = shoot("gen2-species-heracross", dark, game("gold")) { SpeciesContent(it, "heracross", null, {}, noop) }
    private fun heracrossMoves(dark: Boolean) = shoot("gen2-species-heracross-smogon", dark, game("gold"), toSmogon) { SpeciesContent(it, "heracross", null, {}, noop) }
    private fun route29(dark: Boolean) = shoot("gen2-location-route-29", dark, game("gold")) { LocationContent(it, "route_29", {}, noop) }
    private fun park(dark: Boolean) = shoot("gen2-location-national-park", dark, game("crystal")) { LocationContent(it, "national_park", {}, noop) }

    @Test fun heracrossLight() = heracross(false)
    @Test fun heracrossDark() = heracross(true)
    @Test fun heracrossMovesLight() = heracrossMoves(false)
    @Test fun heracrossMovesDark() = heracrossMoves(true)
    @Test fun route29Light() = route29(false)
    @Test fun route29Dark() = route29(true)
    @Test fun parkLight() = park(false)
    @Test fun parkDark() = park(true)
}
