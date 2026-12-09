package com.twentygx.tgxlocke.ui.party

import com.twentygx.tgxlocke.domain.logic.NatureGrade
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.ui.components.BadNatureFlag

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.Party
import com.twentygx.tgxlocke.domain.logic.QuickLevel
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.ui.RunActions
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.route.RunHeader
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

private enum class PartyView { TEAM, BOX, GRAVEYARD }

/** A gravestone: round-shouldered top, square base. The shape is the label. */
private val Gravestone = RoundedCornerShape(topStart = 48.dp, topEnd = 48.dp, bottomStart = 6.dp, bottomEnd = 6.dp)

@Composable
fun PartyTab(state: RunState, vm: RunViewModel, padding: PaddingValues, actions: RunActions) {
    val run = state.run
    var view by rememberSaveable { mutableStateOf(PartyView.TEAM) }
    var swapFor by remember { mutableStateOf<String?>(null) }
    val team = Party.team(run)
    val box = Party.box(run)
    val graves = Party.graveyard(run)

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp)) {
        item(key = "header") { RunHeader(state, actions) }
        item(key = "tools") {
            Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = actions.openAnalysis, modifier = Modifier.weight(1f).heightIn(min = 48.dp), shape = LockeShapes.slot) {
                    Text("Team analysis", color = Locke.colors.ink, style = MaterialTheme.typography.labelLarge)
                }
                OutlinedButton(onClick = actions.openJournal, modifier = Modifier.weight(1f).heightIn(min = 48.dp), shape = LockeShapes.slot) {
                    Text("Journal", color = Locke.colors.ink, style = MaterialTheme.typography.labelLarge)
                }
            }
        }
        item(key = "tabs") {
            PillSegments(
                options = PartyView.entries,
                selected = view,
                label = {
                    when (it) {
                        PartyView.TEAM -> "Team ${team.size}/${Party.MAX}"
                        PartyView.BOX -> "Box ${box.size}"
                        PartyView.GRAVEYARD -> "Graveyard ${graves.size}"
                    }
                },
                onSelect = { view = it },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
            )
        }
        when (view) {
            PartyView.TEAM -> {
                items(team, key = { "t${it.slotKey}" }) { e ->
                    MemberRow(state, e, onClick = { actions.openPokemon(e.slotKey) }, onLevel = { by -> vm.level(e.slotKey, by) })
                }
                items(Party.MAX - team.size, key = { "open$it" }) {
                    OpenSlot(onClick = { view = PartyView.BOX }, hasBox = box.isNotEmpty())
                }
            }
            PartyView.BOX -> {
                if (box.isEmpty()) item { Empty("The box is empty. Pokémon you catch beyond six land here.") }
                items(box, key = { "b${it.slotKey}" }) { e ->
                    MemberRow(
                        state, e,
                        onClick = { actions.openPokemon(e.slotKey) },
                        trailing = {
                            IconButton(onClick = {
                                if (run.team.size >= Party.MAX) swapFor = e.slotKey
                                else vm.edit { r, _ -> Party.addToTeam(r, e.slotKey) }
                            }) { Icon(Icons.Filled.Add, contentDescription = "Add to team", tint = Locke.colors.leaf) }
                        },
                    )
                }
            }
            PartyView.GRAVEYARD -> {
                if (graves.isEmpty()) item { Empty("No one has fallen. Keep it that way.") }
                items(graves, key = { "g${it.slotKey}" }) { e -> GraveRow(state, e, onClick = { actions.openPokemon(e.slotKey) }) }
            }
        }
    }

    swapFor?.let { incoming ->
        val incomingName = run.encounter(incoming)?.let { name(state, it) }.orEmpty()
        AlertDialog(
            onDismissRequest = { swapFor = null },
            title = { Text("Swap $incomingName in for…") },
            text = {
                Column {
                    team.forEach { member ->
                        Row(
                            Modifier.fillMaxWidth().clip(LockeShapes.slot).clickable {
                                swapFor = null
                                vm.edit { r, _ -> Party.swap(r, member.slotKey, incoming) }
                            }.padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            DexToken(member.speciesId?.let(state.data::species), size = 32.dp)
                            Text(name(state, member), Modifier.padding(start = 12.dp), style = MaterialTheme.typography.titleSmall)
                        }
                    }
                }
            },
            confirmButton = {},
            dismissButton = { TextButton(onClick = { swapFor = null }) { Text("Cancel") } },
        )
    }
}

