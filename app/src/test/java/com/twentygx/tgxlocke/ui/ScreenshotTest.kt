package com.twentygx.tgxlocke.ui

import com.twentygx.tgxlocke.TgxLockeApp
import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.ui.Modifier
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.bosses.BossesTab
import com.twentygx.tgxlocke.ui.party.PartyTab
import com.twentygx.tgxlocke.ui.route.RouteTab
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
 * Renders the main screens on the JVM to PNGs for design review. Skipped unless
 * Gradle is run with -Pscreenshots; see CLAUDE.md.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h891dp-xxhdpi")
class ScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun sampleState(): RunState {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS_AND_RIVAL, customRules = "No healing items in battle. Faint a wild Pokémon and the area is spent."), starter = "bulbasaur")
        run = run.copy(name = "Kanto, take two", attempts = 2)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sprout", level = 13, nature = "modest") }.ok()
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Gale", level = 12) }.ok()
        run = EncounterEdits.log(run, "route_22", "mankey", EncounterStatus.MISSED, 4).ok()
        run = EncounterEdits.log(run, "route_2", "caterpie", EncounterStatus.CAPTURED, 5, 4).ok()
        run = EncounterEdits.markDead(run, "route_2", Death(DeathCause.TRAINER, opponentName = "Bug Catcher Rick", opponentSpeciesId = "weedle", locationName = "Viridian Forest", level = 7, epitaph = "Chip. Fell to Bug Catcher Rick's Weedle at Viridian Forest, level 7."), 6).ok()
        run = EncounterEdits.update(run, "route_2", 6) { it.copy(nickname = "Chip") }.ok()
        run = EncounterEdits.log(run, "viridian_forest", "pikachu", EncounterStatus.SHINY, 7, 4).ok()
        run = EncounterEdits.update(run, "viridian_forest", 7) { it.copy(nickname = "Volt", level = 15, nature = "jolly") }.ok()
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 8)
        run = EncounterEdits.log(run, "route_3", "jigglypuff", null, 9).ok()
        val route = RouteBuilder.build(run, data)
        return RunState(run, data, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, data))
    }

    private fun shoot(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) {
        val state = sampleState()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                // The run screen's Scaffold paints the ground; the tabs alone don't.
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(state) }
            }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private val actions = RunActions({}, {}, {}, {})

    // The tabs only read the stamp and send edits; a view model over a throwaway store is enough.
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun enabled() = assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())

    @Test fun routeLight() { enabled(); shoot("route", false) { RouteTabPreview(it) } }
    @Test fun routeDark() { enabled(); shoot("route", true) { RouteTabPreview(it) } }
    @Test fun partyLight() { enabled(); shoot("party", false) { PartyTab(it, vm, PaddingValues(), actions) } }
    @Test fun partyDark() { enabled(); shoot("party", true) { PartyTab(it, vm, PaddingValues(), actions) } }
    @Test fun bossesLight() { enabled(); shoot("bosses", false) { BossesTab(it, PaddingValues(), actions) } }
    @Test fun bossesDark() { enabled(); shoot("bosses", true) { BossesTab(it, PaddingValues(), actions) } }

    @Composable
    private fun RouteTabPreview(state: RunState) = RouteTab(state, vm, PaddingValues(), actions)
}
