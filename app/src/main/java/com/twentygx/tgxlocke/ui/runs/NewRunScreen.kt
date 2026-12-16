package com.twentygx.tgxlocke.ui.runs

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.WildTables
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.PlayerCharacter
import com.twentygx.tgxlocke.domain.model.RivalPaths
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.RulesetPreset
import com.twentygx.tgxlocke.ui.AppViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.settings.RuleHints
import com.twentygx.tgxlocke.ui.settings.RulesetEditor
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import kotlinx.coroutines.launch

@Composable
fun NewRunScreen(app: AppViewModel, onBack: () -> Unit, onCreated: (String) -> Unit) {
    val c = Locke.colors
    val scope = rememberCoroutineScope()
    val catalog = app.games
    var starter by rememberSaveable { mutableStateOf<String?>(null) }
    var player by rememberSaveable { mutableStateOf<String?>(null) }
    var rivalPath by rememberSaveable { mutableStateOf<String?>(null) }
    var gameId by rememberSaveable { mutableStateOf(app.defaultGameId()) }
    var data by remember { mutableStateOf<GameData?>(null) }
    LaunchedEffect(gameId) {
        data = null
        data = app.gameData(GameId(gameId))
        if (starter != null && starter !in data!!.starters) starter = null
        if (data!!.game.players.none { it.id == player }) player = data!!.game.players.firstOrNull()?.id
        val paths = data!!.game.rivalPaths?.options.orEmpty()
        if (paths.none { it.id == rivalPath }) rivalPath = paths.firstOrNull()?.id
    }
    val gameName = catalog.firstOrNull { it.id.value == gameId }?.name.orEmpty()
    var name by rememberSaveable { mutableStateOf("") }
    var ruleset by remember { mutableStateOf(Ruleset.Nuzlocke) }
    var showRules by rememberSaveable { mutableStateOf(false) }
    var creating by remember { mutableStateOf(false) }

    Column(Modifier.fillMaxSize().background(c.ground)) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
            ScreenHeader("New run", onBack = onBack)
            OutlinedTextField(
                value = name,
                onValueChange = { name = it.take(26) },
                label = { Text("Run name") },
                placeholder = { Text("$gameName Nuzlocke") },
                singleLine = true,
                shape = LockeShapes.field,
                modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp),
            )
            GroupHeading("Game")
            GamePicker(catalog, gameId, { gameId = it.id.value }, Modifier.padding(horizontal = 20.dp, vertical = 8.dp))
            Text(
                "Each run keeps to its game: its own encounters, trainers and items.",
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 6.dp),
            )
            data?.takeIf { it.game.players.isNotEmpty() }?.let { d ->
                GroupHeading("Player")
                PlayerPicker(d.game.players, player ?: d.game.players.first().id, { player = it }, Modifier.padding(horizontal = 20.dp, vertical = 4.dp))
            }
            GroupHeading("Starter")
            data?.let { d ->
                StarterPicker(d, starter, { starter = it }, Modifier.padding(horizontal = 20.dp, vertical = 8.dp))
            }
            data?.game?.rivalPaths?.let { paths ->
                GroupHeading(paths.name)
                RivalPathPicker(paths, rivalPath ?: paths.options.first().id, { rivalPath = it }, Modifier.padding(horizontal = 20.dp, vertical = 4.dp))
            }
            GroupHeading("Rules")
            PillSegments(
                options = RulesetPreset.entries,
                selected = ruleset.preset,
                label = { if (it == RulesetPreset.HARDCORE) "Hardcore" else it.label },
                onSelect = { ruleset = Ruleset.forPreset(it, ruleset) },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 4.dp),
            )
            Text(
                "You can change any rule later in Run settings.",
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
            )
            RuleHints(data?.game?.ruleHints.orEmpty())
            TextButton(onClick = { showRules = !showRules }, modifier = Modifier.padding(horizontal = 8.dp)) {
                Text(if (showRules) "Hide the rules" else "Adjust the rules", color = c.leaf)
            }
            AnimatedVisibility(showRules) {
                RulesetEditor(ruleset, onChange = { ruleset = it }, offerRadarAndDualSlot = data?.game?.mechanics?.hasOptInConditions == true,
                    offerSosAndIslandScan = data?.let(WildTables::hasOptInMethods) == true,
                    offerHideaways = data?.let(WildTables::hasHideaways) == true,
                    offerMaxRaidDens = data?.let(WildTables::hasRaidDens) == true,
                    offerTeraRaids = data?.let(WildTables::hasTeraRaids) == true)
            }
        }
        Button(
            onClick = {
                creating = true
                scope.launch {
                    val id = app.create(name, GameId(gameId), ruleset, starter, player, rivalPath)
                    onCreated(id)
                }
            },
            enabled = !creating && data?.game?.id?.value == gameId,
            modifier = Modifier.fillMaxWidth().navigationBarsPadding().imePadding().padding(16.dp).heightIn(min = 56.dp),
            shape = LockeShapes.slot,
            colors = ButtonDefaults.buttonColors(containerColor = c.leaf, contentColor = c.onLeaf),
        ) { Text("Start run", style = MaterialTheme.typography.labelLarge) }
    }
}

