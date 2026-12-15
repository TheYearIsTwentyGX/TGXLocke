package com.twentygx.tgxlocke.ui.party

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.CapCheck
import com.twentygx.tgxlocke.domain.logic.Epitaphs
import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.JournalTime
import com.twentygx.tgxlocke.domain.logic.Learnsets
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.LevelStep
import com.twentygx.tgxlocke.domain.logic.QuickLevel
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Gender
import com.twentygx.tgxlocke.domain.model.GenderRule
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.ui.components.NatureGradeRows
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.StatusLabel
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.components.UndoSnackbarEffect
import com.twentygx.tgxlocke.ui.journal.TimelineRow
import com.twentygx.tgxlocke.ui.reference.BaseStatsBlock
import com.twentygx.tgxlocke.ui.reference.RecommendedMoves
import com.twentygx.tgxlocke.ui.reference.EvolutionRow
import com.twentygx.tgxlocke.ui.reference.LocalReferenceNav
import com.twentygx.tgxlocke.ui.reference.MoveColumnHeads
import com.twentygx.tgxlocke.ui.reference.MoveRow
import com.twentygx.tgxlocke.ui.reference.Panel
import com.twentygx.tgxlocke.ui.sheets.DeathSheet
import com.twentygx.tgxlocke.ui.sheets.EncounterSheet
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * One run Pokémon, read-only: who it is, its level against the cap, traits, moves, what it
 * learns next, its stats, evolution, death and story. The bar at the bottom levels it up;
 * Edit opens the same edit sheet the route uses.
 */
@Composable
fun PokemonScreen(vm: RunViewModel, slotKey: String, onBack: () -> Unit) {
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state
    if (s == null) {
        Box(Modifier.fillMaxSize().background(Locke.colors.ground))
        return
    }
    var editing by rememberSaveable { mutableStateOf(false) }
    var dying by rememberSaveable { mutableStateOf(false) }
    val snackbar = remember { SnackbarHostState() }
    LaunchedEffect(vm) { vm.messages.collect { snackbar.showSnackbar(it) } }
    UndoSnackbarEffect(vm, snackbar)

    // Cleared from the edit sheet: there is nothing left to show, so go back to where it was opened.
    val gone = s.run.encounter(slotKey)?.speciesId == null
    LaunchedEffect(gone) { if (gone) onBack() }
    if (gone) {
        Box(Modifier.fillMaxSize().background(Locke.colors.ground))
        return
    }

    PokemonContent(
        state = s,
        slotKey = slotKey,
        onBack = onBack,
        onEdit = { editing = true },
        onLevel = { by -> vm.level(slotKey, by) },
        now = System.currentTimeMillis(),
        snackbarHost = { SnackbarHost(snackbar) },
    )
    if (editing) {
        EncounterSheet(s, vm, slotKey, onDismiss = { editing = false }, onMarkDead = { editing = false; dying = true })
    }
    if (dying) DeathSheet(s, vm, slotKey, onDismiss = { dying = false })
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PokemonContent(
    state: RunState,
    slotKey: String,
    onBack: () -> Unit,
    onEdit: () -> Unit,
    onLevel: (by: Int) -> Unit,
    now: Long,
    snackbarHost: @Composable () -> Unit = {},
) {
    val c = Locke.colors
    val data = state.data
    val run = state.run
    val e = run.encounter(slotKey) ?: return
    val species = e.speciesId?.let(data::species) ?: return
    val nav = LocalReferenceNav.current
    val name = e.nickname.ifBlank { species.name }
    val step = if (e.isAvailable) QuickLevel.step(run, data, slotKey) else null
    val level = e.level ?: e.metLevel

    Scaffold(
        containerColor = c.ground,
        snackbarHost = snackbarHost,
        bottomBar = { ActionBar(e.isAvailable, step, data, onEdit, onLevel) },
    ) { padding ->
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp)) {
            item {
                ScreenHeader(
                    title = name,
                    onBack = onBack,
                    subtitle = if (e.nickname.isNotBlank()) species.name else "National Dex ${"%03d".format(species.dex)}",
                    actions = { TextButton(onClick = { nav.openSpecies(species.id, slotKey) }) { Text("Dex entry", color = c.leaf) } },
                )
            }
            item { Hero(state, e, species) }
            if (e.status == EncounterStatus.DEAD && e.death != null) item { DeathPanel(state, e, now) }

            item { GroupHeading("Traits") }
            item { Traits(state, e, species) }

            item { GroupHeading("Moves") }
            item { Moves(state, e) }

            val upcoming = if (level != null) Learnsets.upcoming(data, species.id, level, 3) else emptyList()
            if (upcoming.isNotEmpty() && e.status != EncounterStatus.DEAD) {
                item { GroupHeading("Learns next") }
                item {
                    MoveColumnHeads(lead = 44.dp)
                    Panel {
                        upcoming.forEachIndexed { i, m ->
                            val toGo = m.level - level!!
                            MoveRow(
                                m.moveId, data,
                                lead = m.level.toString(),
                                leadStrong = i == 0,
                                note = if (i == 0) (if (toGo == 1) "At the next level" else "In $toGo levels") else null,
                            )
                        }
                    }
                }
            }

            if (e.status != EncounterStatus.DEAD) {
                item { GroupHeading("Recommended moves") }
                item { RecommendedMoves(data, species, e, run) }
            }

            if (species.evolutions.isNotEmpty() && e.status != EncounterStatus.DEAD) {
                val hasNationalDex = Gates.satisfied(Requirement("flag:national_dex"), run, data)
                item { GroupHeading("Evolution") }
                item {
                    Panel {
                        species.evolutions.forEach { evo ->
                            data.species(evo.to)?.let { to -> EvolutionRow(state, from = species, other = to, evo = evo, incoming = false, hasNationalDex = hasNationalDex) }
                        }
                    }
                }
            }

            item { GroupHeading("Base stats") }
            item { BaseStatsBlock(species, state.data.game.mechanics) }

            val story = Journal.about(run, slotKey).asReversed()
            item { GroupHeading("Journal") }
            if (story.isEmpty()) {
                item {
                    Text(
                        "Nothing on its timeline yet. Its catch, evolutions and team moves land here.",
                        Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
                        style = MaterialTheme.typography.bodyMedium,
                        color = c.inkMuted,
                    )
                }
            }
            items(story.size) { i -> TimelineRow(story[i], state, now, first = i == 0, last = i == story.lastIndex) }
        }
    }
}

