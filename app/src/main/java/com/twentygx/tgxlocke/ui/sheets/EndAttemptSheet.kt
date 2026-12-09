package com.twentygx.tgxlocke.ui.sheets

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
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

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = c.surface,
        shape = LockeShapes.sheet,
    ) {
        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).navigationBarsPadding(),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("End attempt ${run.attempts}", style = MaterialTheme.typography.headlineSmall)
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
                modifier = Modifier.fillMaxWidth(),
            )
            ToggleRow(
                "Start the next attempt fresh",
                fresh,
                { fresh = it },
                modifier = Modifier.padding(horizontal = 0.dp),
                detail = if (fresh) "Clears encounters, team and wins. Your rules, starter and custom places stay." else "Everything stays as it is; only the attempt counter moves.",
            )
            Button(
                onClick = {
                    vm.edit { r, now -> Edit.Ok(AttemptHistory.endAttempt(r, state.data, cause, fresh, now)) }
                    onDismiss()
                },
                modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
                shape = LockeShapes.slot,
                colors = ButtonDefaults.buttonColors(containerColor = c.berry, contentColor = c.onBerry),
            ) { Text("End attempt ${run.attempts}", style = MaterialTheme.typography.labelLarge) }
            TextButton(onClick = onDismiss, modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp)) { Text("Keep playing", color = c.inkMuted) }
        }
    }
}
