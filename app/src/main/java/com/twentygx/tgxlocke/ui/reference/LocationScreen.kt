package com.twentygx.tgxlocke.ui.reference

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.AreaTable
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.ItemReference
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.MethodTable
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.ApproximateMark
import com.twentygx.tgxlocke.ui.components.DataNote
import com.twentygx.tgxlocke.ui.components.DataNotes
import com.twentygx.tgxlocke.ui.components.CapCapsule
import com.twentygx.tgxlocke.ui.components.CapsuleEmphasis
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.theme.ArchivoCondensed
import com.twentygx.tgxlocke.ui.theme.Locke

@Composable
fun LocationScreen(vm: RunViewModel, locationId: String, onBack: () -> Unit) {
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    LocationContent(
        state = s,
        locationId = locationId,
        onBack = onBack,
        onSetObtained = { token, got -> vm.apply { r, now -> RunEdits.setObtained(r, token, got, now) } },
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun LocationContent(
    state: RunState,
    locationId: String,
    onBack: () -> Unit,
    onSetObtained: (token: String, got: Boolean) -> Unit,
) {
    val c = Locke.colors
    val data = state.data
    val run = state.run
    val location = data.location(locationId)
    if (location == null) {
        Column(Modifier.fillMaxSize().background(c.ground)) {
            ScreenHeader(title = "Unknown place", onBack = onBack)
            Text("This place is not in the game data.", Modifier.padding(20.dp), style = MaterialTheme.typography.bodyMedium, color = c.inkMuted)
        }
        return
    }
    val nav = LocalReferenceNav.current
    val tables = remember(state.run, location) { LocationReference.tables(location, run, data) }
    val specials = remember(data, location) { LocationReference.specials(location, data) }
    val items = remember(data, location) { LocationReference.items(location, data) }
    val bosses = remember(data, location) { LocationReference.bosses(location, data) }
    val trainers = remember(data, location) { LocationReference.trainers(location, data) }
    val missingToReach = Gates.missing(location.requires, run, data)

    LazyColumn(Modifier.fillMaxSize().background(c.ground), contentPadding = PaddingValues(bottom = 32.dp)) {
        item { ScreenHeader(title = run.renamedLocations[location.id] ?: location.name, onBack = onBack, subtitle = subtitle(location, data)) }
        if (location.requires.isNotEmpty()) {
            item {
                FlowRow(Modifier.padding(horizontal = 20.dp, vertical = 4.dp), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    location.requires.forEach { GateChip("${gateText(data, it)} to reach", gateState(it, missingToReach)) }
                }
            }
        }

        item { GroupHeading("Wild Pokémon") }
        if (tables.isEmpty()) {
            item { Panel { Text("No wild Pokémon here.", Modifier.padding(16.dp), style = MaterialTheme.typography.bodyMedium, color = c.inkMuted) } }
        } else {
            item { OddsNote(state) }
            tables.forEach { area ->
                item(key = "area-${area.area.id}") { AreaBlock(state, location, area, tables.size > 1) }
            }
        }

        if (specials.isNotEmpty()) {
            item { GroupHeading("Gifts, statics and trades") }
            item {
                Panel {
                    specials.forEach { sp ->
                        val treatment = LocationReference.treatment(sp, run.ruleset)
                        val missing = Gates.missing(sp.requires, run, data)
                        Column(Modifier.padding(horizontal = 16.dp, vertical = 10.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text(sp.name, style = MaterialTheme.typography.titleSmall)
                                    Text(
                                        listOfNotNull(sp.type.label, sp.level?.let { "Lv $it" }).joinToString(", "),
                                        style = MaterialTheme.typography.bodySmall,
                                        color = c.inkMuted,
                                    )
                                }
                                Row(horizontalArrangement = Arrangement.spacedBy((-10).dp)) {
                                    sp.speciesOptions.take(3).forEach { id -> DexToken(data.species(id), size = 36.dp) }
                                }
                            }
                            Text(
                                sp.speciesOptions.joinToString(" or ") { data.species(it)?.name ?: it },
                                style = MaterialTheme.typography.bodyMedium,
                                modifier = Modifier.padding(top = 2.dp),
                            )
                            sp.requestedSpecies?.let { Text("Wants ${data.species(it)?.name ?: it}", style = MaterialTheme.typography.bodySmall, color = c.inkMuted) }
                            if (sp.requires.isNotEmpty()) {
                                FlowRow(Modifier.padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    sp.requires.forEach { GateChip(gateText(data, it), gateState(it, missing)) }
                                }
                            }
                            sp.notes?.let { DataNote(it, Modifier.padding(top = 4.dp)) }
                            Text(treatment.sentence, Modifier.padding(top = 6.dp), style = MaterialTheme.typography.labelMedium, color = c.leaf)
                        }
                    }
                }
            }
        }

        if (items.isNotEmpty()) {
            item { GroupHeading("Items here") }
            item { ItemsBlock(state, items, onSetObtained) }
        }

        if (bosses.isNotEmpty()) {
            item { GroupHeading("Bosses") }
            item {
                Panel {
                    bosses.forEach { boss ->
                        Row(
                            Modifier.rowClick { nav.openBoss(boss.id) }.padding(horizontal = 16.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            CapCapsule(
                                boss.levelCap(run),
                                if (boss.id in run.victories) CapsuleEmphasis.BEATEN else if (state.nextCap?.boss?.id == boss.id) CapsuleEmphasis.NEXT else CapsuleEmphasis.UPCOMING,
                            )
                            Column(Modifier.weight(1f).padding(start = 14.dp)) {
                                Text(boss.name, style = MaterialTheme.typography.titleSmall)
                                Text(data.bossSubtitle(boss), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                            }
                        }
                    }
                }
            }
        }

        if (trainers.isNotEmpty()) {
            item { GroupHeading("Trainers (${trainers.size})") }
            item {
                Panel {
                    var all by rememberSaveable { mutableStateOf(false) }
                    (if (all) trainers else trainers.take(12)).forEach { t ->
                        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(
                                    if (t.name == t.className || t.name.isBlank()) t.className else "${t.className} ${t.name}",
                                    style = MaterialTheme.typography.titleSmall,
                                )
                                Text(
                                    "${t.partySize} Pokémon" + if (t.doubleBattle) ", double battle" else "",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = c.inkMuted,
                                )
                            }
                            Text("Lv ${t.maxLevel}", style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed), color = c.ink)
                        }
                    }
                    if (!all && trainers.size > 12) {
                        TextButton(onClick = { all = true }, modifier = Modifier.padding(horizontal = 4.dp)) {
                            Text("Show all ${trainers.size} trainers", color = Locke.colors.leaf)
                        }
                    }
                }
            }
        }
    }
}