/** Sprite, types, status, where it was met and its level, set big against the cap. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Hero(state: RunState, e: Encounter, species: Species) {
    val c = Locke.colors
    val run = state.run
    val capsOn = run.ruleset.levelCaps != LevelCapScope.OFF
    // The cap only matters to a Pokémon still in play.
    val cap = state.nextCap.takeIf { capsOn && e.isAvailable }
    val check = LevelCaps.check(e.level, cap)
    val where = when {
        e.status == EncounterStatus.DEAD -> "In the graveyard"
        e.slotKey in run.team -> "On the team"
        e.isAvailable -> "In the box"
        else -> null
    }
    Row(Modifier.padding(horizontal = 20.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        DexToken(species, size = 96.dp, dimmed = !e.isAvailable)
        Column(Modifier.weight(1f).padding(start = 16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                species.types.forEach { TypeChip(it) }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                StatusLabel(e.status, e.isPlanned)
                if (where != null) Text(", ${where.lowercase()}", style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
            }
            Text(
                "Met at ${state.placeName(e.slotKey)}" + (e.metLevel?.let { ", level $it" } ?: ""),
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
            )
        }
        Column(horizontalAlignment = Alignment.End) {
            Text("Lv", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
            LevelFigure(e.level, check, cap?.level, run.ruleset.hardLevelCaps, big = true)
        }
    }
    if (cap != null) {
        val (text, color) = when (check) {
            CapCheck.OVER ->
                if (run.ruleset.hardLevelCaps) "Over the hard cap of ${cap.level} for ${cap.boss.name}" to c.berry
                else "Over the level cap of ${cap.level} for ${cap.boss.name}" to c.goldInk
            CapCheck.AT -> "At the level cap for ${cap.boss.name}" to c.goldInk
            CapCheck.UNDER -> "Level cap ${cap.level} for ${cap.boss.name}" to c.inkMuted
        }
        Text(text, Modifier.padding(horizontal = 20.dp), style = MaterialTheme.typography.labelLarge, color = color)
    }
}

@Composable
private fun DeathPanel(state: RunState, e: Encounter, now: Long) {
    val c = Locke.colors
    val death = e.death ?: return
    val foe = death.opponentSpeciesId?.let { state.data.species(it)?.name }
    Column(
        Modifier.padding(horizontal = 16.dp, vertical = 12.dp).fillMaxWidth().clip(LockeShapes.slot)
            .background(c.berry.copy(alpha = 0.12f)).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(Epitaphs.how(death, foe), style = MaterialTheme.typography.titleSmall, color = c.berry)
        if (death.epitaph.isNotBlank()) Text(death.epitaph, style = MaterialTheme.typography.bodyMedium)
        if (death.at > 0) Text(JournalTime.stamp(death.at, now), style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
    }
}

@Composable
private fun Traits(state: RunState, e: Encounter, species: Species) {
    val c = Locke.colors
    val data = state.data
    // Only the traits this game has: Gen 1 has none of them, Gen 2 has genders and held items.
    val m = data.game.mechanics
    if (!m.natures && !m.abilities && !m.genders && !m.heldItems) return
    Panel {
        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
            if (m.natures) {
                val nature = Natures.byName(e.nature)
                Fact("Nature", nature?.name ?: "Not set", nature?.let { n -> if (n.neutral) "No stat change" else n.effect })
                nature?.let { NatureGrades.forSpecies(data, species.id, it) }?.let { grade ->
                    NatureGradeRows(grade, species.id, Modifier.padding(start = 88.dp, bottom = 8.dp))
                }
            }
            if (m.abilities) {
                val ability = e.ability ?: species.abilities.singleOrNull()
                if (ability != null) {
                    Fact("Ability", data.abilityName(ability), data.abilityDescriptions[ability])
                } else {
                    Fact("Ability", "Not set", species.abilities.joinToString(" or ") { data.abilityName(it) }.ifBlank { null })
                }
            }
            if (m.genders) GenderFact(e, species)
            if (m.heldItems) Fact("Held item", e.heldItem.ifBlank { "None" })
        }
    }
}

@Composable
private fun GenderFact(e: Encounter, species: Species) {
    val gender = e.gender ?: when (species.gender) {
        GenderRule.MALE_ONLY -> Gender.MALE
        GenderRule.FEMALE_ONLY -> Gender.FEMALE
        GenderRule.GENDERLESS -> Gender.GENDERLESS
        else -> null
    }
    Fact(
        "Gender",
        when (gender) {
            Gender.MALE -> "♂ Male"
            Gender.FEMALE -> "♀ Female"
            Gender.GENDERLESS -> "Genderless"
            null -> "Not set"
        },
    )
}

@Composable
private fun Fact(label: String, value: String, detail: String? = null) {
    val c = Locke.colors
    Row(Modifier.fillMaxWidth().heightIn(min = 44.dp).padding(vertical = 6.dp), verticalAlignment = Alignment.Top) {
        Text(label, Modifier.width(88.dp).padding(top = 2.dp), style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
        Column(Modifier.weight(1f)) {
            Text(value, style = MaterialTheme.typography.titleSmall, color = if (value == "Not set") c.inkMuted else c.ink)
            if (detail != null) Text(detail, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        }
    }
}

@Composable
private fun Moves(state: RunState, e: Encounter) {
    val c = Locke.colors
    val moves = e.moves.filter { it.isNotBlank() }
    if (moves.isEmpty()) {
        Text(
            "No moves logged yet. Add them with Edit.",
            Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
            style = MaterialTheme.typography.bodyMedium,
            color = c.inkMuted,
        )
        return
    }
    MoveColumnHeads()
    Panel { moves.forEach { MoveRow(it, state.data) } }
}

/**
 * The thumb's bar: Edit, a level back, and the level-up button that says where it goes.
 * Above them, what the next level brings, or why the cap stops it.
 */
