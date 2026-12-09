package com.twentygx.tgxlocke.ui.settings

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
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

    val openFile = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            scope.launch {
                val text = runCatching { RunFiles.read(context, uri) }.getOrElse {
                    importError = "Could not read that file."
                    return@launch
                }
                app.import(text)
                    .onSuccess { onImported(it.id) }
                    .onFailure { importError = it.message }
            }
        }
    }

    Column(Modifier.fillMaxSize().background(c.ground).verticalScroll(rememberScrollState())) {
        ScreenHeader("Settings", onBack = onBack)
        GroupHeading("Appearance")
        ChoiceRow("Theme", ThemeMode.entries, settings.theme, { it.label }, { app.setTheme(it) })
        GroupHeading("Runs")
        ActionRow("Import a run", onClick = { openFile.launch(arrayOf("application/json", "text/plain", "application/octet-stream")) }, detail = "From a file exported by TGXLocke.")
        importError?.let {
            Text(it, color = c.berry, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.padding(horizontal = 20.dp))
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
