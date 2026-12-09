package com.twentygx.tgxlocke.ui

import com.twentygx.tgxlocke.TgxLockeApp
import androidx.activity.ComponentActivity
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import kotlinx.coroutines.runBlocking
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * Drives the real nav host over the real game data: the reference screens open each
 * other and the system Back button walks the stack the way a player expects.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h891dp-xxhdpi")
class ReferenceNavigationTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

    private fun start() {
        val container = ApplicationProvider.getApplicationContext<TgxLockeApp>().container
        runBlocking {
            var run = newRun(starter = "bulbasaur")
            run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
            container.runs.save(run)
            container.runs.setActive(run.id)
        }
        compose.setContent { CompositionLocalProvider(LocalAppContainer provides container) { TgxLockeRoot() } }
        waitFor { compose.onAllNodesWithText("Route 1").fetchSemanticsNodes().isNotEmpty() }
    }

    private fun waitFor(condition: () -> Boolean) {
        compose.waitUntil(timeoutMillis = 20_000, condition)
    }

    private fun back() {
        compose.runOnUiThread { compose.activity.onBackPressedDispatcher.onBackPressed() }
        compose.waitForIdle()
    }

    private fun shown(text: String) = compose.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty()

    @Test fun routeToPlaceToPokemonAndBackAgain() {
        start()
        compose.onNodeWithContentDescription("Encounter table for Route 1").performClick()
        waitFor { shown("Wild Pokémon") }
        compose.onNodeWithText("Wild Pokémon").assertIsDisplayed()

        // A species row opens the Pokémon screen on top of the place.
        compose.onAllNodesWithText("Rattata").onFirst().performClick()
        waitFor { shown("National Dex 019") }
        compose.onNodeWithText("Base stats").assertIsDisplayed()

        // Back returns to the place, then the route, with its state intact.
        back()
        waitFor { shown("Wild Pokémon") }
        back()
        waitFor { compose.onAllNodesWithText("Route 1").fetchSemanticsNodes().isNotEmpty() && !shown("Wild Pokémon") }
        compose.onNodeWithContentDescription("Encounter table for Route 1").assertIsDisplayed()
    }

    @Test fun backFromAPokemonReturnsToTheEncounterPicker() {
        start()
        // Open Route 2's slot: the picker lists its species with an info button each.
        compose.onAllNodesWithText("Route 2").onFirst().performClick()
        compose.waitForIdle()
        waitFor { compose.onAllNodes(hasContentDescription("Open Caterpie in the Dex")).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithContentDescription("Open Caterpie in the Dex").performClick()
        waitFor { shown("National Dex 010") }

        back()
        // The picker is still open, ready to log what the player found.
        waitFor { compose.onAllNodes(hasContentDescription("Open Caterpie in the Dex")).fetchSemanticsNodes().isNotEmpty() }
    }

    @Test fun dexTabSearchOpensAPokemonAndBackKeepsTheSearch() {
        start()
        compose.onNodeWithText("Dex").performClick()
        waitFor { shown("Search by name or number") }
        compose.onNodeWithText("Search by name or number").performTextInput("pika")
        waitFor { shown("Pikachu") }
        compose.onAllNodesWithText("Pikachu").onFirst().performClick()
        waitFor { shown("National Dex 025") }

        back()
        waitFor { shown("Search by name or number") || compose.onAllNodes(hasText("pika")).fetchSemanticsNodes().isNotEmpty() }
        // Still on the Dex tab with the search typed in.
        compose.onNodeWithText("pika").assertIsDisplayed()
    }
}
