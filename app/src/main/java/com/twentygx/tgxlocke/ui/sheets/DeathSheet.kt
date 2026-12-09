package com.twentygx.tgxlocke.ui.sheets

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Epitaphs
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * Recording a death: what killed it, where, at what level, and an epitaph that writes
 * itself until the player edits it. Defaults come from the run (the next boss, the
 * Pokémon's level) so the common case is one tap on "Mark as dead".
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DeathSheet(state: RunState, vm: RunViewModel, slotKey: String, onDismiss: () -> Unit) {
    val c = Locke.colors
    val haptics = LocalHapticFeedback.current
    val encounter = state.run.encounter(slotKey) ?: return
    val species = encounter.speciesId?.let(state.data::species) ?: return
    val name = encounter.nickname.ifBlank { species.name }
    val nextBoss = state.nextCap?.boss ?: LevelCaps.progression(state.data).firstOrNull { it.id !in state.run.victories }

    var cause by rememberSaveable { mutableStateOf(DeathCause.WILD) }
    var bossId by rememberSaveable { mutableStateOf(nextBoss?.id) }
    var opponent by rememberSaveable { mutableStateOf("") }
    var opponentSpecies by rememberSaveable { mutableStateOf("") }
    var location by rememberSaveable { mutableStateOf(state.placeName(slotKey)) }
    var level by rememberSaveable { mutableStateOf(encounter.level?.toString().orEmpty()) }
    var epitaph by rememberSaveable { mutableStateOf<String?>(null) }
    // The sheet opens filled in from the run; anything the player changes from that is worth asking about.
    val form = listOf(cause, bossId, opponent, opponentSpecies, location, level, epitaph)
    val opened = rememberSaveable { form.map { it?.toString() } }
    val dirty = form.map { it?.toString() } != opened

    val boss = bossId?.let(state.data::boss)
    val opponentSpeciesMatch = state.data.species.firstOrNull { it.name.equals(opponentSpecies.trim(), true) }
    val draft = Death(
        cause = cause,
        bossId = if (cause == DeathCause.BOSS) bossId else null,
        opponentName = if (cause == DeathCause.BOSS) boss?.name.orEmpty() else opponent.trim(),
        opponentSpeciesId = opponentSpeciesMatch?.id,
        locationName = if (cause == DeathCause.BOSS && boss != null) state.data.location(boss.locationId)?.name.orEmpty() else location.trim(),
        level = level.toIntOrNull(),
    )
    val autoEpitaph = Epitaphs.generate(name, draft, opponentSpeciesMatch?.name ?: opponentSpecies.trim().ifBlank { null })

    GuardedSheet(onDismiss = onDismiss, dirty = dirty, discardText = "What you wrote about $name's death won't be kept.") {
        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).navigationBarsPadding(),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Row {
                DexToken(species, size = 48.dp)
                Column(Modifier.padding(start = 14.dp)) {
                    Text("$name fell", style = MaterialTheme.typography.headlineSmall)
                    Text(
                        if (state.run.ruleset.permadeath) "Permadeath is on: this can't be undone." else "You can change this later.",
                        style = MaterialTheme.typography.bodySmall,
                        color = c.inkMuted,
                    )
                }
            }
            PillSegments(DeathCause.entries, cause, { it.label }, { cause = it }, Modifier.fillMaxWidth())
            if (cause == DeathCause.BOSS) {
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    LevelCaps.progression(state.data).forEach { b ->
                        FilterPill(b.name, bossId == b.id, onClick = { bossId = b.id })
                    }
                }
            } else {
                if (cause == DeathCause.TRAINER) {
                    OutlinedTextField(opponent, { opponent = it.take(30) }, label = { Text("Trainer") }, singleLine = true, shape = LockeShapes.field, modifier = Modifier.fillMaxWidth())
                }
                OutlinedTextField(location, { location = it.take(30) }, label = { Text("Where") }, singleLine = true, shape = LockeShapes.field, modifier = Modifier.fillMaxWidth())
            }
            OutlinedTextField(
                opponentSpecies,
                { opponentSpecies = it.take(20) },
                label = { Text("Opposing Pokémon") },
                singleLine = true,
                shape = LockeShapes.field,
                supportingText = if (opponentSpecies.isNotBlank() && opponentSpeciesMatch == null) {
                    { Text("Not in this game's Pokédex; kept as typed.") }
                } else null,
                modifier = Modifier.fillMaxWidth(),
            )
            OutlinedTextField(
                level,
                { level = it.filter(Char::isDigit).take(3) },
                label = { Text("Level at death") },
                singleLine = true,
                shape = LockeShapes.field,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                modifier = Modifier.fillMaxWidth(),
            )
            OutlinedTextField(
                epitaph ?: autoEpitaph,
                { epitaph = it.take(160) },
                label = { Text("Epitaph") },
                shape = LockeShapes.field,
                minLines = 2,
                modifier = Modifier.fillMaxWidth(),
            )
            Button(
                onClick = {
                    haptics.performHapticFeedback(HapticFeedbackType.Reject)
                    val death = draft.copy(epitaph = epitaph ?: autoEpitaph)
                    vm.edit(stampKey = slotKey) { r, now -> EncounterEdits.markDead(r, slotKey, death, now) }
                    onDismiss()
                },
                modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp).padding(bottom = 4.dp),
                shape = LockeShapes.slot,
                colors = ButtonDefaults.buttonColors(containerColor = c.berry, contentColor = c.onBerry),
            ) { Text("Mark as dead", style = MaterialTheme.typography.labelLarge) }
        }
    }
}