private fun name(state: RunState, e: Encounter): String =
    e.nickname.ifBlank { e.speciesId?.let(state.data::species)?.name ?: "?" }

@Composable
private fun MemberRow(
    state: RunState,
    e: Encounter,
    onClick: () -> Unit,
    onLevel: ((by: Int) -> Unit)? = null,
    trailing: (@Composable () -> Unit)? = null,
) {
    val c = Locke.colors
    val species = e.speciesId?.let(state.data::species)
    val check = LevelCaps.check(e.level, state.nextCap)
    val capLevel = state.nextCap?.level?.takeIf { state.run.ruleset.levelCaps != LevelCapScope.OFF }
    val step = if (onLevel != null) QuickLevel.step(state.run, state.data, e.slotKey) else null
    val hint = QuickLevel.hint(step, state.data)
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .clip(LockeShapes.slot)
            .background(c.surface)
            .clickable(onClickLabel = "Open details", onClick = onClick)
            .heightIn(min = 76.dp)
            .padding(start = 14.dp, end = if (onLevel != null) 10.dp else 14.dp, top = 10.dp, bottom = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        DexToken(species, size = 48.dp)
        Column(Modifier.weight(1f).padding(start = 14.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(name(state, e), style = MaterialTheme.typography.titleLarge)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                if (e.nickname.isNotBlank() && species != null) Text(species.name, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                species?.types?.forEach { TypeChip(it) }
            }
            Text(state.placeName(e.slotKey), style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
            val nature = Natures.byName(e.nature)
            if (species != null && nature != null && NatureGrades.forSpecies(state.data, species.id, nature)?.grade == NatureGrade.BAD) {
                BadNatureFlag(nature.name)
            }
            if (hint != null && step != null) {
                Text("$hint at ${step.to}", style = MaterialTheme.typography.labelMedium, color = c.leaf)
            }
        }
        Column(horizontalAlignment = Alignment.End) {
            Text("Lv", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
            LevelFigure(e.level, check, capLevel, state.run.ruleset.hardLevelCaps)
        }
        if (onLevel != null) {
            LevelUpButton(name(state, e), step, onLevel, Modifier.padding(start = 10.dp))
        }
        trailing?.invoke()
    }
}

@Composable
private fun OpenSlot(onClick: () -> Unit, hasBox: Boolean) {
    val c = Locke.colors
    Box(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .heightIn(min = 64.dp)
            .clip(LockeShapes.slot)
            .drawBehind {
                drawRoundRect(
                    color = c.line,
                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(16.dp.toPx()),
                    style = Stroke(width = 1.5.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(14f, 10f))),
                )
            }
            .clickable(enabled = hasBox, onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Text(if (hasBox) "Open slot: add from the box" else "Open slot", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
    }
}

@Composable
private fun GraveRow(state: RunState, e: Encounter, onClick: () -> Unit) {
    val c = Locke.colors
    val species = e.speciesId?.let(state.data::species)
    val death = e.death
    Column(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 32.dp, vertical = 8.dp)
            .clip(Gravestone)
            .background(c.surface)
            .border(1.dp, c.line, Gravestone)
            .clickable(onClick = onClick)
            .padding(horizontal = 20.dp, vertical = 22.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        DexToken(species, size = 36.dp, dimmed = true)
        Text(name(state, e), style = MaterialTheme.typography.headlineSmall, textAlign = TextAlign.Center)
        if (e.nickname.isNotBlank() && species != null) Text(species.name, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        val facts = listOfNotNull(
            "Met at ${state.placeName(e.slotKey)}",
            death?.level?.let { "fell at level $it" },
        ).joinToString(", ")
        Text(facts, style = MaterialTheme.typography.labelMedium, color = c.inkMuted, textAlign = TextAlign.Center)
        if (!death?.epitaph.isNullOrBlank()) {
            Text(death.epitaph, style = MaterialTheme.typography.bodyMedium, textAlign = TextAlign.Center, modifier = Modifier.padding(top = 6.dp))
        }
    }
}

@Composable
private fun Empty(text: String) {
    Text(text, style = MaterialTheme.typography.bodyMedium, color = Locke.colors.inkMuted, modifier = Modifier.padding(24.dp))
}