/** The game's player characters as segments; the choice sets which rival the run faces. */
@Composable
fun PlayerPicker(players: List<PlayerCharacter>, selected: String, onSelect: (String) -> Unit, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        PillSegments(
            options = players.map { it.id },
            selected = selected,
            label = { id -> players.first { it.id == id }.name },
            onSelect = onSelect,
            modifier = Modifier.fillMaxWidth(),
        )
        Text("Who you play decides who your rival is.", style = MaterialTheme.typography.bodySmall, color = Locke.colors.inkMuted)
    }
}

/**
 * A game's rival paths as segments (Yellow: Jolteon, Flareon, Vaporeon), with what leads to the
 * picked one. Early battles decide it in the game, so the run can change it once they're fought.
 */
@Composable
fun RivalPathPicker(paths: RivalPaths, selected: String, onSelect: (String) -> Unit, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        PillSegments(
            options = paths.options.map { it.id },
            selected = selected,
            label = { id -> paths.options.first { it.id == id }.name },
            onSelect = onSelect,
            modifier = Modifier.fillMaxWidth(),
        )
        val picked = paths.options.firstOrNull { it.id == selected }
        Text(
            listOfNotNull(paths.description.ifEmpty { null }, picked?.description?.ifEmpty { null }).joinToString(" "),
            style = MaterialTheme.typography.bodySmall,
            color = Locke.colors.inkMuted,
        )
    }
}

/** The three starters as big tokens; the choice also sets which rival teams the run sees. */
@Composable
fun StarterPicker(data: GameData, selected: String?, onSelect: (String) -> Unit, modifier: Modifier = Modifier) {
    val c = Locke.colors
    // Three to a row: a game's trio, or one region's trio per row when a hack offers many (Inclement has 21).
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        data.starters.chunked(3).forEach { row ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                row.forEach { starter ->
                    val species = data.species(starter)
                    val isSelected = selected == starter
                    Column(
                        Modifier
                            .weight(1f)
                            .clip(LockeShapes.slot)
                            .background(if (isSelected) c.leafSoft else c.surface)
                            .then(if (isSelected) Modifier.border(2.dp, c.leaf, LockeShapes.slot) else Modifier)
                            .selectable(isSelected, role = Role.RadioButton) { onSelect(starter) }
                            .padding(vertical = 14.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        Box { DexToken(species, size = 52.dp) }
                        Text(species?.name ?: "?", style = MaterialTheme.typography.titleSmall, maxLines = 1)
                        Text(species?.types?.first()?.label.orEmpty(), style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
                    }
                }
                repeat(3 - row.size) { Box(Modifier.weight(1f)) }
            }
        }
    }
}
