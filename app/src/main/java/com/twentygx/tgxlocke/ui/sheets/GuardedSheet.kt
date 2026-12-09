package com.twentygx.tgxlocke.ui.sheets

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.waitForUpOrCancellation
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.SheetValue
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusManager
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.nestedscroll.NestedScrollConnection
import androidx.compose.ui.input.nestedscroll.NestedScrollSource
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Velocity
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import kotlinx.coroutines.launch

/**
 * A bottom sheet that holds a draft. While [dirty], every way out (a swipe down, a tap on the
 * scrim, the back gesture) stops and asks "Discard changes?" first; with nothing to lose it
 * closes at once. Lists inside never drag the sheet: only a drag on its handle or top does,
 * so scrolling past the top of a long form can't throw the form away.
 *
 * Each sheet puts a [SheetHeader] first, above whatever scrolls. Its two buttons close the
 * sheet by calling [onDismiss] directly, which never asks: the player has already said which
 * way they want it.
 *
 * A tap anywhere in the sheet drops text focus (and the keyboard) before the tapped control
 * acts, so a picker opened from a form doesn't hand the keyboard back when it closes. Text
 * fields opt out with [textFieldTap].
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
        // Read inside the sheet: it is its own window, with its own focus.
        val focus = LocalFocusManager.current
        val fieldTap = remember { FieldTap() }
        CompositionLocalProvider(LocalFieldTap provides fieldTap) {
            Column(Modifier.keepScrollInSheet().clearFocusOnTapOutsideFields(fieldTap, focus), content = content)
        }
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

/**
 * The row that stays put at the top of a guarded sheet: Discard on the left, the sheet's one
 * committing action on the right, the title between them.
 */
@Composable
fun SheetHeader(
    title: String,
    dirty: Boolean,
    onDiscard: () -> Unit,
    onAction: () -> Unit,
    subtitle: String? = null,
    action: String = "Save",
    actionEnabled: Boolean = true,
    destructive: Boolean = false,
) {
    val c = Locke.colors
    Column {
        Row(
            Modifier.fillMaxWidth().padding(start = 8.dp, end = 16.dp, bottom = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            TextButton(onClick = onDiscard, modifier = Modifier.widthIn(min = 80.dp).heightIn(min = 48.dp)) {
                // Berry only when there is something to lose.
                Text("Discard", style = MaterialTheme.typography.labelLarge, color = if (dirty) c.berry else c.ink)
            }
            Column(Modifier.weight(1f).padding(horizontal = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Text(title, style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center, maxLines = 2, overflow = TextOverflow.Ellipsis)
                if (subtitle != null) {
                    Text(subtitle, style = MaterialTheme.typography.bodySmall, color = c.inkMuted, textAlign = TextAlign.Center, maxLines = 2, overflow = TextOverflow.Ellipsis)
                }
            }
            Button(
                onClick = onAction,
                enabled = actionEnabled,
                modifier = Modifier.widthIn(min = 80.dp).heightIn(min = 48.dp),
                shape = LockeShapes.slot,
                colors = ButtonDefaults.buttonColors(
                    containerColor = if (destructive) c.berry else c.lineStrong,
                    contentColor = if (destructive) c.onBerry else c.ground,
                    disabledContainerColor = c.line.copy(alpha = 0.5f),
                    disabledContentColor = c.inkMuted,
                ),
            ) { Text(action, style = MaterialTheme.typography.labelLarge) }
        }
        HorizontalDivider(color = c.line)
    }
}

/** Whether the touch now down landed on a text field. */
private class FieldTap {
    var onField = false
}

private val LocalFieldTap = staticCompositionLocalOf<FieldTap?> { null }

/** Marks a text field in a [GuardedSheet]: a tap on it keeps (or moves) focus instead of dropping it. */
@Composable
fun Modifier.textFieldTap(): Modifier {
    val tap = LocalFieldTap.current ?: return this
    return pointerInput(tap) {
        awaitEachGesture {
            awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
            tap.onField = true
        }
    }
}

/**
 * Watches every tap on its way down to the controls (the initial pass runs parent first), so
 * focus is gone before a button, pill or picker acts, and on empty space too. A drag that
 * scrolls is not a tap and leaves focus alone.
 */
private fun Modifier.clearFocusOnTapOutsideFields(tap: FieldTap, focus: FocusManager): Modifier =
    pointerInput(tap, focus) {
        awaitEachGesture {
            awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
            // This runs before the field under the finger, if any, sets it again.
            tap.onField = false
            val up = waitForUpOrCancellation(PointerEventPass.Initial)
            if (up != null && !tap.onField) focus.clearFocus()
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