@Composable
private fun ActionBar(
    available: Boolean,
    step: LevelStep?,
    data: GameData,
    onEdit: () -> Unit,
    onLevel: (Int) -> Unit,
) {
    val c = Locke.colors
    Column(
        Modifier.fillMaxWidth().background(c.surfaceRaised).navigationBarsPadding().padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        val note = when {
            step == null -> null
            !step.allowed -> step.refusal to c.inkMuted
            else -> QuickLevel.hint(step, data)?.let { it to c.leaf }
                ?: (if (step.overCap) "Over the level cap of ${step.cap?.level}" to c.goldInk else null)
        }
        if (note?.first != null) Text(note.first!!, style = MaterialTheme.typography.labelLarge, color = note.second)
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            OutlinedButton(
                onClick = onEdit,
                modifier = Modifier.heightIn(min = 56.dp).then(if (available) Modifier else Modifier.weight(1f)),
                shape = LockeShapes.slot,
                border = BorderStroke(1.5.dp, c.line),
            ) { Text("Edit", style = MaterialTheme.typography.labelLarge, color = c.ink) }
            if (available && step != null) {
                OutlinedButton(
                    onClick = { onLevel(-1) },
                    enabled = step.from > 1,
                    modifier = Modifier.heightIn(min = 56.dp).semantics { contentDescription = "Level down" },
                    shape = LockeShapes.slot,
                    border = BorderStroke(1.5.dp, c.line),
                ) { Text("−1", style = MaterialTheme.typography.labelLarge, color = c.ink) }
                Button(
                    onClick = { onLevel(1) },
                    enabled = step.allowed,
                    modifier = Modifier.weight(1f).heightIn(min = 56.dp),
                    shape = LockeShapes.slot,
                    colors = ButtonDefaults.buttonColors(containerColor = c.leaf, contentColor = c.onLeaf),
                ) { Text(if (step.allowed) "Level up to ${step.to}" else "Level up", style = MaterialTheme.typography.labelLarge) }
            }
        }
    }
}
