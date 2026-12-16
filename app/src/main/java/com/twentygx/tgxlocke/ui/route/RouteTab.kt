package com.twentygx.tgxlocke.ui.route

import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.GateSummary
import com.twentygx.tgxlocke.domain.logic.Gates
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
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
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.CapCheck
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.PlannedSlot
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RouteFilter
import com.twentygx.tgxlocke.domain.logic.RouteFilters
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.ui.RunActions
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.components.LockoutLine
import com.twentygx.tgxlocke.ui.components.PoolLockoutLine
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.CapCapsule
import com.twentygx.tgxlocke.ui.components.CapsuleEmphasis
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.StatusLabel
import com.twentygx.tgxlocke.ui.components.StatusNode
import com.twentygx.tgxlocke.ui.components.routeLine
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import java.util.UUID

private val LineX = 28.dp
private val NodeColumn = 56.dp

/**
 * The route line: the run's places in progression order, threaded on one line like a
 * transit map. Each stop's node shows its encounter state; boss stops are capsules
 * carrying the level cap. The line is drawn in leaf green up to the furthest stop the
 * player has dealt with, so progress reads at a glance.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun RouteTab(state: RunState, vm: RunViewModel, padding: PaddingValues, actions: RunActions) {
    val run = state.run
    var filter by rememberSaveable { mutableStateOf(RouteFilter.ALL) }
    var bossGroup by rememberSaveable { mutableStateOf<BossGroup?>(null) }
    var query by rememberSaveable { mutableStateOf("") }
    var searching by rememberSaveable { mutableStateOf(false) }
    var menuFor by remember { mutableStateOf<String?>(null) }
    val refNav = com.twentygx.tgxlocke.ui.reference.LocalReferenceNav.current
    var renaming by remember { mutableStateOf<RouteEntry.Place?>(null) }
    var inserting by remember { mutableStateOf<RouteEntry.Place?>(null) }
    var hiding by remember { mutableStateOf<RouteEntry.Place?>(null) }
    val stamped by vm.stamped.collectAsStateWithLifecycle()

    val entries = RouteFilters.apply(state.route, run, state.data, filter, bossGroup, query)
    val showTravel = filter == RouteFilter.ALL && query.isBlank()
    val furthest = state.route.indexOfLast { e ->
        when (e) {
            is RouteEntry.Place -> e.slots.any { run.encounter(it.key)?.status != null }
            is RouteEntry.BossStop -> e.boss.id in run.victories
        }
    }
    val routeIndex = state.route.withIndex().associate { (i, e) -> e.id to i }
    // In a game whose story is free, places and bosses move up and down the line from their menus.
    val visibleKeys = entries.map(StoryOrder::keyOf)
    fun step(key: String, up: Boolean) = vm.edit { r, now -> StoryOrder.step(r, state.data, visibleKeys, key, up, now) }

    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp),
    ) {
        item(key = "header") { RunHeader(state, actions) }
        stickyHeader(key = "filters") {
            Column(Modifier.fillMaxWidth().background(Locke.colors.ground).padding(vertical = 8.dp)) {
                Row(
                    Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconButton(onClick = { searching = !searching; if (!searching) query = "" }) {
                        Icon(if (searching) Icons.Filled.Close else Icons.Filled.Search, contentDescription = if (searching) "Close search" else "Search")
                    }
                    RouteFilter.entries.forEach { f ->
                        FilterPill(f.label, filter == f, onClick = { filter = f; if (f != RouteFilter.BOSSES) bossGroup = null })
                    }
                }
                AnimatedVisibility(filter == RouteFilter.BOSSES) {
                    val groups = state.data.bosses.map { it.group }.distinct()
                    Row(
                        Modifier.horizontalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, top = 8.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        FilterPill("Every group", bossGroup == null, onClick = { bossGroup = null })
                        groups.forEach { g -> FilterPill(g.labelIn(state.data.game), bossGroup == g, onClick = { bossGroup = g }) }
                    }
                }
                AnimatedVisibility(searching) {
                    OutlinedTextField(
                        value = query,
                        onValueChange = { query = it },
                        placeholder = { Text("Place, boss, Pokémon, nickname or status") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = 8.dp),
                        shape = LockeShapes.field,
                    )
                }
            }
        }
        if (entries.isEmpty()) {
            item(key = "empty") {
                Text(
                    if (query.isNotBlank()) "Nothing on the route matches \"$query\"." else "Nothing here. Try another filter.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = Locke.colors.inkMuted,
                    modifier = Modifier.padding(24.dp),
                )
            }
        }
        items(entries, key = { it.id }) { entry ->
            val at = routeIndex[entry.id] ?: 0
            val isFirst = entries.firstOrNull() === entry
            val isLast = entries.lastOrNull() === entry
            val travelledAbove = showTravel && at <= furthest && at > 0
            val travelledBelow = showTravel && at < furthest
            when (entry) {
                is RouteEntry.Place -> Box {
                    PlaceBlock(
                        place = entry,
                        state = state,
                        lineTop = !isFirst,
                        lineBottom = !isLast,
                        travelledAbove = travelledAbove,
                        travelledBelow = travelledBelow,
                        stampedKey = stamped,
                        onStamped = vm::stampConsumed,
                        onOpen = actions.openSlot,
                        onMenu = { menuFor = entry.id },
                    )
                    DropdownMenu(expanded = menuFor == entry.id, onDismissRequest = { menuFor = null }) {
                        entry.locationId?.let { id ->
                            DropdownMenuItem(text = { Text("Encounter table") }, onClick = { menuFor = null; refNav.openLocation(id) })
                        }
                        DropdownMenuItem(text = { Text("Rename") }, onClick = { menuFor = null; renaming = entry })
                        DropdownMenuItem(text = { Text("Add a place after this") }, onClick = { menuFor = null; inserting = entry })
                        StoryOrder.keyOf(entry)?.takeIf { StoryOrder.canMove(state.data, it) }?.let { key ->
                            DropdownMenuItem(text = { Text("Move up") }, onClick = { menuFor = null; step(key, up = true) })
                            DropdownMenuItem(text = { Text("Move down") }, onClick = { menuFor = null; step(key, up = false) })
                        }
                        DropdownMenuItem(
                            text = { Text(if (entry.isCustom) "Delete place" else "Hide place") },
                            onClick = { menuFor = null; hiding = entry },
                        )
                    }
                }
                is RouteEntry.BossStop -> Box {
                    val key = StoryOrder.keyOf(entry)!!
                    val movable = StoryOrder.canMove(state.data, key)
                    BossStopRow(
                        entry = entry,
                        state = state,
                        lineTop = !isFirst,
                        lineBottom = !isLast,
                        travelledAbove = travelledAbove,
                        travelledBelow = travelledBelow,
                        onOpen = { actions.openBoss(entry.boss.id) },
                        onMenu = if (movable) ({ menuFor = entry.id }) else null,
                    )
                    DropdownMenu(expanded = menuFor == entry.id, onDismissRequest = { menuFor = null }) {
                        DropdownMenuItem(text = { Text("Move up") }, onClick = { menuFor = null; step(key, up = true) })
                        DropdownMenuItem(text = { Text("Move down") }, onClick = { menuFor = null; step(key, up = false) })
                    }
                }
            }
        }
    }

    renaming?.let { place ->
        NameDialog(
            title = "Rename ${place.name}",
            initial = place.name,
            confirm = "Rename",
            onDismiss = { renaming = null },
            onConfirm = { name ->
                renaming = null
                vm.apply { r, now -> RunEdits.renameLocation(r, place.id, name, now) }
            },
        )
    }
    inserting?.let { place ->
        NameDialog(
            title = "Add a place after ${place.name}",
            initial = "",
            confirm = "Add place",
            onDismiss = { inserting = null },
            onConfirm = { name ->
                inserting = null
                vm.apply { r, now -> RunEdits.insertLocationAfter(r, place.id, name, "custom-" + UUID.randomUUID(), now) }
            },
        )
    }
    hiding?.let { place ->
        AlertDialog(
            onDismissRequest = { hiding = null },
            title = { Text(if (place.isCustom) "Delete ${place.name}?" else "Hide ${place.name}?") },
            text = {
                Text(
                    if (place.isCustom) "The place and anything logged there are removed from this run."
                    else "Anything logged there is cleared. Hidden places come back from Run settings.",
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    hiding = null
                    vm.apply { r, now -> RunEdits.hidePlace(r, place, now) }
                }) { Text(if (place.isCustom) "Delete place" else "Hide place", color = Locke.colors.berry) }
            },
            dismissButton = { TextButton(onClick = { hiding = null }) { Text("Keep it") } },
        )
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun PlaceBlock(
    place: RouteEntry.Place,
    state: RunState,
    lineTop: Boolean,
    lineBottom: Boolean,
    travelledAbove: Boolean,
    travelledBelow: Boolean,
    stampedKey: String?,
    onStamped: () -> Unit,
    onOpen: (String) -> Unit,
    onMenu: () -> Unit,
) {
    val c = Locke.colors
    val haptics = LocalHapticFeedback.current
    Column {
        place.slots.forEachIndexed { i, slot ->
            val first = i == 0
            val last = i == place.slots.lastIndex
            SlotRow(
                place = place,
                slot = slot,
                state = state,
                isTitleRow = first,
                modifier = Modifier
                    .routeLine(
                        color = c.line,
                        travelledColor = c.leaf,
                        x = LineX,
                        top = !first || lineTop,
                        bottom = !last || lineBottom,
                        topTravelled = if (first) travelledAbove else travelledBelow,
                        bottomTravelled = travelledBelow,
                    )
                    .combinedClickable(
                        onClickLabel = "Log encounter",
                        onLongClickLabel = "Place options",
                        onLongClick = {
                            haptics.performHapticFeedback(HapticFeedbackType.LongPress)
                            onMenu()
                        },
                        onClick = { onOpen(slot.key) },
                    ),
                stamp = stampedKey == slot.key,
                onStamped = onStamped,
            )
        }
    }
}

@Composable
private fun SlotRow(
    place: RouteEntry.Place,
    slot: PlannedSlot,
    state: RunState,
    isTitleRow: Boolean,
    modifier: Modifier,
    stamp: Boolean,
    onStamped: () -> Unit,
) {
    val c = Locke.colors
    val run = state.run
    val encounter = run.encounter(slot.key)
    val species = encounter?.speciesId?.let(state.data::species)
    val greyed = encounter?.status?.available == false
    val waysIn = GateSummary.waysIn(slot.candidates, run, state.data)
    val allBlocked = waysIn.isNotEmpty()

    Row(
        modifier
            .fillMaxWidth()
            .heightIn(min = if (isTitleRow) 68.dp else 52.dp)
            .padding(end = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.width(NodeColumn), contentAlignment = Alignment.Center) {
            StatusNode(
                status = encounter?.status,
                planned = encounter?.isPlanned == true,
                size = if (isTitleRow) 22.dp else 14.dp,
                stamp = stamp,
                onStamped = onStamped,
            )
        }
        Column(Modifier.weight(1f).padding(vertical = 8.dp).alpha(if (greyed) 0.6f else 1f)) {
            if (isTitleRow) {
                Text(place.name, style = MaterialTheme.typography.titleMedium, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                val prefix = slot.label?.let { "$it: " }.orEmpty()
                val body = when {
                    species != null && encounter.nickname.isNotBlank() -> "${encounter.nickname}, ${species.name}"
                    species != null -> species.name
                    allBlocked -> "Needs ${GateSummary.label(waysIn, state.data)}"
                    else -> "Tap to log"
                }
                Text(
                    prefix + body,
                    style = if (isTitleRow) MaterialTheme.typography.bodyMedium else MaterialTheme.typography.labelLarge,
                    color = if (species != null) c.ink else c.inkMuted,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f, fill = false),
                )
                if (species != null) {
                    Spacer(Modifier.width(8.dp))
                    StatusLabel(encounter.status, encounter.isPlanned)
                }
            }
            // Lockout: what a catch here would cost places further on (open slots only).
            if (encounter?.status == null) {
                EncounterLockout.warning(slot, state.lockout, state.data, state::slotName)?.let {
                    when {
                        it.poolOnly -> PoolLockoutLine(it.text, Modifier.padding(top = 2.dp))
                        // A place many rows could empty says so once; here, a short marker that opens to the full sentence.
                        it.short != null -> {
                            var open by rememberSaveable(slot.key) { mutableStateOf(false) }
                            LockoutLine(
                                if (open) it.text else it.short,
                                Modifier.padding(top = 4.dp).clickable(onClickLabel = if (open) "Show less" else "Show why") { open = !open },
                            )
                        }
                        else -> LockoutLine(it.text, Modifier.padding(top = 4.dp))
                    }
                }
                val crowded = EncounterLockout.crowdedNote(slot, state.lockout, state.data)
                if (crowded != null) {
                    LockoutLine(crowded, Modifier.padding(top = 4.dp))
                } else {
                    EncounterLockout.lastFamilyNote(slot, state.lockout, state.data)?.let {
                        Text(it, style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
                    }
                }
            }
            if (species != null && run.ruleset.nicknameClause && encounter.nickname.isBlank() && encounter.isAvailable) {
                Text("Needs a nickname", style = MaterialTheme.typography.labelSmall, color = c.goldInk)
            }
            if (encounter?.isAvailable == true && encounter.level != null && run.ruleset.levelCaps != LevelCapScope.OFF) {
                val check = LevelCaps.check(encounter.level, state.nextCap)
                if (check == CapCheck.OVER) {
                    Text("Over the level cap", style = MaterialTheme.typography.labelSmall, color = if (run.ruleset.hardLevelCaps) c.berry else c.goldInk)
                }
            }
        }
        if (species != null) {
            DexToken(species, size = if (isTitleRow) 40.dp else 32.dp, dimmed = greyed)
        }
        if (isTitleRow && place.locationId != null) {
            val refNav = com.twentygx.tgxlocke.ui.reference.LocalReferenceNav.current
            IconButton(onClick = { refNav.openLocation(place.locationId) }) {
                Icon(Icons.Filled.Info, contentDescription = "Encounter table for ${place.name}", tint = c.inkMuted.copy(alpha = 0.55f))
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun BossStopRow(
    entry: RouteEntry.BossStop,
    state: RunState,
    lineTop: Boolean,
    lineBottom: Boolean,
    travelledAbove: Boolean,
    travelledBelow: Boolean,
    onOpen: () -> Unit,
    /** Long-press: the boss's menu (moving it, in a game whose story is free); null for none. */
    onMenu: (() -> Unit)? = null,
) {
    val c = Locke.colors
    val boss = entry.boss
    val beaten = boss.id in state.run.victories
    val isNext = state.nextCap?.boss?.id == boss.id
    Row(
        Modifier
            .fillMaxWidth()
            .background(c.surface)
            .routeLine(c.line, c.leaf, LineX, lineTop, lineBottom, travelledAbove, travelledBelow)
            .combinedClickable(onClickLabel = "Open boss", onClick = onOpen, onLongClickLabel = onMenu?.let { "Move" }, onLongClick = onMenu)
            .heightIn(min = 64.dp)
            .padding(end = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.width(NodeColumn), contentAlignment = Alignment.Center) {
            CapCapsule(
                level = boss.levelCap(state.run),
                emphasis = when {
                    beaten -> CapsuleEmphasis.BEATEN
                    isNext -> CapsuleEmphasis.NEXT
                    else -> CapsuleEmphasis.UPCOMING
                },
            )
        }
        Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
            Text(boss.name, style = MaterialTheme.typography.titleMedium)
            Text(
                state.data.bossSubtitle(boss),
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
            )
        }
        if (beaten) Icon(Icons.Filled.Check, contentDescription = "Beaten", tint = c.leaf)
    }
}

@Composable
fun NameDialog(title: String, initial: String, confirm: String, onDismiss: () -> Unit, onConfirm: (String) -> Unit) {
    var text by rememberSaveable { mutableStateOf(initial) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = {
            OutlinedTextField(value = text, onValueChange = { text = it.take(40) }, singleLine = true, label = { Text("Name") })
        },
        confirmButton = { TextButton(enabled = text.isNotBlank(), onClick = { onConfirm(text) }) { Text(confirm) } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
