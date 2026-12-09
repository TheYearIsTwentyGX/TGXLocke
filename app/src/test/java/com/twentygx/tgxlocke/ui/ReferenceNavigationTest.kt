package com.twentygx.tgxlocke.ui

import com.twentygx.tgxlocke.TgxLockeApp
import androidx.activity.ComponentActivity
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasAnyDescendant
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performSemanticsAction
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertTrue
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

    @Test fun aTeamMemberOpensItsDetailsAndTheDexAndBackWalksHome() {
        start()
        compose.onNodeWithText("Party").performClick()
        waitFor { shown("Team analysis") }
        // A tap on the card opens the read-only details, not the edit sheet.
        compose.onAllNodesWithText("Pidgey").onFirst().performClick()
        waitFor { shown("Traits") }
        compose.onNodeWithText("Met at Route 1, level 3").assertIsDisplayed()
        assertTrue(compose.onAllNodesWithText("Save").fetchSemanticsNodes().isEmpty())

        // Dex entry opens the species on top; Back returns to the details, then the party.
        compose.onNodeWithText("Dex entry").performClick()
        waitFor { shown("National Dex 016") }
        back()
        waitFor { shown("Traits") }
        back()
        waitFor { shown("Team analysis") && !shown("Traits") }
    }

    @Test fun theDetailsLevelUpButtonGoesThroughTheRulesAndUndo() {
        start()
        compose.onNodeWithText("Party").performClick()
        waitFor { shown("Team analysis") }
        compose.onAllNodesWithText("Pidgey").onFirst().performClick()
        waitFor { shown("Level up to 4") }
        compose.onNodeWithText("Level up to 4").performClick()
        waitFor { shown("Level up to 5") }
        // The snackbar offers the step back.
        waitFor { shown("Undo") }
        compose.onNodeWithText("Undo").performClick()
        waitFor { shown("Level up to 4") }
    }

    @Test fun theTeamCardLevelsUpInOneTap() {
        start()
        compose.onNodeWithText("Party").performClick()
        waitFor { shown("Team analysis") }
        compose.onNodeWithContentDescription("Level up Pidgey").performClick()
        // Pidgey was met at 3; one tap makes it 4 and says so.
        waitFor { shown("Pidgey is level 4.") }
    }

    @Test fun editingFromDetailsAsksBeforeThrowingChangesAway() {
        start()
        compose.onNodeWithText("Party").performClick()
        waitFor { shown("Team analysis") }
        compose.onAllNodesWithText("Pidgey").onFirst().performClick()
        waitFor { shown("Traits") }
        compose.onNodeWithText("Edit").performClick()
        waitFor { sheetOpen() }

        // With nothing changed, Back closes the sheet at once.
        sheetBack()
        waitFor { !sheetOpen() }

        compose.onNodeWithText("Edit").performClick()
        waitFor { sheetOpen() }
        compose.onNode(hasText("Nickname", substring = true) and hasSetTextAction()).performTextInput("Gale")
        compose.waitForIdle()
        // Typing alone never asks.
        assertTrue(!shown("Discard changes?"))

        // A tap on the scrim asks instead of closing. (Its middle is under the sheet, so tap it by its action.)
        compose.onNodeWithContentDescription("Close sheet").performSemanticsAction(SemanticsActions.OnClick)
        waitFor { shown("Discard changes?") }
        compose.onNodeWithText("Keep editing").performClick()
        waitFor { !shown("Discard changes?") }
        assertTrue(sheetOpen())

        sheetBack()
        waitFor { shown("Discard changes?") }
        compose.onNodeWithText("Keep editing").performClick()
        waitFor { !shown("Discard changes?") }
        // Still open, with the typing intact.
        assertTrue(sheetOpen() && shown("Gale"))

        sheetBack()
        waitFor { shown("Discard changes?") }
        // The question's own Discard, not the one at the top of the sheet behind it.
        compose.onNode(hasText("Discard") and hasAnyAncestor(isDialog() and hasAnyDescendant(hasText("Discard changes?")))).performClick()
        waitFor { !sheetOpen() }
        // Nothing was saved.
        assertTrue(compose.onAllNodesWithText("Gale").fetchSemanticsNodes().isEmpty())
    }

    private fun sheetOpen() = compose.onAllNodes(hasText("Nickname", substring = true)).fetchSemanticsNodes().isNotEmpty()

    /** The system Back gesture, as the sheet's own window receives it. */
    private fun sheetBack() {
        compose.runOnUiThread {
            // The newest shown window that is a bottom sheet (an alert dialog is a window too).
            val sheet = org.robolectric.shadows.ShadowDialog.getShownDialogs()
                .filterIsInstance<androidx.activity.ComponentDialog>()
                .last { it.isShowing && it.javaClass.name.contains("BottomSheet") }
            sheet.onBackPressedDispatcher.onBackPressed()
        }
        compose.waitForIdle()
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
