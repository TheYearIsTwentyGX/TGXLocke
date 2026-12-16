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
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.rejected
import org.junit.Assert.assertEquals
import com.twentygx.tgxlocke.domain.ok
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
 * A run's own story order, for games whose story is free (Scarlet and Violet). LeafGreen's data
 * stands in with `freeOrder` set, as the Gen 2 previews borrow Crystal's rules: Lt. Surge is moved
 * ahead of Misty, Brock is beaten, and the Bosses tab is in Reorder mode, its arrows on every row.
 * The route line shows the same order. Skipped unless Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class StoryOrderScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val open: GameData by lazy { data.withGame(data.game.copy(freeOrder = true)) }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun state(): RunState {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "bulbasaur", game = open)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sprout", level = 14) }.ok()
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        run = RunEdits.beatBoss(run, open, "rival_oaks_lab", 3)
        run = RunEdits.beatBoss(run, open, "brock", 4)
        run = StoryOrder.moveBefore(run, open, "boss:lt_surge", "boss:rival_cerulean", 5).ok()
        // Celadon needs Cut, which needs Misty's badge: Erika can't go ahead of her.
        assertEquals("Erika needs Misty first.", StoryOrder.moveBefore(run, open, "boss:erika", "boss:misty", 6).rejected())
        val route = RouteBuilder.build(run, open)
        return RunState(run, open, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, open))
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

    private fun bosses(dark: Boolean) = shoot("story-order-bosses", dark) {
        BossesTab(it, PaddingValues(), actions, onEdit = {}, startReordering = true)
    }
    private fun route(dark: Boolean) = shoot("story-order-route", dark) { RouteTab(it, vm, PaddingValues(), actions) }

    @Test fun bossesLight() = bosses(false)
    @Test fun bossesDark() = bosses(true)
    @Test fun routeLight() = route(false)
    @Test fun routeDark() = route(true)
}
