package com.twentygx.tgxlocke.ui.reference

import com.twentygx.tgxlocke.ui.components.NatureGradeMark
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.NatureGrade
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.ui.draw.clip
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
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
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.EvolutionText
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.ItemReference
import com.twentygx.tgxlocke.domain.logic.Learnsets
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.WhereToFind
import com.twentygx.tgxlocke.domain.model.Evolution
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.theme.ArchivoCondensed
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

enum class LearnTab(val label: String, val method: LearnMethod) {
    LEVEL_UP("Level up", LearnMethod.LEVEL_UP),
    MACHINES("TM and HM", LearnMethod.MACHINE),
    TUTORS("Tutor", LearnMethod.TUTOR),
    EGG("Egg", LearnMethod.EGG),
}

@Composable
fun SpeciesScreen(vm: RunViewModel, speciesId: String, slotKey: String?, onBack: () -> Unit) {
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    SpeciesContent(
        state = s,
        speciesId = speciesId,
        slotKey = slotKey,
        onBack = onBack,
        onSetObtained = { token, got -> vm.apply { r, now -> RunEdits.setObtained(r, token, got, now) } },
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun SpeciesContent(
    state: RunState,
    speciesId: String,
    slotKey: String?,
    onBack: () -> Unit,
    onSetObtained: (token: String, got: Boolean) -> Unit,
    initialTab: LearnTab = LearnTab.LEVEL_UP,
) {
    val c = Locke.colors
    val data = state.data
    val run = state.run
    val species = data.species(speciesId)
    if (species == null) {
        Column(Modifier.fillMaxSize().background(c.ground)) {
            ScreenHeader(title = "Unknown Pokémon", onBack = onBack)
            Text("This Pokémon is not in the game data.", Modifier.padding(20.dp), style = MaterialTheme.typography.bodyMedium, color = c.inkMuted)
        }
        return
    }
    val nav = LocalReferenceNav.current
    val uri = LocalUriHandler.current
    var tab by rememberSaveable(speciesId) { mutableStateOf(initialTab) }
    val level = remember(run, speciesId, slotKey) { Learnsets.contextLevel(run, speciesId, slotKey) }
    val learnset = remember(data, speciesId) { Learnsets.of(data, speciesId) }
    val availability = remember(data, speciesId) { WhereToFind.of(data, speciesId) }
    val next = level?.let { Learnsets.nextLevelUp(data, speciesId, it) }
    val hasNationalDex = Gates.satisfied(Requirement("flag:national_dex"), run, data)

    LazyColumn(Modifier.fillMaxSize().background(c.ground), contentPadding = PaddingValues(bottom = 32.dp)) {
        item { ScreenHeader(title = species.name, onBack = onBack, subtitle = "National Dex ${"%03d".format(species.dex)}") }
        item { Identity(state, species) }
        if (level != null) {
            item { NextMovePanel(state, species, level, next?.level, next?.moveId) }
        }

        item { GroupHeading("Base stats") }
        item { BaseStatsBlock(species, data.game.mechanics) }
        if (data.game.mechanics.natures) {
            item { GroupHeading("Best natures") }
            item { BestNaturesBlock(data, species) }
        }
        item { GroupHeading("Recommended moves") }
        item {
            val mon = slotKey?.let(run::encounter)?.takeIf { it.speciesId == speciesId }
            RecommendedMoves(data, species, mon, run)
        }

        val evolvesFrom = species.evolvesFrom?.let(data::species)
        if (evolvesFrom != null || species.evolutions.isNotEmpty()) {
            item { GroupHeading("Evolution") }
            item {
                Panel {
                    if (evolvesFrom != null) {
                        val how = evolvesFrom.evolutions.firstOrNull { it.to == species.id }
                        EvolutionRow(state, from = species, other = evolvesFrom, evo = how, incoming = true, hasNationalDex = hasNationalDex)
                    }
                    species.evolutions.forEach { evo ->
                        data.species(evo.to)?.let { to -> EvolutionRow(state, from = species, other = to, evo = evo, incoming = false, hasNationalDex = hasNationalDex) }
                    }
                }
            }
        }

        item { GroupHeading("Where to catch it in ${data.game.name}") }
        item { WhereBlock(state, species, availability) }

        item { GroupHeading("Moves in ${data.game.name}") }
        item {
            PillSegments(
                options = remember(data) { Learnsets.methodsIn(data).let { m -> LearnTab.entries.filter { it.method in m } } },
                selected = tab,
                label = { it.label },
                onSelect = { tab = it },
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth(),
            )
        }
        item { MoveColumnHeads(Modifier.padding(top = 8.dp), lead = if (tab == LearnTab.LEVEL_UP) 44.dp else 0.dp, trailing = if (tab == LearnTab.MACHINES) 48.dp else 0.dp) }
        item {
            Panel {
                when (tab) {
                    LearnTab.LEVEL_UP -> {
                        if (learnset.levelUp.isEmpty()) Empty("No level-up moves in the data.")
                        learnset.levelUp.forEach { m ->
                            val known = level != null && m.level <= level
                            val isNext = next != null && m.level == next.level && m.moveId == next.moveId
                            MoveRow(
                                m.moveId, data,
                                lead = m.label,
                                leadStrong = isNext,
                                dimmed = known,
                                note = if (isNext) "Next move" else null,
                            )
                        }
                    }
                    LearnTab.MACHINES -> {
                        if (learnset.machines.isEmpty()) Empty("Can't learn any TM or HM.")
                        learnset.machines.forEach { m ->
                            val entry = ItemReference.machine(data, m.machineId)
                            val got = ItemReference.has(run, m.machineId)
                            MoveRow(
                                m.moveId, data,
                                note = (entry?.label?.plus(": ") ?: "") + (entry?.let { ItemReference.summary(data, it) } ?: "Location unknown"),
                                trailing = {
                                    GotMark(got, "${entry?.label ?: m.machineId}, got it", { onSetObtained(ItemReference.token(m.machineId), it) })
                                },
                            )
                        }
                    }
                    LearnTab.TUTORS -> {
                        if (learnset.tutors.isEmpty()) Empty("No move tutor teaches this Pokémon.")
                        learnset.tutors.forEach { id ->
                            val tutor = Learnsets.tutorFor(data, id)
                            val where = tutor?.let { data.locationName(it.locationId) }
                            val once = if (tutor?.oneTime == true) "once per save" else null
                            Column(Modifier.then(if (tutor != null) Modifier.clickable { nav.openLocation(tutor.locationId) } else Modifier)) {
                                MoveRow(id, data, note = listOfNotNull(where, once).joinToString(", ").ifBlank { null })
                            }
                        }
                    }
                    LearnTab.EGG -> {
                        if (learnset.eggs.isEmpty()) Empty("No egg moves.")
                        learnset.eggs.forEach { MoveRow(it, data) }
                    }
                }
            }
        }

        species.pokemondbUrl?.let { url ->
            item {
                OutlinedButton(
                    onClick = { uri.openUri(url) },
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 20.dp).fillMaxWidth().heightIn(min = 56.dp).navigationBarsPadding(),
                    shape = LockeShapes.slot,
                ) { Text("Open on pokemondb.net", style = MaterialTheme.typography.labelLarge, color = c.ink) }
            }
        }
    }
}

@Composable
private fun Empty(text: String) {
    Text(text, Modifier.padding(16.dp), style = MaterialTheme.typography.bodyMedium, color = Locke.colors.inkMuted)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Identity(state: RunState, species: Species) {
    val c = Locke.colors
    val data = state.data
    Row(Modifier.padding(horizontal = 20.dp, vertical = 8.dp), verticalAlignment = Alignment.Top) {
        DexToken(species, size = 88.dp)
        Column(Modifier.weight(1f).padding(start = 16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                species.types.forEach { TypeChip(it) }
            }
            if (data.game.mechanics.abilities) Column {
                species.allAbilities.forEach { id ->
                    val hidden = if (id == species.hiddenAbility) " (hidden ability)" else ""
                    Text(data.abilityName(id) + hidden, style = MaterialTheme.typography.titleSmall)
                    data.abilityDescriptions[id]?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = c.inkMuted) }
                }
            }
        }
    }
    val note = when {
        species.versionExclusive != null && species.versionExclusive != data.game.id.value ->
            "Only in Pokémon ${data.game.nameOf(species.versionExclusive!!)}. It can't be caught in ${data.game.name} without trading."
        !species.obtainable -> "Can't be obtained in ${data.game.name} without trading."
        else -> null
    }
    if (note != null) {
        Text(note, Modifier.padding(horizontal = 20.dp, vertical = 4.dp), style = MaterialTheme.typography.bodyMedium, color = if (c.isDark) c.gold else c.goldInk)
    }
}

