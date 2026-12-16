package com.twentygx.tgxlocke.ui.bosses

import com.twentygx.tgxlocke.domain.model.Stat
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.BossMonPrep
import com.twentygx.tgxlocke.domain.logic.BossPrep
import com.twentygx.tgxlocke.domain.logic.BossPrepLogic
import com.twentygx.tgxlocke.domain.logic.Matchup
import com.twentygx.tgxlocke.domain.logic.MemberTotals
import com.twentygx.tgxlocke.domain.logic.Party
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.TeamAnalysis
import com.twentygx.tgxlocke.domain.logic.Verdict
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossVariant
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.calc.CalcStart
import com.twentygx.tgxlocke.ui.calc.DamageCalcSheet
import com.twentygx.tgxlocke.ui.components.DataNotes
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.components.UndoSnackbarEffect
import com.twentygx.tgxlocke.ui.theme.ArchivoCondensed
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import com.twentygx.tgxlocke.ui.theme.color

private enum class PrepScope(val label: String) { TEAM("Team"), TEAM_AND_BOX("Team and box") }

@Composable
fun BossDetailScreen(vm: RunViewModel, bossId: String, onBack: () -> Unit) {
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    val boss = s.data.boss(bossId) ?: return
    val snackbar = remember { SnackbarHostState() }
    UndoSnackbarEffect(vm, snackbar)
    Box(Modifier.fillMaxSize()) {
        BossDetailContent(s, boss, vm, onBack)
        SnackbarHost(snackbar, Modifier.align(Alignment.BottomCenter).navigationBarsPadding())
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun BossDetailContent(s: RunState, boss: Boss, vm: RunViewModel, onBack: () -> Unit, initialScope: Int = 0) {
    val c = Locke.colors
    val run = s.run
    val team = boss.teamFor(run)
    val teams = boss.teamsFor(run)
    val picked = boss.pickedTeam(run)
    val victory = run.victories[boss.id]
    val rules = run.ruleset
    var scope by rememberSaveable { mutableStateOf(PrepScope.entries[initialScope]) }
    var calc by remember { mutableStateOf<CalcStart?>(null) }
    val members = remember(run, s.data, scope) { TeamAnalysis.members(run, s.data, scope == PrepScope.TEAM_AND_BOX) }
    val prep = remember(run, s.data, boss, members) { BossPrepLogic.prep(run, s.data, boss, members) }
    val reminders = listOfNotNull(
        if (rules.teamSizeCap) "Bring at most ${team.party.size} Pokémon" else null,
        if (rules.setMode) "Set mode: no switching after a faint" else null,
        if (rules.noItemsInBattle) "No items in battle" else null,
    )

    LazyColumn(Modifier.fillMaxSize().background(c.ground)) {
        item { ScreenHeader(title = boss.name, onBack = onBack, subtitle = s.data.bossSubtitle(boss)) }
        item {
            Row(Modifier.padding(horizontal = 20.dp), verticalAlignment = Alignment.Bottom) {
                Text("${boss.levelCap(run)}", style = MaterialTheme.typography.displayLarge, color = if (c.isDark) c.gold else c.goldInk)
                Column(Modifier.padding(start = 14.dp, bottom = 10.dp)) {
                    Text("Level cap", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
                    val capNote = when {
                        boss.enforcedLevelCap != null -> "Set by the game"
                        teams.size < 2 -> "Highest level in the party"
                        picked != null && boss.alternates?.rule?.knownInAdvance == true -> "Highest level in ${boss.teamLabel(teams, picked).lowercase()}"
                        else -> "Highest level of the ${teams.size} teams"
                    }
                    Text(capNote, style = MaterialTheme.typography.titleSmall)
                }
            }
        }
        if (boss.notes.isNotEmpty()) item { DataNotes(boss.notes, Modifier.padding(horizontal = 20.dp, vertical = 4.dp)) }
        val starterName = run.starter?.let(s.data::species)?.name
        if (boss.variants.map { Triple(it.playerStarter, it.player, it.rivalPath) }.distinct().size > 1 && starterName != null) {
            item {
                Text(
                    "The team they bring against a $starterName start. Change your starter in Run settings.",
                    style = MaterialTheme.typography.bodySmall,
                    color = c.inkMuted,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
                )
            }
        }
        if (teams.size > 1) {
            item {
                TeamPicker(boss, teams, picked ?: 0, onPick = { i -> vm.edit { r, now -> RunEdits.pickTeam(r, boss, i, now) } })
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
        item {
            WhoToBring(prep, scope, onScope = { scope = it }, onCalc = { calc = CalcStart(null, null, null) })
        }
        itemsIndexed(prep.mons) { index, mon -> BossMon(s, boss, mon, index, prep, onCalc = { calc = it }) }
        item {
            Text(
                "Matchups use the ${s.data.game.mechanics.typeChart.label} type chart, your Pokémon's known moves (or their own types when none are logged) and the boss's moves. " +
                    speedNote(s.data) +
                    "A * means your Pokémon has no level logged, so the boss's level was used. Tap a damaging move to calculate it.",
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
                modifier = Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
            )
        }
        item {
            Column(Modifier.padding(16.dp).navigationBarsPadding()) {
                if (victory == null) {
                    Button(
                        onClick = { vm.apply { r, now -> RunEdits.beatBoss(r, s.data, boss.id, now) } },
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

    calc?.let { DamageCalcSheet(s, boss, it, onDismiss = { calc = null }) }
}

/** Which of a boss's alternate teams to prepare for: "Team 1 of 4", a switcher, and how the game picks one. */
@Composable
private fun TeamPicker(boss: Boss, teams: List<BossVariant>, selected: Int, onPick: (Int) -> Unit) {
    val c = Locke.colors
    val rule = boss.alternates
    Column(
        Modifier.padding(horizontal = 16.dp, vertical = 8.dp).fillMaxWidth().clip(LockeShapes.slot).background(c.surface).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(verticalAlignment = Alignment.Bottom) {
            Text("${boss.teamLabel(teams, selected)} of ${teams.size}", style = MaterialTheme.typography.titleMedium, color = c.leaf, modifier = Modifier.weight(1f))
            Text("${teams[selected].party.maxOf { it.level }}", style = MaterialTheme.typography.displaySmall)
            Text("  top level", style = MaterialTheme.typography.labelMedium, color = c.inkMuted, modifier = Modifier.padding(bottom = 6.dp))
        }
        PillSegments(teams.indices.toList(), selected, { boss.teamLabel(teams, it) }, onPick, Modifier.fillMaxWidth())
        Text(
            (rule?.describe(teams.size) ?: "This boss has ${teams.size} teams.") + " Pick the one you want to prepare for.",
            style = MaterialTheme.typography.bodySmall,
            color = c.inkMuted,
        )
    }
}

@Composable
private fun WhoToBring(prep: BossPrep, scope: PrepScope, onScope: (PrepScope) -> Unit, onCalc: () -> Unit) {
    val c = Locke.colors
    Column(
        Modifier.padding(horizontal = 16.dp, vertical = 8.dp).fillMaxWidth().clip(LockeShapes.slot).background(c.surface).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text("Who to bring", style = MaterialTheme.typography.titleMedium, color = c.leaf)
        PillSegments(PrepScope.entries, scope, { it.label }, onScope, Modifier.fillMaxWidth())
        if (prep.ranking.isEmpty()) {
            Text("Nobody to compare yet. Catch something and it shows up here.", style = MaterialTheme.typography.bodyMedium, color = c.inkMuted)
        } else {
            val total = prep.mons.size
            // A full team always shows; a long box folds away behind the button.
            var all by rememberSaveable { mutableStateOf(false) }
            (if (all) prep.ranking else prep.ranking.take(Party.MAX)).forEach { RankRow(it, total) }
            if (!all && prep.ranking.size > Party.MAX) {
                TextButton(onClick = { all = true }) { Text("Show all ${prep.ranking.size}", color = c.leaf) }
            }
            val risky = prep.ranking.filter { it.riskyAgainst > it.goodAgainst && it.riskyAgainst >= (total + 1) / 2 }
            if (risky.isNotEmpty()) {
                Text(
                    "Leave behind: " + risky.joinToString(", ") { it.member.name },
                    style = MaterialTheme.typography.bodySmall,
                    color = c.berry,
                )
            }
        }
        OutlinedButton(
            onClick = onCalc,
            modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
            shape = LockeShapes.slot,
        ) { Text("Damage calculator", color = c.ink, style = MaterialTheme.typography.labelLarge) }
    }
}

@Composable
private fun RankRow(t: MemberTotals, partySize: Int) {
    val c = Locke.colors
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        DexToken(t.member.species, size = 34.dp, dimmed = !t.member.onTeam)
        Column(Modifier.weight(1f).padding(start = 10.dp)) {
            Text(t.member.name, style = MaterialTheme.typography.titleSmall)
            Text(
                listOfNotNull(
                    "Good against ${t.goodAgainst} of $partySize",
                    if (t.riskyAgainst > 0) "risky against ${t.riskyAgainst}" else null,
                ).joinToString(", "),
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
            )
        }
        if (!t.member.onTeam) Text("In the box", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
    }
}

/** How speeds are estimated, in this game's terms: its IV or DV word, nature only where natures exist, its Speed badge. */
private fun speedNote(data: com.twentygx.tgxlocke.domain.model.GameData): String {
    val m = data.game.mechanics
    val neutral = com.twentygx.tgxlocke.domain.logic.Spread.neutral(m).iv
    val parts = listOfNotNull(
        "base stats",
        "level",
        "nature".takeIf { m.natures },
        "$neutral ${m.ivLabel} and no ${m.evLabel} for you",
        "the trainer's own ${m.ivLabel} for them",
    )
    val badge = m.badgeBoosts[Stat.SPE]?.let { "your ${data.badgeName(it)}" }
    val all = parts + listOfNotNull(badge)
    return "Speeds are estimates: ${all.dropLast(1).joinToString(", ")}, and ${all.last()}. "
}

private fun multiplier(m: Double): String = when (m) {
    0.0 -> "0×"
    0.25 -> "¼×"
    0.5 -> "½×"
    else -> "${m.toInt()}×"
}

private fun Matchup.summary(): String = listOfNotNull(
    if (hitsSuperEffectively) "hits ${multiplier(offense)}" else null,
    if (resistsEverything) "resists its moves" else if (weakToSomething) "weak to its moves" else null,
    when (outspeeds) { true -> "faster"; false -> "slower"; null -> null },
).joinToString(", ").replaceFirstChar { it.uppercase() }.ifEmpty { "Even matchup" }

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BossMon(state: RunState, boss: Boss, prep: BossMonPrep, index: Int, bossPrep: BossPrep, onCalc: (CalcStart) -> Unit) {
    val c = Locke.colors
    val p = prep.mon
    val species = prep.species
    val refNav = com.twentygx.tgxlocke.ui.reference.LocalReferenceNav.current
    val firstTeam = prep.matchups.firstOrNull { it.member.onTeam }?.member ?: prep.matchups.firstOrNull()?.member
    Column(
        Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(LockeShapes.slot)
            .background(c.surface).clickable(onClickLabel = "Open in the Dex") { refNav.species(p.speciesId) }.padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            DexToken(species, size = 44.dp)
            Column(Modifier.weight(1f).padding(start = 12.dp)) {
                Text(species?.name ?: "#${p.speciesId}", style = MaterialTheme.typography.titleLarge)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), itemVerticalAlignment = Alignment.CenterVertically) {
                    species?.types?.forEach { TypeChip(it) }
                    p.teraType?.takeIf { state.data.game.mechanics.terastal }?.let {
                        Text("Tera", style = MaterialTheme.typography.labelSmall, color = c.inkMuted, modifier = Modifier.padding(start = 6.dp))
                        TypeChip(it)
                    }
                }
            }
            Column(horizontalAlignment = Alignment.End) {
                Text("Lv", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
                Text("${p.level}", style = MaterialTheme.typography.displaySmall)
            }
        }
        val extras = listOfNotNull(
            p.ability?.takeIf { state.data.game.mechanics.abilities }?.let { "Ability: ${state.data.abilityName(it)}" },
            p.heldItem?.takeIf { state.data.game.mechanics.heldItems }?.let { "Holds ${state.data.itemName(it)}" },
            prep.speed?.let { "Speed about $it" },
        )
        if (extras.isNotEmpty()) Text(extras.joinToString(". "), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        p.moveIds.forEach { id ->
            val move = state.data.move(id)
            val damaging = move != null && (move.power ?: 0) > 0
            Row(
                Modifier.fillMaxWidth().heightIn(min = 32.dp)
                    .then(if (damaging) Modifier.clickable { onCalc(CalcStart("b:$index", firstTeam?.let { "m:${it.slotKey}" }, id)) } else Modifier),
                verticalAlignment = Alignment.CenterVertically,
            ) {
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
        if (prep.matchups.isNotEmpty()) {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(top = 4.dp)) {
                Text("Your best answers", style = MaterialTheme.typography.labelLarge, color = c.leaf)
                val answers = prep.matchups.filter { it.score > 0 }.take(3)
                if (answers.isEmpty()) Text("Nobody on your list has the edge here.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                answers.forEach { m -> AnswerRow(m) }
                if (prep.threats.isNotEmpty()) {
                    Text(
                        prep.threats.joinToString("  ") { t -> "${t.move.name} threatens ${t.members.joinToString(", ") { it.name }}." },
                        style = MaterialTheme.typography.bodySmall,
                        color = c.berry,
                    )
                }
            }
        }
    }
}

@Composable
private fun AnswerRow(m: Matchup) {
    val c = Locke.colors
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        DexToken(m.member.species, size = 28.dp, dimmed = !m.member.onTeam)
        Text(m.member.name, style = MaterialTheme.typography.titleSmall, modifier = Modifier.padding(start = 8.dp).width(96.dp), maxLines = 1)
        Text(
            m.summary(),
            style = MaterialTheme.typography.bodySmall,
            color = when (m.verdict) { Verdict.GOOD -> c.leaf; Verdict.RISKY -> c.berry; Verdict.EVEN -> c.inkMuted },
            modifier = Modifier.weight(1f),
        )
        m.speed?.let {
            Text(
                "${Stat.SPE.short} ${it.value}${if (it.assumedLevel) "*" else ""}",
                fontFamily = ArchivoCondensed,
                fontWeight = FontWeight(700),
                style = MaterialTheme.typography.titleSmall,
                color = c.inkMuted,
            )
        }
    }
}
