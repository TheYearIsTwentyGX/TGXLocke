package com.twentygx.tgxlocke.ui.settings

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.material3.Button
import androidx.compose.ui.draw.clip
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.ui.AppViewModel
import com.twentygx.tgxlocke.ui.components.ActionRow
import com.twentygx.tgxlocke.ui.components.ChoiceRow
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.theme.Locke
import kotlinx.coroutines.launch

@Composable
fun AppSettingsScreen(app: AppViewModel, onBack: () -> Unit, onImported: (String) -> Unit, onBackups: () -> Unit = {}) {
    val c = Locke.colors
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val settings by app.settings.collectAsStateWithLifecycle()
    var importError by remember { mutableStateOf<String?>(null) }
    // A nuzlocke.app save that came in with gaps: what was left out, before opening the run.
    var importReport by remember { mutableStateOf<AppViewModel.Imported?>(null) }

    val openFile = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            scope.launch {
                val text = runCatching { RunFiles.read(context, uri) }.getOrElse {
                    importError = "Could not read that file."
                    return@launch
                }
                importError = null
                app.import(text)
                    .onSuccess { if (it.report.isEmpty()) onImported(it.run.id) else importReport = it }
                    .onFailure { importError = it.message }
            }
        }
    }

    Column(Modifier.fillMaxSize().background(c.ground).verticalScroll(rememberScrollState())) {
        ScreenHeader("Settings", onBack = onBack)
        GroupHeading("Appearance")
        ChoiceRow("Theme", ThemeMode.entries, settings.theme, { it.label }, { app.setTheme(it) })
        GroupHeading("Runs")
        ActionRow(
            "Import a run",
            // .nzsav has no registered type: most file pickers offer it as octet-stream.
            onClick = { openFile.launch(arrayOf("application/json", "text/plain", "application/octet-stream", "*/*")) },
            detail = "A TGXLocke export, or a nuzlocke.app save (.nzsav).",
        )
        importError?.let {
            Text(it, color = c.berry, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.padding(horizontal = 20.dp))
        }
        importReport?.let { imported ->
            ImportReport(imported, onOpen = { importReport = null; onImported(imported.run.id) })
        }
        GroupHeading("Safety")
        ActionRow("Backups", onClick = onBackups, detail = "Automatic snapshots of all your runs on this phone. Restore a run, or everything.")
        GroupHeading("Game data")
        Text(
            "LeafGreen data in this build is a small sample: Pallet Town to Cerulean City, plus Pokémon Tower, with the bosses along the way. The full game is on its way.",
            style = MaterialTheme.typography.bodyMedium,
            color = c.inkMuted,
            modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
        )
    }
}

/** What a nuzlocke.app import left out, one line each, then the way into the run. */
@Composable
private fun ImportReport(imported: AppViewModel.Imported, onOpen: () -> Unit) {
    val c = Locke.colors
    Column(
        Modifier
            .padding(horizontal = 16.dp, vertical = 8.dp)
            .fillMaxWidth()
            .clip(LockeShapes.slot)
            .background(c.surface)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text("Imported ${imported.run.name}", style = MaterialTheme.typography.titleMedium)
        Text(
            if (imported.report.size == 1) "One thing did not carry over:" else "${imported.report.size} things did not carry over:",
            style = MaterialTheme.typography.bodyMedium,
            color = c.inkMuted,
        )
        imported.report.forEach { Text(it, style = MaterialTheme.typography.bodySmall) }
        Button(onClick = onOpen, shape = LockeShapes.slot, modifier = Modifier.padding(top = 6.dp).fillMaxWidth().heightIn(min = 52.dp)) {
            Text("Open the run")
        }
    }
}