/** The one number that matters here: the next level-up move and the level it arrives. */
@Composable
private fun NextMovePanel(state: RunState, species: Species, level: Int, nextLevel: Int?, moveId: String?) {
    val c = Locke.colors
    val data = state.data
    Row(
        Modifier.padding(horizontal = 16.dp, vertical = 8.dp).fillMaxWidth().clip(LockeShapes.slot).background(c.surface).padding(16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (nextLevel != null && moveId != null) {
            Text("$nextLevel", style = MaterialTheme.typography.displayMedium, color = c.leaf)
            Column(Modifier.padding(start = 14.dp)) {
                Text("Next move at level $nextLevel", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
                Text(data.move(moveId)?.name ?: GameData.prettify(moveId), style = MaterialTheme.typography.titleLarge)
                Text("Yours is level $level, ${nextLevel - level} to go.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
        } else {
            Column {
                Text("Nothing more by level", style = MaterialTheme.typography.titleLarge)
                Text("Yours is level $level, and ${species.name} has learned every level-up move.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
        }
    }
}

/**
 * The Great natures for the line's final form(s), each with its stat change, and why the
 * by-type split matters when it does. Graded by [NatureGrades]: stats and this game's moves, with
 * Smogon's sets as a strong signal. Shown only where the game has natures.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BestNaturesBlock(data: GameData, species: Species) {
    val c = Locke.colors
    val best = remember(data, species.id) { NatureGrades.bestNatures(data, species.id) }
    val notes = remember(data, species.id) { NatureGrades.finalEvolutions(data, species.id).mapNotNull { NatureGrades.profile(data, it).splitNote } }
    if (best.isEmpty()) return
    Panel {
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            best.forEach { (final, natures) ->
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (final.id != species.id) Text("As ${final.name}", style = MaterialTheme.typography.labelLarge, color = c.ink)
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        natures.forEach { n ->
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                NatureGradeMark(NatureGrade.GREAT, size = 12.dp)
                                Text(n.name, style = MaterialTheme.typography.titleSmall)
                                Text(n.effect, style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
                            }
                        }
                    }
                }
            }
            (notes.distinct() + listOfNotNull(NatureGrades.noSetsNote(data))).forEach { Text(it, style = MaterialTheme.typography.bodySmall, color = c.inkMuted) }
        }
    }
}

@Composable
internal fun BaseStatsBlock(species: Species, mechanics: Mechanics) {
    val c = Locke.colors
    val stats = species.baseStats
    Panel {
        if (stats == null) {
            Empty("No base stats in the data.")
            return@Panel
        }
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            // Gen 1 has one Special stat: the contract sets spa and spd equal to it.
            val rows = if (mechanics.statModel == StatModel.GEN1_SPECIAL) {
                listOf("HP" to stats.hp, Stat.ATK.short to stats.atk, Stat.DEF.short to stats.def, mechanics.statShort(Stat.SPA) to stats.spa, Stat.SPE.short to stats.spe)
            } else {
                listOf("HP" to stats.hp) + Stat.entries.map { it.short to it.of(stats) }
            }
            rows.forEach { (label, v) ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(label, Modifier.width(64.dp), style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
                    Text(
                        v.toString(),
                        Modifier.width(40.dp),
                        style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed),
                    )
                    MeterBar(v / 200f, Modifier.weight(1f))
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Total", Modifier.width(64.dp), style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
                Text(rows.sumOf { it.second }.toString(), style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed))
            }
        }
    }
}

@Composable
internal fun EvolutionRow(
    state: RunState,
    from: Species,
    other: Species,
    evo: Evolution?,
    incoming: Boolean,
    hasNationalDex: Boolean,
) {
    val c = Locke.colors
    val nav = LocalReferenceNav.current
    val blocker = evo?.let { EvolutionText.blocker(it, hasNationalDex, state.data.game) }
    Row(
        Modifier.rowClick { nav.species(other.id) }.padding(horizontal = 16.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        DexToken(other, size = 40.dp, dimmed = blocker != null)
        Column(Modifier.weight(1f).padding(start = 12.dp).alpha(if (blocker != null) 0.7f else 1f)) {
            Text(
                if (incoming) "Evolves from ${other.name}" else "Evolves into ${other.name}",
                style = MaterialTheme.typography.titleSmall,
            )
            Text(evo?.let { EvolutionText.method(it, state.data) } ?: "", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            if (blocker != null) {
                Text(blocker, style = MaterialTheme.typography.labelMedium, color = if (c.isDark) c.gold else c.goldInk)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun WhereBlock(state: RunState, species: Species, availability: com.twentygx.tgxlocke.domain.logic.Availability) {
    val c = Locke.colors
    val data = state.data
    val run = state.run
    val nav = LocalReferenceNav.current
    Panel {
        if (availability.isEmpty && availability.evolvesFrom == null) {
            Empty(
                if (species.obtainable) "No wild or gift source in the data. Evolve or breed it from an earlier stage."
                else "Not in the wild, as a gift or in a trade in ${data.game.name}.",
            )
        }
        availability.wild.forEach { spot ->
            val missing = Gates.missing(spot.requires, run, data)
            Row(
                Modifier.rowClick { nav.openLocation(spot.locationId) }.padding(horizontal = 16.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f).alpha(if (missing.isNotEmpty()) 0.6f else 1f)) {
                    Text(spot.locationName + (spot.areaName?.let { ", $it" } ?: ""), style = MaterialTheme.typography.titleSmall)
                    Text(
                        "${spot.label}, " + if (spot.minLevel == spot.maxLevel) "Lv ${spot.minLevel}" else "Lv ${spot.minLevel}–${spot.maxLevel}",
                        style = MaterialTheme.typography.bodySmall,
                        color = c.inkMuted,
                    )
                    if (spot.requires.isNotEmpty()) {
                        FlowRow(Modifier.padding(top = 4.dp), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            spot.requires.forEach { GateChip(gateText(data, it), gateState(it, missing)) }
                        }
                    }
                }
                Text("${spot.rate}%", style = MaterialTheme.typography.titleLarge.copy(fontFamily = ArchivoCondensed), color = c.ink)
            }
        }
        availability.specials.forEach { sp ->
            Column(
                Modifier.rowClick { sp.locationId?.let(nav.openLocation) }.padding(horizontal = 16.dp, vertical = 8.dp),
            ) {
                Text(sp.name, style = MaterialTheme.typography.titleSmall)
                Text(
                    listOfNotNull(sp.type.label, sp.locationId?.let(data::locationName), sp.level?.let { "Lv $it" }).joinToString(", "),
                    style = MaterialTheme.typography.bodySmall,
                    color = c.inkMuted,
                )
                sp.requestedSpecies?.let { want ->
                    Text("Wants ${data.species(want)?.name ?: want}", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
            }
        }
        availability.evolvesFrom?.let { from ->
            if (availability.wild.isEmpty() && availability.specials.isEmpty()) {
                Column(Modifier.rowClick { nav.species(from.id) }.padding(horizontal = 16.dp, vertical = 8.dp)) {
                    Text("Evolve it from ${from.name}", style = MaterialTheme.typography.titleSmall)
                    Text("Not found in the wild.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
            }
        }
    }
}

/** A gate chip's state in a run: unmet ones are flagged, met ones go green. */
fun gateState(req: Requirement, missing: List<Requirement>): GateState = if (req in missing) GateState.UNMET else GateState.MET
