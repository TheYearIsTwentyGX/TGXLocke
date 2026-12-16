package com.twentygx.tgxlocke.ui.sheets

import com.twentygx.tgxlocke.ui.components.color
import com.twentygx.tgxlocke.ui.components.NatureGradeMark
import com.twentygx.tgxlocke.ui.components.NatureGradeChip
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.logic.SpeciesNatureGrade
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.Learnsets
import com.twentygx.tgxlocke.ui.reference.LocalReferenceNav
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Info
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.Candidate
import com.twentygx.tgxlocke.domain.logic.DupesClause
import com.twentygx.tgxlocke.domain.logic.Drafts
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.MoveSuggestions
import com.twentygx.tgxlocke.domain.logic.Evolutions
import com.twentygx.tgxlocke.domain.logic.Party
import com.twentygx.tgxlocke.domain.logic.PlannedSlot
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SlotKind
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.Gender
import com.twentygx.tgxlocke.domain.model.GenderRule
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.LockoutLine
import com.twentygx.tgxlocke.ui.components.SafeMark
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.StatusLabel
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

private enum class SheetMode { PICK, DETAILS }

/**
 * Logging and editing one encounter slot. An empty slot opens on the species picker,
 * whose status buttons log and close in one tap; a filled slot opens on its details.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun EncounterSheet(state: RunState, vm: RunViewModel, slotKey: String, onDismiss: () -> Unit, onMarkDead: () -> Unit) {
    val c = Locke.colors
    val place = state.placesByKey[slotKey]
    val slot = place?.slots?.firstOrNull { it.key == slotKey }
    val encounter = state.run.encounter(slotKey)
    var mode by rememberSaveable { mutableStateOf(if (encounter?.speciesId == null) SheetMode.PICK else SheetMode.DETAILS) }

    // The details draft lives here, above both modes, so the sheet knows when closing would lose it.
    // It is kept as (what it started from, what the player made of it) and carried onto each newer
    // saved state, so a status tap or an evolution while editing never wipes the typed-in details.
    val saved = encounter ?: Encounter(slotKey)
    var edit by remember { mutableStateOf(saved to saved) }
    val draft = Drafts.rebase(edit.second, edit.first, saved)
    val dirty = saved.speciesId != null && Drafts.isDirty(draft, saved)
    val name = saved.nickname.ifBlank { saved.speciesId?.let(state.data::species)?.name ?: "this Pokémon" }

    GuardedSheet(
        onDismiss = onDismiss,
        dirty = dirty,
        discardText = "Your changes to $name haven't been saved.",
    ) {
        val sub = when (slot?.kind) {
            SlotKind.MAIN, null -> if (slot == null) null else "First encounter"
            SlotKind.CUSTOM -> "Custom place: search for any species"
            else -> slot.label
        }
        // An empty slot has no draft: its picker's status buttons are the save.
        if (saved.speciesId != null) {
            SheetHeader(
                title = state.placeName(slotKey),
                subtitle = sub,
                dirty = dirty,
                actionEnabled = dirty,
                onDiscard = onDismiss,
                onAction = {
                    vm.edit { r, now -> EncounterEdits.update(r, slotKey, now) { current -> Drafts.applyDetails(current, draft) } }
                    onDismiss()
                },
            )
        } else {
            Column(Modifier.padding(horizontal = 20.dp)) {
                Text(state.placeName(slotKey), style = MaterialTheme.typography.headlineSmall)
                if (sub != null) Text(sub, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
        }
        when (mode) {
            SheetMode.PICK -> PickContent(state, vm, slotKey, slot, encounter, onLogged = onDismiss)
            SheetMode.DETAILS -> DetailsContent(
                state = state,
                vm = vm,
                slotKey = slotKey,
                encounter = saved,
                draft = draft,
                onDraft = { edit = saved to it },
                onChangeSpecies = { mode = SheetMode.PICK },
                onDone = onDismiss,
                onMarkDead = onMarkDead,
            )
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun PickContent(
    state: RunState,
    vm: RunViewModel,
    slotKey: String,
    slot: PlannedSlot?,
    encounter: Encounter?,
    onLogged: () -> Unit,
) {
    val c = Locke.colors
    val run = state.run
    val haptics = LocalHapticFeedback.current
    val refNav = LocalReferenceNav.current
    var query by rememberSaveable { mutableStateOf("") }
    var selected by rememberSaveable { mutableStateOf(encounter?.speciesId) }

    val candidates = if (slot != null && run.ruleset.encounterSuggestions) EncounterOptions.candidates(slot, run, state.data) else emptyList()
    // Every gate this slot's species sit behind, met or not, so the player can tick them off here.
    val gates = slot?.candidates.orEmpty().flatMap { it.requires }.distinct()
    val searchResults: List<Species> = if (query.isBlank()) emptyList() else state.data.species.filter {
        it.name.contains(query.trim(), ignoreCase = true) || it.dex.toString() == query.trim()
    }.let { list ->
        if (run.ruleset.dupes == DupesMode.HIDE) list.filterNot { DupesClause.isDupe(it.id, run, state.data, slotKey) } else list
    }
    val showSearchList = query.isNotBlank() || candidates.isEmpty()

    Column(Modifier.fillMaxWidth()) {
        if (gates.isNotEmpty()) {
            FlowRow(
                Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                gates.forEach { req ->
                    val have = Gates.satisfied(req, run, state.data)
                    val label = state.data.requirementLabel(req)
                    FilterPill(
                        text = if (have) "Have $label" else "Need $label",
                        selected = have,
                        onClick = { vm.apply { r, now -> RunEdits.setObtained(r, req.token, !have, now) } },
                    )
                }
            }
        }
        OutlinedTextField(
            value = query,
            onValueChange = { query = it },
            placeholder = { Text(if (candidates.isEmpty()) "Search every species" else "Not listed? Search every species") },
            singleLine = true,
            shape = LockeShapes.field,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 8.dp).textFieldTap(),
        )
        LazyColumn(Modifier.weight(1f, fill = false).heightIn(max = 420.dp)) {
            if (showSearchList) {
                items(searchResults, key = { "s${it.id}" }) { sp ->
                    SpeciesRow(
                        species = sp,
                        detail = sp.types.joinToString(", ") { it.label },
                        isDupe = DupesClause.isDupe(sp.id, run, state.data, slotKey),
                        blocked = false,
                        selected = selected == sp.id,
                        onClick = { selected = sp.id },
                        onInfo = { refNav.openSpecies(sp.id, null) },
                    )
                }
                if (query.isBlank() && candidates.isEmpty()) {
                    item {
                        Text(
                            if (slot != null && !run.ruleset.encounterSuggestions) "Encounter suggestions are off for this run. Search for what you found."
                            else "Search for what you found.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = c.inkMuted,
                            modifier = Modifier.padding(20.dp),
                        )
                    }
                }
            } else {
                // Lockout marks: costly catches say what they cost; when any do, the rest say "Safe".
                val anyCostly = encounter?.status == null && candidates.any { !it.isDupe && state.lockout.cost(slotKey, it.species.id, state.data) != null }
                items(candidates, key = { "c${it.species.id}" }) { cand ->
                    val cost = if (anyCostly && !cand.isDupe) state.lockout.cost(slotKey, cand.species.id, state.data) else null
                    SpeciesRow(
                        species = cand.species,
                        detail = candidateDetail(cand, state),
                        lockout = when {
                            cost != null -> EncounterLockout.speciesWarning(cost, state::slotName)
                            anyCostly && !cand.isDupe -> ""
                            else -> null
                        },
                        lockoutPoolOnly = cost?.poolOnly == true,
                        isDupe = cand.isDupe,
                        blocked = cand.missing.isNotEmpty(),
                        selected = selected == cand.species.id,
                        onClick = { selected = cand.species.id },
                        onInfo = { refNav.openSpecies(cand.species.id, null) },
                    )
                }
            }
        }

        // The status bar: one tap logs the encounter and closes the sheet.
        val sel = selected
        AnimatedVisibility(sel != null, enter = expandVertically() + fadeIn()) {
            val primary = when (slot?.kind) {
                SlotKind.STARTER -> EncounterStatus.RECEIVED
                SlotKind.SPECIAL -> when (slot.candidates.firstOrNull()?.special?.type) {
                    SpecialType.TRADE -> EncounterStatus.TRADED
                    SpecialType.STATIC, SpecialType.BUG_CONTEST, null -> EncounterStatus.CAPTURED
                    else -> EncounterStatus.RECEIVED
                }
                else -> EncounterStatus.CAPTURED
            }
            val metLevel = candidates.firstOrNull { it.species.id == sel }?.minLevel
            fun log(status: EncounterStatus?) {
                val id = sel ?: return
                haptics.performHapticFeedback(HapticFeedbackType.Confirm)
                vm.edit(stampKey = slotKey) { r, now -> EncounterEdits.log(r, slotKey, id, status, now, metLevel) }
                onLogged()
            }
            Column(
                Modifier
                    .fillMaxWidth()
                    .background(c.surfaceRaised)
                    .navigationBarsPadding()
                    .padding(horizontal = 20.dp, vertical = 12.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = { log(primary) },
                        modifier = Modifier.weight(1f).heightIn(min = 56.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = c.status(primary).takeIf { primary != EncounterStatus.CAPTURED } ?: c.leaf, contentColor = c.surfaceRaised),
                        shape = LockeShapes.slot,
                    ) { Text(primary.label, style = MaterialTheme.typography.labelLarge) }
                    OutlinedButton(
                        onClick = { log(EncounterStatus.MISSED) },
                        modifier = Modifier.heightIn(min = 56.dp),
                        shape = LockeShapes.slot,
                        border = BorderStroke(1.5.dp, c.line),
                    ) { Text("Missed", style = MaterialTheme.typography.labelLarge, color = c.ink) }
                }
                FlowRow(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    listOf(EncounterStatus.CAPTURED, EncounterStatus.RECEIVED, EncounterStatus.TRADED, EncounterStatus.SHINY)
                        .filter { it != primary }
                        .forEach { s -> TextButton(onClick = { log(s) }) { Text(s.label, color = c.ink) } }
                    TextButton(onClick = { log(null) }) { Text("Plan it", color = c.inkMuted) }
                }
            }
        }
        if (sel == null) Spacer(Modifier.navigationBarsPadding().padding(bottom = 12.dp))
    }
}

private fun candidateDetail(cand: Candidate, state: RunState): String {
    val wild = cand.options.filter { it.table != null }.groupBy { it.table!! }.toSortedMap(
        compareBy<com.twentygx.tgxlocke.domain.model.EncounterTable>({ it.method.sortOrder }, { com.twentygx.tgxlocke.domain.model.EncounterConditions.sortKey(it.conditions) }),
    ).map { (table, list) ->
        val rate = list.sumOf { it.rate ?: 0 }
        val odds = cand.oddsAfterDupes[table]
        buildString {
            append(table.label(state.data.game::nameOf)).append(" $rate%")
            if (odds != null && odds != rate) append(" ($odds% now)")
            append(", ").append(levels(list.mapNotNull { it.minLevel }.minOrNull(), list.mapNotNull { it.maxLevel }.maxOrNull()))
        }
    }
    val specials = cand.options.mapNotNull { it.special }.distinct().map { s ->
        buildString {
            append(s.name)
            val p = s.pool.firstOrNull { it.speciesId == cand.species.id }
            if (p != null) append(" ${p.rate}%, ").append(levels(p.minLevel, p.maxLevel))
            else s.level?.let { append(", Lv $it") }
            s.requestedSpecies?.let { want -> append(". Wants ").append(state.data.species(want)?.name ?: want) }
        }
    }
    val needs = if (cand.missing.isNotEmpty()) "\nNeeds ${cand.missing.joinToString(" and ") { state.data.requirementLabel(it) }}" else ""
    return (wild + specials).joinToString("; ") + needs
}

private fun levels(min: Int?, max: Int?): String = when {
    min == null -> "level varies"
    max == null || min == max -> "Lv $min"
    else -> "Lv $min–$max"
}

@Composable
private fun SpeciesRow(
    species: Species,
    detail: String,
    isDupe: Boolean,
    blocked: Boolean,
    selected: Boolean,
    onClick: () -> Unit,
    onInfo: (() -> Unit)? = null,
    /** Null: no lockout mark. Empty: safe. Otherwise what the catch costs. */
    lockout: String? = null,
    lockoutPoolOnly: Boolean = false,
) {
    val c = Locke.colors
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 12.dp, vertical = 2.dp)
            .clip(LockeShapes.slot)
            .then(if (selected) Modifier.border(2.dp, c.leaf, LockeShapes.slot).background(c.leafSoft) else Modifier)
            .selectable(selected, role = Role.RadioButton, onClick = onClick)
            .heightIn(min = 60.dp)
            .padding(horizontal = 8.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        DexToken(species, size = 40.dp, dimmed = isDupe || blocked)
        Column(Modifier.weight(1f).padding(start = 12.dp).alpha(if (isDupe || blocked) 0.6f else 1f)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(species.name, style = MaterialTheme.typography.titleMedium)
                if (isDupe) {
                    Spacer(Modifier.width(8.dp))
                    Text("Dupe", style = MaterialTheme.typography.labelMedium, color = c.berry)
                }
                if (lockout == "") {
                    Spacer(Modifier.width(8.dp))
                    SafeMark()
                    Spacer(Modifier.width(4.dp))
                    Text("Safe", style = MaterialTheme.typography.labelMedium, color = c.leaf)
                }
            }
            Text(detail, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            if (!lockout.isNullOrEmpty()) {
                LockoutLine(lockout, Modifier.padding(top = 2.dp), maxLines = 2, hollow = lockoutPoolOnly)
            }
        }
        if (onInfo != null) {
            IconButton(onClick = onInfo) { Icon(Icons.Filled.Info, contentDescription = "Open ${species.name} in the Dex", tint = c.inkMuted) }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DetailsContent(
    state: RunState,
    vm: RunViewModel,
    slotKey: String,
    encounter: Encounter,
    draft: Encounter,
    onDraft: (Encounter) -> Unit,
    onChangeSpecies: () -> Unit,
    onDone: () -> Unit,
    onMarkDead: () -> Unit,
) {
    val c = Locke.colors
    val run = state.run
    val species = encounter.speciesId?.let(state.data::species)
    var evolving by remember { mutableStateOf(false) }
    var confirmClear by remember { mutableStateOf(false) }
    val refNav = LocalReferenceNav.current
    val locked = run.ruleset.permadeath && encounter.status == EncounterStatus.DEAD
    val onTeam = slotKey in run.team

    LazyColumn(Modifier.fillMaxWidth().heightIn(max = 640.dp)) {
        item {
            Row(Modifier.padding(horizontal = 20.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                DexToken(species, size = 56.dp, dimmed = encounter.status?.available == false)
                Column(Modifier.weight(1f).padding(start = 14.dp)) {
                    Text(species?.name ?: "No Pokémon yet", style = MaterialTheme.typography.titleLarge)
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        species?.types?.forEach { TypeChip(it) }
                        StatusLabel(encounter.status, encounter.isPlanned, Modifier.padding(start = 2.dp, top = 2.dp))
                    }
                    val next = if (species != null && encounter.level != null) Learnsets.nextLevelUp(state.data, species.id, encounter.level) else null
                    if (next != null) {
                        Text(
                            "Next move: ${state.data.move(next.moveId)?.name ?: next.moveId} at Lv ${next.level}",
                            style = MaterialTheme.typography.labelMedium,
                            color = c.leaf,
                        )
                    }
                }
                Column(horizontalAlignment = Alignment.End) {
                    if (species != null) TextButton(onClick = { refNav.openSpecies(species.id, slotKey) }) { Text("Dex entry", color = c.leaf) }
                    if (!locked) TextButton(onClick = onChangeSpecies) { Text("Change", color = c.leaf) }
                }
            }
        }
        if (encounter.status == EncounterStatus.DEAD && encounter.death != null) {
            item {
                Column(
                    Modifier.padding(horizontal = 20.dp, vertical = 4.dp).fillMaxWidth().clip(LockeShapes.slot)
                        .background(c.berry.copy(alpha = 0.12f)).padding(14.dp),
                ) {
                    Text("In the graveyard", style = MaterialTheme.typography.labelLarge, color = c.berry)
                    Text(encounter.death.epitaph, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }
        if (!locked && encounter.speciesId != null) {
            item {
                Text("Status", style = MaterialTheme.typography.labelLarge, color = c.inkMuted, modifier = Modifier.padding(start = 20.dp, top = 12.dp))
                FlowRow(
                    Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    FilterPill("Planned", encounter.status == null, onClick = {
                        vm.edit(stampKey = slotKey) { r, now -> EncounterEdits.setStatus(r, slotKey, null, now) }
                    })
                    listOf(
                        EncounterStatus.CAPTURED, EncounterStatus.RECEIVED, EncounterStatus.TRADED,
                        EncounterStatus.SHINY, EncounterStatus.MISSED, EncounterStatus.TRASH,
                    ).forEach { s ->
                        FilterPill(s.label, encounter.status == s, onClick = {
                            vm.edit(stampKey = slotKey) { r, now -> EncounterEdits.setStatus(r, slotKey, s, now) }
                        })
                    }
                }
            }
        }
        if (encounter.isAvailable) {
            item {
                FlowRow(
                    Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    OutlinedButton(onClick = {
                        if (onTeam) vm.apply { r, _ -> Party.removeFromTeam(r, slotKey) }
                        else vm.edit { r, _ -> Party.addToTeam(r, slotKey) }
                    }, shape = LockeShapes.slot) { Text(if (onTeam) "Move to box" else "Add to team", color = c.ink) }
                    if (species != null && species.evolutions.isNotEmpty()) {
                        OutlinedButton(onClick = { evolving = true }, shape = LockeShapes.slot) { Text("Evolve", color = c.ink) }
                    }
                    Button(
                        onClick = onMarkDead,
                        shape = LockeShapes.slot,
                        colors = ButtonDefaults.buttonColors(containerColor = c.berry, contentColor = c.onBerry),
                    ) { Text("Mark as dead") }
                }
            }
        }
        if (encounter.speciesId != null) {
            item { DetailFields(state, species, draft, onChange = onDraft) }
        }
        if (!locked) {
            item {
                TextButton(
                    onClick = { confirmClear = true },
                    modifier = Modifier.padding(horizontal = 12.dp).navigationBarsPadding(),
                ) { Text("Clear this encounter", color = c.berry) }
            }
        } else {
            item { Spacer(Modifier.navigationBarsPadding().padding(bottom = 16.dp)) }
        }
    }

    if (evolving && species != null) {
        val options = Evolutions.options(species.id, run, state.data)
        AlertDialog(
            onDismissRequest = { evolving = false },
            title = { Text("Evolve ${encounter.nickname.ifBlank { species.name }}") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    options.forEach { opt ->
                        Row(
                            Modifier.fillMaxWidth().clip(LockeShapes.slot).clickable {
                                evolving = false
                                vm.edit(stampKey = slotKey) { r, now -> EncounterEdits.evolve(r, slotKey, opt.species.id, now) }
                            }.padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            DexToken(opt.species, size = 36.dp)
                            Column(Modifier.padding(start = 12.dp)) {
                                Text(opt.species.name, style = MaterialTheme.typography.titleMedium)
                                Text(opt.method, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                                if (opt.blockedByNationalDex) {
                                    Text(
                                        "Needs the National Dex in ${state.data.game.name}",
                                        style = MaterialTheme.typography.labelMedium,
                                        color = c.goldInk,
                                    )
                                }
                            }
                        }
                    }
                }
            },
            confirmButton = {},
            dismissButton = { TextButton(onClick = { evolving = false }) { Text("Cancel") } },
        )
    }
    if (confirmClear) {
        AlertDialog(
            onDismissRequest = { confirmClear = false },
            title = { Text("Clear this encounter?") },
            text = { Text("The Pokémon and its details are removed from ${state.placeName(slotKey)}.") },
            confirmButton = {
                TextButton(onClick = {
                    confirmClear = false
                    vm.edit { r, now -> EncounterEdits.clear(r, slotKey, now) }
                    onDone()
                }) { Text("Clear encounter", color = c.berry) }
            },
            dismissButton = { TextButton(onClick = { confirmClear = false }) { Text("Keep it") } },
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DetailFields(state: RunState, species: Species?, draft: Encounter, onChange: (Encounter) -> Unit) {
    val c = Locke.colors
    val nicknameRequired = state.run.ruleset.nicknameClause
    Column(Modifier.padding(horizontal = 20.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        OutlinedTextField(
            value = draft.nickname,
            onValueChange = { onChange(draft.copy(nickname = it.take(12))) },
            label = { Text(if (nicknameRequired) "Nickname (your rules ask for one)" else "Nickname") },
            singleLine = true,
            shape = LockeShapes.field,
            modifier = Modifier.fillMaxWidth().textFieldTap(),
        )
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            NumberField("Level", draft.level, { onChange(draft.copy(level = it)) }, Modifier.weight(1f))
            NumberField("Met at level", draft.metLevel, { onChange(draft.copy(metLevel = it)) }, Modifier.weight(1f))
        }
        val genders = when (species?.gender) {
            GenderRule.MALE_ONLY -> listOf(Gender.MALE)
            GenderRule.FEMALE_ONLY -> listOf(Gender.FEMALE)
            GenderRule.GENDERLESS -> listOf(Gender.GENDERLESS)
            else -> listOf(Gender.MALE, Gender.FEMALE)
        }
        // Only the traits this game has (its Mechanics): no natures or abilities before Gen 3, no genders or items in Gen 1.
        val m = state.data.game.mechanics
        if (m.genders && genders.size > 1) {
            PillSegments(
                options = listOf<Gender?>(null) + genders,
                selected = draft.gender,
                label = { g -> when (g) { null -> "Gender?"; Gender.MALE -> "♂ Male"; Gender.FEMALE -> "♀ Female"; Gender.GENDERLESS -> "None" } },
                onSelect = { onChange(draft.copy(gender = it)) },
                modifier = Modifier.fillMaxWidth(),
            )
        }
        val abilities = species?.allAbilities.orEmpty().takeIf { m.abilities }.orEmpty()
        if (abilities.size > 1) {
            PillSegments(
                options = abilities,
                selected = draft.ability ?: "",
                label = { state.data.abilityName(it) + if (it == species?.hiddenAbility) " (hidden)" else "" },
                onSelect = { onChange(draft.copy(ability = it)) },
                modifier = Modifier.fillMaxWidth(),
            )
        } else if (abilities.size == 1) {
            Text("Ability: ${state.data.abilityName(abilities.first())}", style = MaterialTheme.typography.bodyMedium, color = c.inkMuted)
        }
        if (m.natures) NaturePicker(state.data, species?.id, draft.nature) { onChange(draft.copy(nature = it)) }
        if (m.heldItems) {
            OutlinedTextField(
                value = draft.heldItem,
                onValueChange = { onChange(draft.copy(heldItem = it.take(24))) },
                label = { Text("Held item") },
                singleLine = true,
                shape = LockeShapes.field,
                modifier = Modifier.fillMaxWidth().textFieldTap(),
            )
        }
        Text("Moves", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
        val level = draft.level ?: draft.metLevel
        val suggestions = remember(species?.id, level) { species?.let { MoveSuggestions.of(state.data, it.id, level) }.orEmpty() }
        repeat(4) { i ->
            MoveField(
                state.data,
                index = i,
                moveId = draft.moves.getOrNull(i).orEmpty(),
                suggestions = suggestions,
                level = level,
                onChange = { id ->
                    val list = draft.moves.toMutableList()
                    while (list.size <= i) list += ""
                    list[i] = id
                    onChange(draft.copy(moves = list.dropLastWhile { it.isBlank() }))
                },
            )
        }
    }
}

@Composable
private fun NumberField(label: String, value: Int?, onChange: (Int?) -> Unit, modifier: Modifier = Modifier) {
    OutlinedTextField(
        value = value?.toString().orEmpty(),
        onValueChange = { t -> onChange(t.filter(Char::isDigit).take(3).toIntOrNull()?.coerceIn(1, 100)) },
        label = { Text(label) },
        singleLine = true,
        shape = LockeShapes.field,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        modifier = modifier.textFieldTap(),
    )
}

@Composable
private fun NaturePicker(data: GameData, speciesId: String?, value: String?, onChange: (String?) -> Unit) {
    val c = Locke.colors
    var open by remember { mutableStateOf(false) }
    val focus = LocalFocusManager.current
    // Graded against the line's final form(s), best first; ungraded and alphabetical without a species.
    val ranked = remember(data, speciesId) { speciesId?.let { NatureGrades.ranked(data, it) }.orEmpty() }
    val nature = Natures.byName(value)
    val selected = ranked.firstOrNull { it.nature == nature }
    Box {
        Row(
            Modifier
                .fillMaxWidth()
                .clip(LockeShapes.field)
                .border(1.dp, c.inkMuted, LockeShapes.field)
                // The sheet drops focus on a tap; a screen reader's click isn't one.
                .clickable(role = Role.DropdownList) { focus.clearFocus(); open = true }
                .heightIn(min = 56.dp)
                .padding(start = 16.dp, end = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                if (nature == null) "Nature" else nature.name + "  " + nature.effect,
                Modifier.weight(1f),
                style = MaterialTheme.typography.bodyLarge,
                color = if (nature == null) c.inkMuted else c.ink,
            )
            if (selected != null && !nature!!.neutral) NatureGradeChip(selected.grade)
        }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }, modifier = Modifier.heightIn(max = 420.dp)) {
            DropdownMenuItem(text = { Text("Not set", color = c.inkMuted) }, onClick = { open = false; onChange(null) })
            val rows = ranked.ifEmpty { Natures.all.map { SpeciesNatureGrade(it, emptyList()) } }
            rows.forEach { g ->
                val n = g.nature
                DropdownMenuItem(
                    text = {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.width(132.dp)) {
                                Text(n.name, style = MaterialTheme.typography.bodyLarge, color = c.ink)
                                Text(n.effect, style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
                            }
                            if (g.branches.isNotEmpty()) {
                                NatureGradeMark(g.grade, size = 12.dp)
                                Text(
                                    g.grade.label + if (g.branched) " as ${g.best.against.name}" else "",
                                    Modifier.padding(start = 6.dp),
                                    style = MaterialTheme.typography.labelMedium,
                                    color = g.grade.color(),
                                )
                            }
                        }
                    },
                    onClick = { open = false; onChange(n.id) },
                )
            }
        }
    }
}