private fun String.isMachine(data: GameData) = this in data.machines

private fun subtitle(location: Location, data: GameData): String {
    val kind = location.kind.name.lowercase().replace("_", " ").replaceFirstChar { it.uppercase() }
    val region = when (location.region) {
        "sevii_1_3" -> "Sevii Islands 1 to 3"
        "sevii_4_7" -> "Sevii Islands 4 to 7"
        else -> data.regionNames[location.region] ?: GameData.prettify(location.region)
    }
    return if (location.postgame) "$kind in $region, after the Elite Four" else "$kind in $region"
}

@Composable
private fun OddsNote(state: RunState) {
    val rules = state.run.ruleset
    val text = when (rules.dupes) {
        DupesMode.OFF -> "Rates are the game's. The dupes clause is off, so odds don't change."
        else -> "“Now” is the chance of each Pokémon being your first encounter: families you already have are taken out and the rest are re-scaled."
    }
    Text(text, Modifier.padding(horizontal = 20.dp, vertical = 4.dp), style = MaterialTheme.typography.bodySmall, color = Locke.colors.inkMuted)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AreaBlock(state: RunState, location: Location, area: AreaTable, showName: Boolean) {
    val c = Locke.colors
    Column(Modifier.padding(top = 8.dp)) {
        if (showName) Text(area.area.name, Modifier.padding(horizontal = 20.dp, vertical = 4.dp), style = MaterialTheme.typography.titleMedium)
        DataNotes(area.area.notes, Modifier.padding(horizontal = 20.dp, vertical = 2.dp))
        area.methods.forEach { table -> MethodBlock(state, table) }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun MethodBlock(state: RunState, table: MethodTable) {
    val c = Locke.colors
    val data = state.data
    val nav = LocalReferenceNav.current
    Panel(Modifier.padding(vertical = 4.dp)) {
        Column(Modifier.padding(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 4.dp)) {
            Row(verticalAlignment = Alignment.Bottom) {
                Text(table.method.label, Modifier.weight(1f), style = MaterialTheme.typography.titleMedium, color = if (table.locked) c.inkMuted else c.ink)
                // Which of the method's tables this is: the time of day, a swarm, the Poké Radar.
                table.conditionLabel(data.game::nameOf)?.let { Text(it, Modifier.padding(start = 8.dp), style = MaterialTheme.typography.labelLarge, color = c.inkMuted) }
                if (table.approximate) ApproximateMark(Modifier.padding(start = 8.dp))
            }
            DataNotes(table.notes, Modifier.padding(top = 2.dp))
            if (table.requires.isNotEmpty()) {
                FlowRow(Modifier.padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    table.requires.forEach { GateChip(gateText(data, it), gateState(it, table.missing)) }
                }
            }
            if (table.locked) {
                Text("Not open to this run yet. Odds count once the gate is met.", Modifier.padding(top = 4.dp), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
        }
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp).padding(top = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            Spacer(Modifier.weight(1f))
            Text("Level", Modifier.width(64.dp), style = MaterialTheme.typography.labelSmall, color = c.inkMuted, textAlign = TextAlign.End)
            Text("Rate", Modifier.width(44.dp), style = MaterialTheme.typography.labelSmall, color = c.inkMuted, textAlign = TextAlign.End)
            Text("Now", Modifier.width(44.dp), style = MaterialTheme.typography.labelSmall, color = c.inkMuted, textAlign = TextAlign.End)
        }
        table.rows.forEach { row ->
            val dim = table.locked || row.isDupe
            Row(
                Modifier.rowClick { nav.species(row.species.id) }.padding(horizontal = 16.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                DexToken(row.species, size = 36.dp, dimmed = dim)
                Column(Modifier.weight(1f).padding(start = 10.dp).alpha(if (dim) 0.6f else 1f)) {
                    Text(row.species.name, style = MaterialTheme.typography.titleSmall)
                    MeterBar(row.rate / 100f, Modifier.padding(top = 4.dp, end = 8.dp), height = 5.dp)
                    if (row.isDupe) Text("Dupe", style = MaterialTheme.typography.labelSmall, color = c.berry)
                }
                Text(
                    if (row.minLevel == row.maxLevel) "${row.minLevel}" else "${row.minLevel}–${row.maxLevel}",
                    Modifier.width(64.dp).alpha(if (dim) 0.6f else 1f),
                    style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed),
                    textAlign = TextAlign.End,
                )
                Text(
                    "${row.rate}%",
                    Modifier.width(44.dp).alpha(if (dim) 0.6f else 1f),
                    style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed),
                    textAlign = TextAlign.End,
                )
                Text(
                    row.oddsNow?.let { "$it%" } ?: "–",
                    Modifier.width(44.dp),
                    style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed),
                    color = if (row.oddsNow != null && row.oddsNow != row.rate) c.leaf else c.inkMuted,
                    textAlign = TextAlign.End,
                )
            }
        }
        Spacer(Modifier.padding(bottom = 6.dp))
    }
}

@Composable
internal fun ItemRow(data: GameData, place: ItemLocation, got: Boolean, onSetObtained: (String, Boolean) -> Unit) {
    val c = Locke.colors
    val item = data.item(place.itemId)
    val isMachine = place.itemId in data.machines
    val name = item?.name ?: data.itemName(place.itemId)
    val move = data.machines[place.itemId]?.let { data.move(it)?.name }
    Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 4.dp, top = 4.dp, bottom = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).padding(vertical = 4.dp)) {
            Text(if (move != null) "$name, $move" else name + (place.quantity?.takeIf { it > 1 }?.let { " x$it" } ?: ""), style = MaterialTheme.typography.titleSmall)
            Text(sourceText(data, place), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            place.notes?.let { DataNote(it) }
        }
        if (isMachine || item?.keyItem == true) GotMark(got, "$name, got it", { onSetObtained(ItemReference.token(place.itemId), it) })
    }
}

