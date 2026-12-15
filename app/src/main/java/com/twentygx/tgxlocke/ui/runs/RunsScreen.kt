package com.twentygx.tgxlocke.ui.runs

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.ui.AppViewModel
import com.twentygx.tgxlocke.ui.Loadable
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.StatusNode
import com.twentygx.tgxlocke.ui.route.NameDialog
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import java.text.DateFormat
import java.util.Date

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun RunsScreen(app: AppViewModel, onOpenRun: (String) -> Unit, onNewRun: () -> Unit, onSettings: () -> Unit) {
    val c = Locke.colors
    val runsState by app.runs.collectAsStateWithLifecycle()
    val active by app.activeRunId.collectAsStateWithLifecycle()
    val runs = (runsState as? Loadable.Ready)?.value.orEmpty()
    val activeId = (active as? Loadable.Ready)?.value
    var menuFor by remember { mutableStateOf<String?>(null) }
    var renaming by remember { mutableStateOf<Run?>(null) }
    var deleting by remember { mutableStateOf<Run?>(null) }

    Box(Modifier.fillMaxSize().background(c.ground)) {
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 120.dp)) {
            item {
                ScreenHeader("Your runs", onBack = null, actions = {
                    IconButton(onClick = onSettings) { Icon(Icons.Filled.Settings, contentDescription = "Settings", tint = c.inkMuted) }
                })
            }
            if (runs.isEmpty()) {
                item {
                    Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("No runs yet", style = MaterialTheme.typography.headlineMedium)
                        Text(
                            "Start a run to track every encounter, catch and loss on your way through the game.",
                            style = MaterialTheme.typography.bodyLarge,
                            color = c.inkMuted,
                        )
                        Button(
                            onClick = onNewRun,
                            shape = LockeShapes.slot,
                            colors = ButtonDefaults.buttonColors(containerColor = c.leaf, contentColor = c.onLeaf),
                            modifier = Modifier.heightIn(min = 56.dp),
                        ) { Text("Start a run", style = MaterialTheme.typography.labelLarge) }
                    }
                }
            }
            items(runs, key = { it.id }) { run ->
                Box {
                    RunRow(
                        run = run,
                        isActive = run.id == activeId,
                        modifier = Modifier.combinedClickable(
                            onClick = { onOpenRun(run.id) },
                            onLongClick = { menuFor = run.id },
                        ),
                        onMenu = { menuFor = run.id },
                    )
                    DropdownMenu(expanded = menuFor == run.id, onDismissRequest = { menuFor = null }) {
                        DropdownMenuItem(text = { Text("Rename") }, onClick = { menuFor = null; renaming = run })
                        DropdownMenuItem(text = { Text("Delete", color = c.berry) }, onClick = { menuFor = null; deleting = run })
                    }
                }
            }
        }
        if (runs.isNotEmpty()) {
            ExtendedFloatingActionButton(
                onClick = onNewRun,
                icon = { Icon(Icons.Filled.Add, contentDescription = null) },
                text = { Text("New run") },
                containerColor = c.leaf,
                contentColor = c.onLeaf,
                shape = LockeShapes.slot,
                modifier = Modifier.align(Alignment.BottomEnd).navigationBarsPadding().padding(20.dp),
            )
        }
    }

    renaming?.let { run ->
        NameDialog("Rename run", run.name, "Rename", onDismiss = { renaming = null }) { name ->
            renaming = null
            app.rename(run.id, name)
        }
    }
    deleting?.let { run ->
        AlertDialog(
            onDismissRequest = { deleting = null },
            title = { Text("Delete ${run.name}?") },
            text = { Text("Every encounter, death and win in this run is deleted.") },
            confirmButton = { TextButton(onClick = { deleting = null; app.delete(run.id) }) { Text("Delete run", color = c.berry) } },
            dismissButton = { TextButton(onClick = { deleting = null }) { Text("Keep it") } },
        )
    }
}

/** A run as a short strip of its own route line: one node per logged encounter, newest last. */
@Composable
private fun RunRow(run: Run, isActive: Boolean, modifier: Modifier, onMenu: () -> Unit) {
    val c = Locke.colors
    val alive = run.encounters.values.count { it.isAvailable }
    val dead = run.encounters.values.count { it.status == EncounterStatus.DEAD }
    Column(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 5.dp)
            .clip(LockeShapes.panel)
            .background(if (isActive) c.surfaceRaised else c.surface)
            .then(modifier)
            .padding(start = 18.dp, end = 4.dp, top = 14.dp, bottom = 16.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(run.name, style = MaterialTheme.typography.titleLarge)
                val updated = DateFormat.getDateInstance(DateFormat.MEDIUM).format(Date(run.updatedAt))
                val attempt = if (run.attempts > 1) ", attempt ${run.attempts}" else ""
                Text("${run.ruleset.preset.label}$attempt. Played $updated", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
            IconButton(onClick = onMenu) { Icon(Icons.Filled.MoreVert, contentDescription = "Run options", tint = c.inkMuted) }
        }
        Row(Modifier.padding(top = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            run.encounters.values.sortedBy { it.updatedAt }.takeLast(14).forEach {
                StatusNode(it.status, it.isPlanned, size = 12.dp)
            }
            if (run.encounters.isEmpty()) StatusNode(null, planned = false, size = 12.dp)
        }
        Text(
            "$alive in play, $dead dead",
            style = MaterialTheme.typography.labelMedium,
            color = c.inkMuted,
            modifier = Modifier.padding(top = 6.dp),
        )
    }
}
