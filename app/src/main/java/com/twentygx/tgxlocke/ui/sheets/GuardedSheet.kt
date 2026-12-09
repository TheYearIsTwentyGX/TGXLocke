package com.twentygx.tgxlocke.ui.sheets

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.SheetValue
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.nestedscroll.NestedScrollConnection
import androidx.compose.ui.input.nestedscroll.NestedScrollSource
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.unit.Velocity
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import kotlinx.coroutines.launch

/**
 * A bottom sheet that holds a draft. While [dirty], every way out (a swipe down, a tap on the
 * scrim, the back gesture) stops and asks "Discard changes?" first; with nothing to lose it
 * closes at once. Lists inside never drag the sheet: only a drag on its handle or top does,
 * so scrolling past the top of a long form can't throw the form away.
 *
 * Saving closes the sheet by calling [onDismiss] directly, which never asks.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GuardedSheet(
    onDismiss: () -> Unit,
    dirty: Boolean,
    discardText: String = "Your changes haven't been saved.",
    content: @Composable ColumnScope.() -> Unit,
) {
    val c = Locke.colors
    val scope = rememberCoroutineScope()
    val dirtyNow by rememberUpdatedState(dirty)
    var asking by remember { mutableStateOf(false) }
    var discarding by remember { mutableStateOf(false) }
    // The sheet asks before it settles hidden, whatever moved it there: a swipe, a scrim tap or back.
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true) { target ->
        if (target == SheetValue.Hidden && dirtyNow && !discarding) {
            asking = true
            false
        } else true
    }

    ModalBottomSheet(
        onDismissRequest = { if (dirtyNow && !discarding) asking = true else onDismiss() },
        sheetState = sheetState,
        containerColor = c.surface,
        shape = LockeShapes.sheet,
    ) {
        BackHandler(enabled = dirty && !discarding) { asking = true }
        Column(Modifier.keepScrollInSheet(), content = content)
        if (asking) {
            DiscardDialog(
                text = discardText,
                onKeep = { asking = false },
                onDiscard = {
                    asking = false
                    discarding = true
                    scope.launch { sheetState.hide() }.invokeOnCompletion { onDismiss() }
                },
            )
        }
    }
}

/** "Discard changes?", with "Keep editing" as the calm way out. */
@Composable
fun DiscardDialog(
    text: String,
    onKeep: () -> Unit,
    onDiscard: () -> Unit,
    title: String = "Discard changes?",
) {
    val c = Locke.colors
    AlertDialog(
        onDismissRequest = onKeep,
        title = { Text(title) },
        text = { Text(text) },
        // The same arrangement as the app's other confirmations ("Clear encounter" / "Keep it").
        confirmButton = { TextButton(onClick = onDiscard) { Text("Discard", color = c.berry) } },
        dismissButton = { TextButton(onClick = onKeep) { Text("Keep editing") } },
    )
}

/**
 * Keeps a sheet's scrolling to itself: what a list inside can't use (the pull past its top,
 * a fling's leftover speed) is swallowed here instead of reaching the sheet, which would
 * otherwise drag down and dismiss.
 */
fun Modifier.keepScrollInSheet(): Modifier = nestedScroll(SwallowLeftoverScroll)

private object SwallowLeftoverScroll : NestedScrollConnection {
    override fun onPostScroll(consumed: Offset, available: Offset, source: NestedScrollSource): Offset = available
    override suspend fun onPostFling(consumed: Velocity, available: Velocity): Velocity = available
}