/** "Item ball", "Mart, ¥3,000", "Game Corner, 3,500 coins", "Hidden, needs an item finder", with the data's hint after it. */
internal fun sourceText(data: GameData, place: ItemLocation): String {
    val how = when (place.method) {
        ItemMethod.ITEM_BALL -> "Item ball"
        ItemMethod.HIDDEN -> "Hidden item, found with an item finder"
        ItemMethod.GIFT -> "Gift"
        ItemMethod.MART -> "Mart" + (place.price?.let { ", ¥%,d".format(it) } ?: "")
        ItemMethod.GAME_CORNER -> "Game Corner" + (place.price?.let { ", %,d coins".format(it) } ?: "")
        ItemMethod.PICKUP -> "Pickup" + (place.chancePercent?.let { ", ${trimPercent(it)}% of finds" } ?: "")
    }
    val hint = place.hint?.takeIf { place.method == ItemMethod.GIFT }
    return listOfNotNull(how, hint).joinToString(". ")
}

private fun trimPercent(v: Double): String = if (v % 1.0 == 0.0) v.toInt().toString() else v.toString()

private const val ItemsShownCollapsed = 6

/** TMs, HMs and key items first (they carry a got-it mark), then the rest, collapsed past a few. */
@Composable
private fun ItemsBlock(state: RunState, items: List<ItemLocation>, onSetObtained: (String, Boolean) -> Unit) {
    val data = state.data
    var all by rememberSaveable { mutableStateOf(false) }
    val sorted = remember(items) {
        items.sortedWith(
            compareBy<ItemLocation>(
                { if (it.itemId.isMachine(data)) 0 else if (data.item(it.itemId)?.keyItem == true) 1 else 2 },
                { it.method == ItemMethod.HIDDEN },
                { data.itemName(it.itemId) },
            ),
        )
    }
    val tracked = sorted.count { it.itemId.isMachine(data) || data.item(it.itemId)?.keyItem == true }
    val shown = if (all || sorted.size <= ItemsShownCollapsed + 2) sorted else sorted.take(maxOf(tracked, ItemsShownCollapsed))
    Panel {
        shown.forEach { place -> ItemRow(data, place, got = ItemReference.has(state.run, place.itemId), onSetObtained = onSetObtained) }
        if (shown.size < sorted.size) {
            TextButton(onClick = { all = true }, Modifier.padding(horizontal = 8.dp)) {
                Text("Show all ${sorted.size} items", color = Locke.colors.leaf)
            }
        }
    }
}
