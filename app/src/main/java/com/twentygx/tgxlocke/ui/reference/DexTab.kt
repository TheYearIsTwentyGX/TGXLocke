package com.twentygx.tgxlocke.ui.reference

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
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
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.HowToGet
import com.twentygx.tgxlocke.domain.logic.ItemFilter
import com.twentygx.tgxlocke.domain.logic.ItemGroup
import com.twentygx.tgxlocke.domain.logic.ItemReference
import com.twentygx.tgxlocke.domain.logic.PlacedItem
import com.twentygx.tgxlocke.domain.logic.Pokedex
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Item
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

enum class DexPane(val label: String) { POKEMON("Pokémon"), ITEMS("TMs and items") }

/** The run's Dex tab: a Pokédex browser and the TM, HM and key item checklist. */
@Composable
fun DexTab(state: RunState, vm: RunViewModel, padding: PaddingValues) {
    DexContent(
        state = state,
        padding = padding,
        onSetObtained = { token, got -> vm.apply { r, now -> RunEdits.setObtained(r, token, got, now) } },
    )
}

@Composable
fun DexContent(
    state: RunState,
    padding: PaddingValues,
    onSetObtained: (token: String, got: Boolean) -> Unit,
    initialPane: DexPane = DexPane.POKEMON,
    initialItemFilter: ItemFilter = ItemFilter.TMS,
    initialOpen: Set<String> = emptySet(),
) {
    var pane by rememberSaveable { mutableStateOf(initialPane) }
    Column(Modifier.fillMaxSize()) {
        Text(
            "Reference",
            Modifier.statusBarsPadding().padding(start = 20.dp, end = 20.dp, top = 16.dp),
            style = MaterialTheme.typography.headlineMedium,
        )
        PillSegments(
            DexPane.entries, pane, { it.label }, { pane = it },
            Modifier.padding(horizontal = 16.dp, vertical = 12.dp).fillMaxWidth(),
        )
        when (pane) {
            DexPane.POKEMON -> PokedexPane(state, padding)
            DexPane.ITEMS -> ItemsPane(state, padding, onSetObtained, initialItemFilter, initialOpen)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun PokedexPane(state: RunState, padding: PaddingValues) {
    val c = Locke.colors
    val data = state.data
    val nav = LocalReferenceNav.current
    var query by rememberSaveable { mutableStateOf("") }
    var type by rememberSaveable { mutableStateOf<PokemonType?>(null) }
    var availableOnly by rememberSaveable { mutableStateOf(false) }
    val results = remember(data, query, type, availableOnly) { Pokedex.search(data, query, type, availableOnly) }
    val how = remember(data) { HowToGet.index(data) }
    val owned = remember(state.run, data) {
        state.run.encounters.values.filter { it.isAvailable }.mapNotNull { it.speciesId }.toSet()
    }

    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(
            value = query,
            onValueChange = { query = it },
            placeholder = { Text("Search by name or number") },
            singleLine = true,
            shape = LockeShapes.field,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
        )
        Row(
            Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            FilterPill("In ${data.game.name}", availableOnly, onClick = { availableOnly = !availableOnly })
            FilterPill("Any type", type == null, onClick = { type = null })
            PokemonType.entries.forEach { t -> FilterPill(t.label, type == t, onClick = { type = if (type == t) null else t }) }
        }
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp)) {
            if (results.isEmpty()) {
                item {
                    Text(
                        "No Pokémon match. Clear the search or the type filter.",
                        Modifier.padding(24.dp),
                        style = MaterialTheme.typography.bodyMedium,
                        color = c.inkMuted,
                    )
                }
            }
            items(results, key = { it.id }) { s ->
                val available = s.obtainable
                Row(
                    Modifier.rowClick { nav.species(s.id) }.padding(horizontal = 16.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    DexToken(s, size = 44.dp, dimmed = !available)
                    Column(Modifier.weight(1f).padding(start = 12.dp).alpha(if (available) 1f else 0.6f)) {
                        Text(s.name, style = MaterialTheme.typography.titleMedium)
                        Text(
                            if (available) how[s.id] ?: "Evolve or breed" else "Not in ${data.game.name}",
                            style = MaterialTheme.typography.bodySmall,
                            color = c.inkMuted,
                        )
                    }
                    if (s.id in owned) Text("In your run", Modifier.padding(end = 10.dp), style = MaterialTheme.typography.labelMedium, color = c.leaf)
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { s.types.forEach { TypeChip(it) } }
                }
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun ItemsPane(
    state: RunState,
    padding: PaddingValues,
    onSetObtained: (String, Boolean) -> Unit,
    initialFilter: ItemFilter,
    initialOpen: Set<String> = emptySet(),
) {
    val c = Locke.colors
    val data = state.data
    val run = state.run
    var filter by rememberSaveable { mutableStateOf(initialFilter) }
    var open by rememberSaveable { mutableStateOf(initialOpen) }
    var hideFinished by rememberSaveable { mutableStateOf(false) }
    val groups = remember(data, filter) { ItemReference.byLocation(data, filter) }
    val machines = remember(data) { ItemReference.machines(data).associateBy { it.itemId } }
    val isMachines = filter == ItemFilter.TMS || filter == ItemFilter.HMS
    // Hidden items carry no got-it mark, so there is nothing to finish there.
    val checkable = filter != ItemFilter.HIDDEN
    val shown = if (checkable && hideFinished) ItemReference.unfinished(run, groups) else groups
    val listState = remember(filter) { LazyListState() }

    Column(Modifier.fillMaxSize()) {
        Row(
            Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) { ItemFilter.entries.forEach { f -> FilterPill(f.label, filter == f, onClick = { filter = f }) } }
        LazyColumn(Modifier.fillMaxSize(), state = listState, contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp)) {
            item(key = "intro") {
                Column(Modifier.padding(horizontal = 20.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(intro(filter, run, groups), style = MaterialTheme.typography.bodyMedium, color = c.inkMuted)
                    if (checkable) FilterPill("Hide finished places", hideFinished, onClick = { hideFinished = !hideFinished })
                }
                if (isMachines) MoveColumnHeads(Modifier.padding(horizontal = 16.dp), lead = 60.dp, trailing = 48.dp)
            }
            if (shown.isEmpty()) {
                item(key = "empty") {
                    Text(
                        if (groups.isEmpty()) "No hidden items in the data."
                        else "You have everything on this list. Turn off Hide finished places to see it again.",
                        Modifier.padding(horizontal = 20.dp, vertical = 16.dp),
                        style = MaterialTheme.typography.bodyMedium,
                        color = c.inkMuted,
                    )
                }
            }
            shown.forEach { group ->
                stickyHeader(key = "header-${group.key}") {
                    PlaceHeader(group.title, if (checkable) ItemReference.gotIn(run, group) else null, group.entries.size)
                }
                itemsIndexed(group.entries, key = { _, e -> e.key(group) }) { i, entry ->
                    val key = entry.key(group)
                    val expanded = key in open
                    val toggle = { open = if (expanded) open - key else open + key }
                    Column(Modifier.panelRow(first = i == 0, last = i == group.entries.lastIndex)) {
                        val machine = machines[entry.itemId]
                        when {
                            filter == ItemFilter.HIDDEN -> HiddenItemRow(data, group, entry)
                            isMachines && machine != null -> Column(Modifier.clickable(onClick = toggle)) {
                                MoveRow(
                                    machine.moveId, data,
                                    lead = machine.label,
                                    leadWidth = 60.dp,
                                    note = entry.sources.joinToString("\n") { ItemReference.sourceLine(data, it) },
                                    trailing = {
                                        GotMark(ItemReference.has(run, entry.itemId), "${machine.label}, got it", { onSetObtained(ItemReference.token(entry.itemId), it) })
                                    },
                                )
                                if (expanded) SourceList(state, machine.sources, null)
                            }
                            else -> data.item(entry.itemId)?.let { item ->
                                Column(Modifier.clickable(onClick = toggle)) {
                                    KeyItemRow(state, item, entry, onSetObtained)
                                    if (expanded) KeyItemSources(state, item)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

private fun intro(filter: ItemFilter, run: Run, groups: List<ItemGroup>): String {
    val ids = groups.flatMap { g -> g.entries.map { it.itemId } }.distinct()
    val got = ids.count { ItemReference.has(run, it) }
    return when (filter) {
        ItemFilter.TMS, ItemFilter.HMS ->
            "$got of ${ids.size} ${if (filter == ItemFilter.HMS) "HMs" else "TMs"} collected in this run. Tap a row for every way to get it."
        ItemFilter.ENCOUNTER_KEYS ->
            "Rods, the Silph Scope, the Poké Flute and passes open wild Pokémon. Mark what you have and the route unlocks them."
        ItemFilter.KEY_ITEMS -> "Every key item in the game. Mark what you have."
        ItemFilter.HIDDEN -> "Hidden items need the Itemfinder. Only the places in the current game data show."
    }
}

/** A location's sticky heading. [got] is null where nothing can be marked. */
@Composable
private fun PlaceHeader(title: String, got: Int?, total: Int) {
    val c = Locke.colors
    Row(
        Modifier.fillMaxWidth().background(c.ground).padding(start = 20.dp, end = 20.dp, top = 16.dp, bottom = 6.dp)
            .semantics(mergeDescendants = true) { heading() },
        verticalAlignment = Alignment.Bottom,
    ) {
        Text(title, Modifier.weight(1f), style = MaterialTheme.typography.titleMedium, color = c.leaf)
        Text(
            when {
                got == null -> if (total == 1) "1 item" else "$total items"
                got == total -> if (total == 1) "Got it" else "All $total got"
                else -> "$got of $total got"
            },
            style = MaterialTheme.typography.labelMedium,
            color = if (got == total) c.leaf else c.inkMuted,
        )
    }
}

/** One row of a panel that is built lazily: only the ends of a group are rounded. */
@Composable
private fun Modifier.panelRow(first: Boolean, last: Boolean): Modifier {
    val r = 16.dp
    val shape = RoundedCornerShape(
        topStart = if (first) r else 0.dp,
        topEnd = if (first) r else 0.dp,
        bottomStart = if (last) r else 0.dp,
        bottomEnd = if (last) r else 0.dp,
    )
    return padding(horizontal = 16.dp).fillMaxWidth().clip(shape).background(Locke.colors.surface)
}

@Composable
private fun HiddenItemRow(data: GameData, group: ItemGroup, entry: PlacedItem) {
    val c = Locke.colors
    val nav = LocalReferenceNav.current
    val count = entry.sources.sumOf { it.quantity ?: 1 }
    val areas = entry.sources.mapNotNull { ItemReference.areaLabel(data, it) }.distinct()
    Row(
        Modifier.rowClick { group.locationId?.let(nav.openLocation) }.padding(horizontal = 16.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(data.itemName(entry.itemId) + if (count > 1) " x$count" else "", Modifier.weight(1f), style = MaterialTheme.typography.titleSmall)
        if (areas.isNotEmpty()) {
            Text(areas.joinToString(", "), Modifier.padding(start = 12.dp), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        }
    }
}

@Composable
private fun KeyItemRow(state: RunState, item: Item, entry: PlacedItem, onSetObtained: (String, Boolean) -> Unit) {
    val c = Locke.colors
    Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 4.dp, top = 6.dp, bottom = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(item.name, style = MaterialTheme.typography.titleSmall)
            entry.sources.forEach {
                Text(ItemReference.sourceLine(state.data, it), style = MaterialTheme.typography.bodySmall, color = c.ink)
            }
            Text(item.unlocks ?: item.description.orEmpty(), style = MaterialTheme.typography.bodySmall, color = c.inkMuted, maxLines = 3)
        }
        GotMark(ItemReference.has(state.run, item.id), "${item.name}, got it", { onSetObtained(ItemReference.token(item.id), it) })
    }
}

@Composable
private fun KeyItemSources(state: RunState, item: Item) {
    val places = ItemReference.placementsOf(state.data, item.id)
    SourceList(state, places, if (places.isEmpty()) "No placement in the data yet." else null)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SourceList(state: RunState, places: List<ItemLocation>, empty: String?) {
    val c = Locke.colors
    val data = state.data
    val nav = LocalReferenceNav.current
    Column(Modifier.fillMaxWidth().background(Locke.colors.surfaceRaised.copy(alpha = if (c.isDark) 0.5f else 0.7f)).padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (empty != null) Text(empty, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        places.forEach { p ->
            val missing = Gates.missing(p.requires, state.run, data)
            Column(Modifier.fillMaxWidth().clickable(enabled = p.locationId != null) { p.locationId?.let(nav.openLocation) }) {
                Text(
                    p.locationId?.let(data::locationName) ?: "Anywhere",
                    style = MaterialTheme.typography.titleSmall,
                )
                Text(sourceText(data, p), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                if (p.method == ItemMethod.PICKUP) {
                    Text("A party Pokémon with Pickup finds it after battles.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
                if (p.requires.isNotEmpty()) {
                    FlowRow(Modifier.padding(top = 4.dp), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        p.requires.forEach { GateChip(gateText(data, it), gateState(it, missing)) }
                    }
                }
            }
        }
    }
}
