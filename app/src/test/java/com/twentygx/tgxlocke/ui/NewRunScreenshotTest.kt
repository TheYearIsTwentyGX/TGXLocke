package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.frData
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.runs.GamePicker
import com.twentygx.tgxlocke.ui.runs.PlayerPicker
import com.twentygx.tgxlocke.ui.runs.RivalPathPicker
import com.twentygx.tgxlocke.ui.runs.StarterPicker
import com.twentygx.tgxlocke.ui.settings.RuleHints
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
 * The top of New run: the game picker over the real catalog (the ROM hacks in their own group),
 * then the player (Hoenn), the starters and the rival's path (Yellow). Skipped unless -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h1500dp-xxhdpi")
class NewRunScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun shoot(dark: Boolean, selected: String) {
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) { Screen(selected) }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "new-run-${selected}-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    @Composable
    private fun Screen(initial: String) {
        var game by remember { mutableStateOf(initial) }
        val d = if (initial == "firered" || initial == "leafgreen") frData else runBlocking { gameDataRepository.load(GameId(initial)) }
        var starter by remember { mutableStateOf<String?>(mapOf("emerald" to "mudkip", "firered" to "charmander", "leafgreen" to "charmander")[initial] ?: d.starters.last()) }
        var player by remember { mutableStateOf(d.game.players.firstOrNull()?.id) }
        var rivalPath by remember { mutableStateOf(d.game.rivalPaths?.options?.first()?.id) }
        Column(Modifier.fillMaxSize().background(Locke.colors.ground).verticalScroll(rememberScrollState())) {
            ScreenHeader("New run", onBack = {})
            GroupHeading("Game")
            GamePicker(gameDataRepository.games(), game, { game = it.id.value }, Modifier.padding(horizontal = 20.dp, vertical = 8.dp))
            if (d.game.players.isNotEmpty()) {
                GroupHeading("Player")
                PlayerPicker(d.game.players, player!!, { player = it }, Modifier.padding(horizontal = 20.dp, vertical = 4.dp))
            }
            GroupHeading("Starter")
            StarterPicker(d, starter, { starter = it }, Modifier.padding(horizontal = 20.dp, vertical = 8.dp))
            d.game.rivalPaths?.let { paths ->
                GroupHeading(paths.name)
                RivalPathPicker(paths, rivalPath!!, { rivalPath = it }, Modifier.padding(horizontal = 20.dp, vertical = 4.dp))
            }
            if (d.game.ruleHints.isNotEmpty()) {
                GroupHeading("Rules")
                RuleHints(d.game.ruleHints)
            }
        }
    }

    private fun enabled() = assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())

    @Test fun fireRedLight() { enabled(); shoot(false, "firered") }
    @Test fun fireRedDark() { enabled(); shoot(true, "firered") }
    @Test fun leafGreenLight() { enabled(); shoot(false, "leafgreen") }
    @Test fun yellowLight() { enabled(); shoot(false, "yellow") }
    @Test fun yellowDark() { enabled(); shoot(true, "yellow") }
    @Test fun emeraldLight() { enabled(); shoot(false, "emerald") }
    @Test fun emeraldDark() { enabled(); shoot(true, "emerald") }
    // Taller: 21 starters, seven rows.
    @Config(qualifiers = "w411dp-h2100dp-xxhdpi") @Test fun inclementLight() { enabled(); shoot(false, "inclement_emerald") }
    @Config(qualifiers = "w411dp-h2100dp-xxhdpi") @Test fun inclementDark() { enabled(); shoot(true, "inclement_emerald") }
    @Test fun runAndBunLight() { enabled(); shoot(false, "run_and_bun") }
    @Test fun runAndBunDark() { enabled(); shoot(true, "run_and_bun") }
    // The last ROM hack card: a little taller than the default.
    @Config(qualifiers = "w411dp-h1600dp-xxhdpi") @Test fun emeraldKaizoLight() { enabled(); shoot(false, "emerald_kaizo") }
    @Config(qualifiers = "w411dp-h1600dp-xxhdpi") @Test fun emeraldKaizoDark() { enabled(); shoot(true, "emerald_kaizo") }
    // Taller still: 27 starters, nine rows.
    @Config(qualifiers = "w411dp-h2500dp-xxhdpi") @Test fun radicalRedLight() { enabled(); shoot(false, "radical_red") }
    @Config(qualifiers = "w411dp-h2500dp-xxhdpi") @Test fun radicalRedDark() { enabled(); shoot(true, "radical_red") }
    // The picker grows with each generation: tall enough for Gen V and Black 2's Challenge Mode under it.
    @Config(qualifiers = "w411dp-h2900dp-xxhdpi") @Test fun black2ChallengeLight() { enabled(); shoot(false, "black_2_challenge") }
    @Config(qualifiers = "w411dp-h2900dp-xxhdpi") @Test fun black2ChallengeDark() { enabled(); shoot(true, "black_2_challenge") }
    // X: the Gen 6 cards, Calem and Serena, and the game's rule hints (the Exp. Share) under Rules.
    @Config(qualifiers = "w411dp-h3200dp-xxhdpi") @Test fun xLight() { enabled(); shoot(false, "x") }
    @Config(qualifiers = "w411dp-h3200dp-xxhdpi") @Test fun xDark() { enabled(); shoot(true, "x") }
}
