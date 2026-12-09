package com.twentygx.tgxlocke.ui

import androidx.activity.ComponentActivity
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsFocused
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasScrollToNodeAction
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.isFocused
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** The encounter edit sheet: its Save and Discard header, and where the text focus goes. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h891dp-xxhdpi")
class EncounterSheetTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

    private val container by lazy { ApplicationProvider.getApplicationContext<TgxLockeApp>().container }
    private lateinit var runId: String

    private val level = hasText("Level") and hasSetTextAction()
    private val nickname = hasText("Nickname", substring = true) and hasSetTextAction()

    /** Opens the sheet of the Pidgey caught on Route 1. */
    private fun openSheet() {
        runBlocking {
            var run = newRun(starter = "bulbasaur")
            run = EncounterEdits.log(run, "route_1", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
            runId = run.id
            container.runs.save(run)
            container.runs.setActive(run.id)
        }
        compose.setContent { CompositionLocalProvider(LocalAppContainer provides container) { TgxLockeRoot() } }
        waitFor { shown("Route 1") }
        compose.onAllNodesWithText("Route 1").onFirst().performClick()
        waitFor { sheetOpen() }
    }

    private fun waitFor(condition: () -> Boolean) = compose.waitUntil(timeoutMillis = 20_000, condition)

    private fun shown(text: String) = compose.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty()

    private fun sheetOpen() = compose.onAllNodes(nickname).fetchSemanticsNodes().isNotEmpty()

    private fun saved(): Encounter = runBlocking { container.runs.run(runId).first()!!.encounter("route_1")!! }

    private fun assertNothingFocused() {
        compose.waitForIdle()
        compose.onAllNodes(hasSetTextAction() and isFocused()).assertCountEquals(0)
    }

    private fun focusLevel() {
        compose.onNode(level).performScrollTo().performClick()
        compose.onNode(level).assertIsFocused()
    }

    @Test fun pickingAMoveAfterTypingALevelLeavesTheKeyboardDown() {
        openSheet()
        focusLevel()

        compose.onNodeWithText("Move 1").performScrollTo().performClick()
        waitFor { shown("Search any move") }
        compose.onAllNodesWithText("Tackle").onFirst().performClick()
        waitFor { !shown("Search any move") }

        compose.onNodeWithText("Tackle").assertIsDisplayed()
        assertNothingFocused()
    }

    @Test fun otherControlsAndEmptySpaceDropFocusAndKeepWhatWasTyped() {
        openSheet()

        // From one text field to another, focus just moves.
        focusLevel()
        compose.onNode(nickname).performScrollTo().performClick()
        compose.onNode(nickname).assertIsFocused()
        compose.onNode(nickname).performTextInput("Gale")

        // A pill, the nature picker and a plain label each drop it.
        compose.onNodeWithText("♀ Female").performScrollTo().performClick()
        assertNothingFocused()

        focusLevel()
        compose.onNodeWithText("Nature").performScrollTo().performClick()
        assertNothingFocused()
        compose.onNodeWithText("Not set").performClick()
        assertNothingFocused()

        focusLevel()
        compose.onNodeWithText("Moves").performScrollTo().performClick()
        assertNothingFocused()

        compose.onNodeWithText("Gale").assertExists()
        compose.onNodeWithText("Save").performClick()
        waitFor { !sheetOpen() }
        waitFor { saved().nickname == "Gale" }
    }

    @Test fun saveWaitsForAChangeAndStaysPutWhileTheFormScrolls() {
        openSheet()
        compose.onNodeWithText("Save").assertIsNotEnabled()

        // The sheet's form is the one lazy list inside a dialog window.
        val form = compose.onNode(hasScrollToNodeAction() and hasAnyAncestor(isDialog()))
        form.performScrollToNode(hasText("Clear this encounter"))
        compose.onNodeWithText("Clear this encounter").assertIsDisplayed()
        compose.onNodeWithText("Save").assertIsDisplayed()
        compose.onNodeWithText("Discard").assertIsDisplayed()

        form.performScrollToNode(nickname)
        compose.onNode(nickname).performTextInput("Gale")
        compose.onNodeWithText("Save").assertIsEnabled()
    }

    @Test fun discardClosesWithoutAskingAndSavesNothing() {
        openSheet()
        compose.onNode(nickname).performScrollTo().performTextInput("Gale")
        compose.onNodeWithText("Discard").performClick()
        waitFor { !sheetOpen() }

        assertEquals(false, shown("Discard changes?"))
        assertEquals("", saved().nickname)
    }
}
