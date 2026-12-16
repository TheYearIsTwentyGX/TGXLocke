package com.twentygx.tgxlocke.ui.settings

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.logic.WildTables
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.ActionRow
import com.twentygx.tgxlocke.ui.components.ChoiceRow
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.ToggleRow
import com.twentygx.tgxlocke.ui.runs.PlayerPicker
import com.twentygx.tgxlocke.ui.runs.RivalPathPicker
import com.twentygx.tgxlocke.ui.runs.StarterPicker
import com.twentygx.tgxlocke.ui.sheets.DiscardDialog
import com.twentygx.tgxlocke.ui.sheets.EndAttemptSheet
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

@Composable
fun RunSettingsScreen(vm: RunViewModel, onBack: () -> Unit, onDeleted: () -> Unit, onJournal: (attempts: Boolean) -> Unit = {}) {
    val c = Locke.colors
    val context = LocalContext.current
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    val run = s.run
    var name by remember(run.id) { mutableStateOf(run.name) }
    var confirmDelete by remember { mutableStateOf(false) }
    var endAttempt by remember { mutableStateOf(false) }
    // A typed-in name is a draft until Save name; leaving asks before it is lost.
    val nameDirty = name.trim() != run.name
    var askDiscard by remember { mutableStateOf(false) }
    val leave: () -> Unit = { if (nameDirty) { askDiscard = true } else { onBack() } }
    BackHandler(enabled = nameDirty) { askDiscard = true }
    val undoLabel by vm.undoLabel.collectAsStateWithLifecycle(initialValue = null)

    val saveFile = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri != null) {
            runCatching { RunFiles.write(context, uri, run, System.currentTimeMillis()) }
                .onSuccess { Toast.makeText(context, "Run saved", Toast.LENGTH_SHORT).show() }
                .onFailure { Toast.makeText(context, "Could not save the run: ${it.message}", Toast.LENGTH_LONG).show() }
        }
    }

    Column(Modifier.fillMaxSize().background(c.ground).verticalScroll(rememberScrollState())) {
        ScreenHeader("Run settings", onBack = leave, subtitle = run.name)

        OutlinedTextField(
            value = name,
            onValueChange = { name = it.take(26) },
            label = { Text("Run name") },
            singleLine = true,
            shape = LockeShapes.field,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp),
        )
        if (name.isNotBlank() && name != run.name) {
            TextButton(onClick = { vm.apply { r, now -> r.copy(name = name.trim(), updatedAt = now) } }, modifier = Modifier.padding(horizontal = 12.dp)) {
                Text("Save name", color = c.leaf)
            }
        }

        GroupHeading("Attempts")
        Row(Modifier.padding(horizontal = 20.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("${run.attempts}", style = MaterialTheme.typography.displayMedium)
            Text(if (run.attempts == 1) "attempt" else "attempts", style = MaterialTheme.typography.bodyLarge, color = c.inkMuted, modifier = Modifier.padding(start = 10.dp).weight(1f))
            OutlinedButton(onClick = { endAttempt = true }, shape = LockeShapes.slot) { Text("End attempt", color = c.ink) }
        }
        ActionRow("Attempt history", onClick = { onJournal(true) }, detail = "How far each attempt got, and what ended it.")
        ActionRow("Journal", onClick = { onJournal(false) }, detail = "Every catch, death, evolution and boss win, with when.")
        undoLabel?.let { label -> ActionRow("Undo last change", onClick = vm::undo, detail = label) }

        s.data.game.players.takeIf { it.isNotEmpty() }?.let { players ->
            GroupHeading("Player")
            PlayerPicker(
                players = players,
                selected = run.player ?: players.first().id,
                onSelect = { id -> vm.edit { r, now -> RunEdits.setPlayer(r, id, s.data, now) } },
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
            )
        }

        s.data.game.rivalPaths?.let { paths ->
            GroupHeading(paths.name)
            RivalPathPicker(
                paths = paths,
                selected = run.rivalPath ?: paths.options.first().id,
                onSelect = { id -> vm.edit { r, now -> RunEdits.setRivalPath(r, id, s.data, now) } },
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
            )
        }

        GroupHeading("Starter")
        if (s.data.game.rivalPaths == null) {
            Text(
                "Your starter decides which team your rival uses.",
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
                modifier = Modifier.padding(horizontal = 20.dp),
            )
        }
        StarterPicker(
            data = s.data,
            selected = run.encounter(RouteBuilder.STARTER_KEY)?.speciesId,
            onSelect = { id -> vm.edit { r, now -> RunEdits.setStarter(r, id, s.data, now) } },
            modifier = Modifier.padding(horizontal = 20.dp, vertical = 12.dp),
        )

        GroupHeading("Progress")
        Text(
            "What you have unlocks encounters on the route: rods, Surf, the Silph Scope.",
            style = MaterialTheme.typography.bodySmall,
            color = c.inkMuted,
            modifier = Modifier.padding(horizontal = 20.dp),
        )
        Gates.toggleable(s.data).forEach { req ->
            val met = Gates.satisfied(req, run, s.data)
            val marked = req.token in run.obtained
            ToggleRow(
                s.data.requirementLabel(req),
                met,
                { on -> vm.apply { r, now -> RunEdits.setObtained(r, req.token, on, now) } },
                // A gate met through badges or another flag can't be unticked here.
                detail = if (met && !marked) "Met through your badges and progress" else null,
            )
        }

        val grouped = s.data.locations.filter { it.hasSubAreas }
        if (grouped.isNotEmpty()) {
            GroupHeading("Floors and areas")
            grouped.forEach { loc ->
                ChoiceRow(
                    title = loc.name,
                    options = SubAreaMode.entries,
                    selected = run.subAreaMode(loc.id),
                    label = { it.label },
                    onSelect = { mode -> vm.apply { r, now -> RunEdits.setSubAreaMode(r, loc.id, mode, now) } },
                    detail = loc.areas.joinToString(", ") { it.name },
                )
            }
        }

        GroupHeading("Rules")
        RuleHints(s.data.game.ruleHints)
        RulesetEditor(
            run.ruleset,
            onChange = { rs -> vm.apply { r, now -> RunEdits.setRuleset(r, rs, now) } },
            offerRadarAndDualSlot = s.data.game.mechanics.hasOptInConditions,
            offerSosAndIslandScan = WildTables.hasOptInMethods(s.data),
            offerHideaways = WildTables.hasHideaways(s.data),
            offerMaxRaidDens = WildTables.hasRaidDens(s.data),
            offerTeraRaids = WildTables.hasTeraRaids(s.data),
        )

        if (s.data.game.freeOrder) {
            GroupHeading("Story order")
            if (StoryOrder.isCustom(run)) {
                ActionRow(
                    title = "Back to the recommended order",
                    detail = "Places and bosses go back to the order most players take. What you logged stays.",
                    onClick = { vm.edit { r, now -> Edit.Ok(StoryOrder.reset(r, now)) } },
                )
            } else {
                Text(
                    "You're on the recommended order. Move places and bosses from their menu on the route (long-press), or with Reorder on the Bosses tab.",
                    style = MaterialTheme.typography.bodySmall,
                    color = c.inkMuted,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
                )
            }
        }

        if (run.hiddenLocationIds.isNotEmpty()) {
            GroupHeading("Hidden places")
            ActionRow(
                title = "Show ${run.hiddenLocationIds.size} hidden ${if (run.hiddenLocationIds.size == 1) "place" else "places"}",
                detail = "They come back empty.",
                onClick = { vm.apply { r, now -> RunEdits.unhideAll(r, now) } },
            )
        }

        GroupHeading("Export")
        ActionRow("Save to a file", onClick = { saveFile.launch(RunCodec.fileName(run)) }, detail = "A JSON file you can import on any phone.")
        ActionRow("Share", onClick = { RunFiles.share(context, run, System.currentTimeMillis()) })

        GroupHeading("Danger zone")
        ActionRow("Delete this run", onClick = { confirmDelete = true }, danger = true, detail = "Everything logged in it is gone for good.")
        Spacer(Modifier.navigationBarsPadding().padding(bottom = 24.dp))
    }

    if (confirmDelete) {
        AlertDialog(
            onDismissRequest = { confirmDelete = false },
            title = { Text("Delete ${run.name}?") },
            text = { Text("Every encounter, death and win in this run is deleted. Export it first if you might want it back.") },
            confirmButton = { TextButton(onClick = { confirmDelete = false; onDeleted() }) { Text("Delete run", color = c.berry) } },
            dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("Keep it") } },
        )
    }
    if (endAttempt) EndAttemptSheet(s, vm, onDismiss = { endAttempt = false })
    if (askDiscard) {
        DiscardDialog(
            text = "The run keeps its name, ${run.name}.",
            title = "Discard the new name?",
            onKeep = { askDiscard = false },
            onDiscard = { askDiscard = false; onBack() },
        )
    }
}
