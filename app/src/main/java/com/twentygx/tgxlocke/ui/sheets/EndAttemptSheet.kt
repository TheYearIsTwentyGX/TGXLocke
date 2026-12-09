package com.twentygx.tgxlocke.ui.sheets

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.AttemptHistory
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.ToggleRow
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/** Archives the running attempt with its cause of wipe, and optionally starts the next one from a clean route. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun EndAttemptSheet(state: RunState, vm: RunViewModel, onDismiss: () -> Unit) {
    val c = Locke.colors
    val run = state.run
    val suggestion = remember(run) { AttemptHistory.suggestCause(run, state.data) }
    var cause by rememberSaveable { mutableStateOf(suggestion) }
    var fresh by rememberSaveable { mutableStateOf(true) }

    GuardedSheet(
        onDismiss = onDismiss,
        dirty = cause != suggestion || !fresh,
        discardText = "Attempt ${run.attempts} keeps going, and what you wrote won't be kept.",
    ) {
        SheetHeader(
            title = "Attempt ${run.attempts}",
            dirty = cause != suggestion || !fresh,
            action = "End attempt",
            destructive = true,
            onDiscard = onDismiss,
            onAction = {
                vm.edit { r, now -> Edit.Ok(AttemptHistory.endAttempt(r, state.data, cause, fresh, now)) }
                onDismiss()
            },
        )
        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(top = 12.dp).navigationBarsPadding().padding(bottom = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(
                "It goes into your history with how far it got. Keep it short: what ended it.",
                style = MaterialTheme.typography.bodyMedium,
                color = c.inkMuted,
            )
            OutlinedTextField(
                cause,
                { cause = it.take(80) },
                label = { Text("What ended it") },
                placeholder = { Text("Wiped to Misty's Starmie") },
                singleLine = true,
                shape = LockeShapes.field,
                modifier = Modifier.fillMaxWidth().textFieldTap(),
            )
            ToggleRow(
                "Start the next attempt fresh",
                fresh,
                { fresh = it },
                modifier = Modifier.padding(horizontal = 0.dp),
                detail = if (fresh) "Clears encounters, team and wins. Your rules, starter and custom places stay." else "Everything stays as it is; only the attempt counter moves.",
            )
        }
    }
}
