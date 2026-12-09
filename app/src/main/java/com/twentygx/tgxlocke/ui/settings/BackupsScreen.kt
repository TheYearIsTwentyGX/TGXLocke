package com.twentygx.tgxlocke.ui.settings

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.clickable
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.data.store.BackupManager
import com.twentygx.tgxlocke.domain.logic.BackupInfo
import com.twentygx.tgxlocke.domain.logic.BackupPolicy
import com.twentygx.tgxlocke.domain.logic.BackupReason
import com.twentygx.tgxlocke.domain.logic.JournalTime
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import kotlinx.coroutines.launch

/** Local snapshots of every run, newest first, with restore. Reached from Settings. */
@Composable
fun BackupsScreen(backups: BackupManager, onBack: () -> Unit, onRestored: () -> Unit) {
    val list by backups.backups.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { backups.refresh() }
    BackupsContent(list, now = remember { System.currentTimeMillis() }, onBack = onBack, onBackUpNow = { backups.snapshot(BackupReason.MANUAL) }, onRestoreAll = {
        backups.restoreAll(it.id).also { ok -> if (ok) onRestored() }
    }, onRestoreRun = { info, runId -> backups.restoreRun(info.id, runId).also { ok -> if (ok) onRestored() } }, onDelete = { backups.delete(it.id) })
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BackupsContent(
    list: List<BackupInfo>,
    now: Long,
    onBack: () -> Unit,
    onBackUpNow: suspend () -> Unit,
    onRestoreAll: suspend (BackupInfo) -> Boolean,
    onRestoreRun: suspend (BackupInfo, String) -> Boolean,
    onDelete: suspend (BackupInfo) -> Unit,
) {
    val c = Locke.colors
    val scope = rememberCoroutineScope()
    var open by remember { mutableStateOf<BackupInfo?>(null) }
    var confirmAll by remember { mutableStateOf<BackupInfo?>(null) }
    var message by remember { mutableStateOf<String?>(null) }

    LazyColumn(Modifier.fillMaxSize().background(c.ground), contentPadding = PaddingValues(bottom = 32.dp)) {
        item { ScreenHeader("Backups", onBack = onBack) }
        item {
            Text(
                "TGXLocke saves a snapshot of all your runs on this phone while you play, and before you delete a run, import one or restore. " +
                    "The newest ${BackupPolicy.KEEP} are kept.",
                style = MaterialTheme.typography.bodyMedium,
                color = c.inkMuted,
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
            )
        }
        item {
            Button(
                onClick = { scope.launch { onBackUpNow(); message = "Backed up" } },
                modifier = Modifier.padding(16.dp).fillMaxWidth().heightIn(min = 56.dp),
                shape = LockeShapes.slot,
                colors = ButtonDefaults.buttonColors(containerColor = c.leaf, contentColor = c.onLeaf),
            ) { Text("Back up now", style = MaterialTheme.typography.labelLarge) }
        }
        message?.let { item { Text(it, color = c.leaf, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.padding(horizontal = 20.dp)) } }
        if (list.isEmpty()) {
            item {
                Text(
                    "No backups yet. The first one is taken once you have a run.",
                    style = MaterialTheme.typography.bodyLarge,
                    color = c.inkMuted,
                    modifier = Modifier.padding(20.dp),
                )
            }
        }
        items(list, key = { it.id }) { info ->
            Column(
                Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(LockeShapes.slot).background(c.surface)
                    .clickable { open = info }.padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(2.dp),
            ) {
                Text(JournalTime.stamp(info.createdAt, now), style = MaterialTheme.typography.titleMedium)
                Text(
                    if (info.runs.isEmpty()) "No runs" else info.runs.joinToString(", ") { it.name },
                    style = MaterialTheme.typography.bodyMedium,
                    maxLines = 2,
                )
                Text(info.reason.label, style = MaterialTheme.typography.labelMedium, color = if (info.reason == BackupReason.AUTO) c.inkMuted else c.leaf)
            }
        }
    }

    open?.let { info ->
        ModalBottomSheet(
            onDismissRequest = { open = null },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = c.surface,
            shape = LockeShapes.sheet,
        ) {
            Column(Modifier.padding(horizontal = 20.dp).navigationBarsPadding(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(JournalTime.stamp(info.createdAt, now), style = MaterialTheme.typography.headlineSmall)
                Text(info.reason.label, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                if (info.runs.isNotEmpty()) {
                    Text("Bring back one run", style = MaterialTheme.typography.titleMedium, color = c.leaf)
                    info.runs.forEach { r ->
                        Row(
                            Modifier.fillMaxWidth().heightIn(min = 56.dp).clip(LockeShapes.slot).background(c.surfaceRaised)
                                .clickable { scope.launch { if (onRestoreRun(info, r.id)) open = null } }.padding(horizontal = 14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text(r.name, style = MaterialTheme.typography.titleSmall)
                                Text(
                                    "Attempt ${r.attempts}, ${r.encounters} ${if (r.encounters == 1) "Pokémon" else "Pokémon"} logged",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = c.inkMuted,
                                )
                            }
                            Text("Restore", style = MaterialTheme.typography.labelLarge, color = c.leaf)
                        }
                    }
                    Text("The other runs stay as they are.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
                OutlinedButton(
                    onClick = { confirmAll = info; open = null },
                    modifier = Modifier.fillMaxWidth().heightIn(min = 52.dp),
                    shape = LockeShapes.slot,
                ) { Text("Restore all runs from this backup", color = c.ink, style = MaterialTheme.typography.labelLarge) }
                TextButton(onClick = { scope.launch { onDelete(info); open = null } }, modifier = Modifier.fillMaxWidth()) {
                    Text("Delete this backup", color = c.berry)
                }
                Spacer(Modifier.padding(bottom = 8.dp))
            }
        }
    }
    confirmAll?.let { info ->
        AlertDialog(
            onDismissRequest = { confirmAll = null },
            title = { Text("Restore everything?") },
            text = { Text("All your runs go back to how they were ${JournalTime.stamp(info.createdAt, now)}. What you have now is backed up first, so you can undo this from here.") },
            confirmButton = { TextButton(onClick = { val i = info; confirmAll = null; scope.launch { onRestoreAll(i) } }) { Text("Restore all", color = c.berry) } },
            dismissButton = { TextButton(onClick = { confirmAll = null }) { Text("Keep what I have") } },
        )
    }
}
