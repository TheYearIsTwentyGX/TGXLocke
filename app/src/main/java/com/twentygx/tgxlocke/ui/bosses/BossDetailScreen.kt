package com.twentygx.tgxlocke.ui.bosses

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.foundation.Canvas
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import com.twentygx.tgxlocke.ui.theme.color

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun BossDetailScreen(vm: RunViewModel, bossId: String, onBack: () -> Unit) {
    val c = Locke.colors
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    val boss = s.data.boss(bossId) ?: return
    val run = s.run
    val team = boss.teamFor(run.starter)
    val victory = run.victories[boss.id]
    val rules = run.ruleset
    val reminders = listOfNotNull(
        if (rules.teamSizeCap) "Bring at most ${team.party.size} Pokémon" else null,
        if (rules.setMode) "Set mode: no switching after a faint" else null,
        if (rules.noItemsInBattle) "No items in battle" else null,
    )

    LazyColumn(Modifier.fillMaxSize().background(c.ground)) {
        item { ScreenHeader(title = boss.name, onBack = onBack, subtitle = s.data.bossSubtitle(boss)) }
        item {
            Row(Modifier.padding(horizontal = 20.dp), verticalAlignment = Alignment.Bottom) {
                Text("${boss.levelCap(run.starter)}", style = MaterialTheme.typography.displayLarge, color = if (c.isDark) c.gold else c.goldInk)
                Column(Modifier.padding(start = 14.dp, bottom = 10.dp)) {
                    Text("Level cap", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
                    Text("Highest level in the party", style = MaterialTheme.typography.titleSmall)
                }
            }
        }
        val starterName = run.starter?.let(s.data::species)?.name
        if (boss.variants.size > 1 && starterName != null) {
            item {
                Text(
                    "The team they bring against a $starterName start. Change your starter in Run settings.",
                    style = MaterialTheme.typography.bodySmall,
                    color = c.inkMuted,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
                )
            }
        }
        if (reminders.isNotEmpty()) {
            item {
                Column(
                    Modifier.padding(horizontal = 16.dp, vertical = 8.dp).fillMaxWidth().clip(LockeShapes.slot)
                        .background(c.surface).padding(14.dp),
                    verticalArrangement = Arrangement.spacedBy(2.dp),
                ) {
                    Text("Your rules for this fight", style = MaterialTheme.typography.labelLarge, color = c.leaf)
                    reminders.forEach { Text(it, style = MaterialTheme.typography.bodyMedium) }
                }
            }
        }
        items(team.party) { p -> BossMon(s, p) }
        item {
            Column(Modifier.padding(16.dp).navigationBarsPadding()) {
                if (victory == null) {
                    Button(
                        onClick = { vm.apply { r, now -> RunEdits.beatBoss(r, boss.id, now) } },
                        modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
                        shape = LockeShapes.slot,
                        colors = ButtonDefaults.buttonColors(containerColor = c.leaf, contentColor = c.onLeaf),
                    ) { Text("Mark ${boss.name} as beaten", style = MaterialTheme.typography.labelLarge) }
                    Text(
                        "Your current team is saved with the win.",
                        style = MaterialTheme.typography.bodySmall,
                        color = c.inkMuted,
                        modifier = Modifier.padding(top = 6.dp),
                    )
                } else {
                    Text("Beaten with", style = MaterialTheme.typography.titleMedium, color = c.leaf)
                    FlowRow(Modifier.padding(vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        victory.teamSlotKeys.mapNotNull(run::encounter).forEach { e ->
                            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                DexToken(e.speciesId?.let(s.data::species), size = 40.dp)
                                Text(e.nickname.ifBlank { e.speciesId?.let(s.data::species)?.name.orEmpty() }, style = MaterialTheme.typography.labelSmall)
                            }
                        }
                    }
                    TextButton(onClick = { vm.apply { r, now -> RunEdits.unbeatBoss(r, boss.id, now) } }) {
                        Text("Not beaten yet", color = c.inkMuted)
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BossMon(state: RunState, p: BossPokemon) {
    val c = Locke.colors
    val species = state.data.species(p.speciesId)
    val refNav = com.twentygx.tgxlocke.ui.reference.LocalReferenceNav.current
    Column(
        Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(LockeShapes.slot)
            .background(c.surface).clickable(onClickLabel = "Open in the Dex") { refNav.species(p.speciesId) }.padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            DexToken(species, size = 44.dp)
            Column(Modifier.weight(1f).padding(start = 12.dp)) {
                Text(species?.name ?: "#${p.speciesId}", style = MaterialTheme.typography.titleLarge)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) { species?.types?.forEach { TypeChip(it) } }
            }
            Column(horizontalAlignment = Alignment.End) {
                Text("Lv", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
                Text("${p.level}", style = MaterialTheme.typography.displaySmall)
            }
        }
        val extras = listOfNotNull(p.ability?.let { "Ability: ${state.data.abilityName(it)}" }, p.heldItem?.let { "Holds ${state.data.itemName(it)}" })
        if (extras.isNotEmpty()) Text(extras.joinToString(". "), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        p.moveIds.forEach { id ->
            val move = state.data.move(id)
            Row(verticalAlignment = Alignment.CenterVertically) {
                val tc = move?.type?.color(c.isDark) ?: c.inkMuted
                Canvas(Modifier.size(8.dp)) { drawCircle(tc) }
                Spacer(Modifier.width(8.dp))
                Text(move?.name ?: id, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
                if (move != null) {
                    Text(
                        listOfNotNull(
                            move.category.name.lowercase().replaceFirstChar { it.uppercase() },
                            move.power?.let { "$it power" },
                            move.accuracy?.let { "$it%" },
                        ).joinToString(", "),
                        style = MaterialTheme.typography.labelMedium,
                        color = c.inkMuted,
                    )
                }
            }
        }
    }
}
