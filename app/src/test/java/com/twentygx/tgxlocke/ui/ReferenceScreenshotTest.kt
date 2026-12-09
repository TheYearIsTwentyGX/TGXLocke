package com.twentygx.tgxlocke.ui

import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.hasScrollToNodeAction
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
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.ItemFilter
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.ui.reference.DexContent
import com.twentygx.tgxlocke.ui.reference.DexPane
import com.twentygx.tgxlocke.ui.reference.LearnTab
import com.twentygx.tgxlocke.ui.reference.LocationContent
import com.twentygx.tgxlocke.ui.reference.SpeciesContent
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
 * Renders the reference screens (Pokémon, place, Dex and items) on the JVM. These pages
 * scroll, so the window is tall enough to take a whole page in one frame. Skipped unless
 * Gradle is run with -Pscreenshots; see CLAUDE.md.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h2200dp-xhdpi")
class ReferenceScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun sampleState(): RunState {
        var run = newRun(starter = "bulbasaur")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sprout", level = 13) }.ok()
        run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Gale", level = 12) }.ok()
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 8)
        run = RunEdits.setObtained(run, "item:old_rod", true, 9)
        run = RunEdits.setObtained(run, "item:tm28", true, 9)
        run = RunEdits.setObtained(run, "item:tm39", true, 9)
        val route = RouteBuilder.build(run, data)
        return RunState(run, data, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, data))
    }

    private fun shoot(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) = shoot(name, dark, {}, content)

    private fun shoot(name: String, dark: Boolean, prepare: () -> Unit, content: @Composable (RunState) -> Unit) {
        val state = sampleState()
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

    private fun enabled() = assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
    private val noop: (String, Boolean) -> Unit = { _, _ -> }

    private fun both(name: String, content: @Composable (RunState) -> Unit) {
        enabled()
        shoot(name, false, content)
    }

    @Test fun speciesLight() = both("species") { SpeciesContent(it, "bulbasaur", "starter", {}, noop) }
    @Test fun speciesDark() { enabled(); shoot("species", true) { SpeciesContent(it, "bulbasaur", "starter", {}, noop) } }
    @Test fun speciesEeveeLight() = both("species-eevee") { SpeciesContent(it, "eevee", null, {}, noop) }
    @Test fun speciesEeveeDark() { enabled(); shoot("species-eevee", true) { SpeciesContent(it, "eevee", null, {}, noop) } }
    /** Scrolls the species page so its recommended moves sit at the top. */
    private fun toMoves(smogon: Boolean = false, set: String? = null): () -> Unit = {
        compose.onNode(hasScrollToNodeAction()).performScrollToNode(hasText("Recommended moves"))
        if (smogon) compose.onAllNodesWithText("Smogon ADV")[0].performClick()
        set?.let { compose.onNodeWithText(it, substring = true).performClick() }
        compose.waitForIdle()
        compose.onNode(hasScrollToNodeAction()).performScrollToNode(hasText("Recommended moves"))
    }

    /** Abra's in-game pick, graded as Alakazam, with where and when to get each move. */
    @Test fun movesAbraLight() { enabled(); shoot("species-moves-abra", false, toMoves()) { SpeciesContent(it, "abra", null, {}, noop) } }
    @Test fun movesAbraDark() { enabled(); shoot("species-moves-abra", true, toMoves()) { SpeciesContent(it, "abra", null, {}, noop) } }

    /** Gengar's Smogon set: Ice Punch is an Emerald tutor move, flagged. */
    @Test fun movesGengarLight() { enabled(); shoot("species-moves-gengar-smogon", false, toMoves(true, "Offensive")) { SpeciesContent(it, "gengar", null, {}, noop) } }
    @Test fun movesGengarDark() { enabled(); shoot("species-moves-gengar-smogon", true, toMoves(true, "Offensive")) { SpeciesContent(it, "gengar", null, {}, noop) } }

    /** Snorlax's Choice Band set: Self-Destruct is an Emerald tutor move here, so a substitute stands in. */
    @Test fun movesSnorlaxLight() { enabled(); shoot("species-moves-snorlax-smogon", false, toMoves(true, "Choice Band")) { SpeciesContent(it, "snorlax", null, {}, noop) } }
    @Test fun movesSnorlaxDark() { enabled(); shoot("species-moves-snorlax-smogon", true, toMoves(true, "Choice Band")) { SpeciesContent(it, "snorlax", null, {}, noop) } }

    @Test fun speciesTmsLight() = both("species-tms") { SpeciesContent(it, "bulbasaur", "starter", {}, noop, LearnTab.MACHINES) }
    @Test fun speciesTmsDark() { enabled(); shoot("species-tms", true) { SpeciesContent(it, "bulbasaur", "starter", {}, noop, LearnTab.MACHINES) } }
    @Test fun speciesGatedLight() = both("species-gated") { SpeciesContent(it, "golbat", null, {}, noop, LearnTab.TUTORS) }
    @Test fun speciesGatedDark() { enabled(); shoot("species-gated", true) { SpeciesContent(it, "golbat", null, {}, noop, LearnTab.TUTORS) } }
    @Test fun speciesEggLight() = both("species-egg") { SpeciesContent(it, "pikachu", null, {}, noop, LearnTab.EGG) }
    @Test fun speciesEggDark() { enabled(); shoot("species-egg", true) { SpeciesContent(it, "pikachu", null, {}, noop, LearnTab.EGG) } }

    @Test fun locationLight() = both("location-mt-moon") { LocationContent(it, "mt_moon", {}, noop) }
    @Test fun locationDark() { enabled(); shoot("location-mt-moon", true) { LocationContent(it, "mt_moon", {}, noop) } }
    @Test fun locationRodLight() = both("location-route-12") { LocationContent(it, "route_12", {}, noop) }
    @Test fun locationRodDark() { enabled(); shoot("location-route-12", true) { LocationContent(it, "route_12", {}, noop) } }
    @Test fun locationTowerLight() = both("location-pokemon-tower") { LocationContent(it, "pokemon_tower", {}, noop) }
    @Test fun locationTowerDark() { enabled(); shoot("location-pokemon-tower", true) { LocationContent(it, "pokemon_tower", {}, noop) } }

    @Test fun dexLight() = both("dex") { DexContent(it, PaddingValues(), noop) }
    @Test fun dexDark() { enabled(); shoot("dex", true) { DexContent(it, PaddingValues(), noop) } }
    @Test fun tmsLight() = both("tms") { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.TMS, setOf("tm28@cerulean_city")) }
    @Test fun tmsDark() { enabled(); shoot("tms", true) { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.TMS, setOf("tm28@cerulean_city")) } }
    @Test fun hiddenLight() = both("hidden") { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.HIDDEN) }
    @Test fun hiddenDark() { enabled(); shoot("hidden", true) { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.HIDDEN) } }
    @Test fun hmsLight() = both("hms") { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.HMS) }
    @Test fun hmsDark() { enabled(); shoot("hms", true) { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.HMS) } }
    @Test fun keysLight() = both("keys") { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.ENCOUNTER_KEYS) }
    @Test fun keysDark() { enabled(); shoot("keys", true) { DexContent(it, PaddingValues(), noop, DexPane.ITEMS, ItemFilter.ENCOUNTER_KEYS) } }
}
