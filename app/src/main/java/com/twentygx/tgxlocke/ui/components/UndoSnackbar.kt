package com.twentygx.tgxlocke.ui.components

import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.SnackbarResult
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import com.twentygx.tgxlocke.ui.RunViewModel
import kotlinx.coroutines.flow.collectLatest

/**
 * Shows each accepted edit as a snackbar with Undo. A newer edit replaces the one on screen,
 * so quick taps never queue up a backlog of snackbars.
 */
@Composable
fun UndoSnackbarEffect(vm: RunViewModel, host: SnackbarHostState) {
    LaunchedEffect(vm) {
        vm.undoOffers.collectLatest { label ->
            val result = host.showSnackbar(label, actionLabel = "Undo", duration = SnackbarDuration.Short)
            if (result == SnackbarResult.ActionPerformed) vm.undo()
        }
    }
}
