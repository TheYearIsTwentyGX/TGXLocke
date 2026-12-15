package com.twentygx.tgxlocke.ui.analysis

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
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
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.DefenseRow
import com.twentygx.tgxlocke.domain.logic.Member
import com.twentygx.tgxlocke.domain.logic.TeamAnalysis
import com.twentygx.tgxlocke.domain.logic.TeamReport
import com.twentygx.tgxlocke.domain.model.PokemonType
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
import com.twentygx.tgxlocke.ui.theme.color

private enum class Scope(val label: String) { TEAM("Team"), TEAM_AND_BOX("Team and box") }

/** Type weaknesses and coverage for the team, and optionally the box. */
@Composable
fun TeamAnalysisScreen(vm: RunViewModel, onBack: () -> Unit) {
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    var scope by rememberSaveable { mutableStateOf(Scope.TEAM) }
    TeamAnalysisContent(s, scope == Scope.TEAM_AND_BOX, onBack, scopeSwitch = {
        PillSegments(Scope.entries, scope, { it.label }, { scope = it }, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp))
    })
}

@Composable
fun TeamAnalysisContent(s: RunState, includeBox: Boolean, onBack: () -> Unit, scopeSwitch: @Composable () -> Unit) {
    val c = Locke.colors
    val members = remember(s.run, s.data, includeBox) { TeamAnalysis.members(s.run, s.data, includeBox) }
    val report = remember(members, s.data) { TeamAnalysis.analyse(members, s.data) }

    Column(Modifier.fillMaxSize().background(c.ground).verticalScroll(rememberScrollState())) {
        ScreenHeader("Team analysis", onBack = onBack, subtitle = s.run.name)
        scopeSwitch()
        when {
            members.isEmpty() -> Text(
                if (includeBox) "Nobody to analyse yet. Catch something and it shows up here."
                else "Your team is empty. Add Pokémon from the box, or catch something.",
                style = MaterialTheme.typography.bodyLarge,
                color = c.inkMuted,
                modifier = Modifier.padding(20.dp),
            )
            report.noChart -> Text(
                "This game's type chart is not loaded, so weaknesses can't be worked out.",
                style = MaterialTheme.typography.bodyLarge,
                color = c.inkMuted,
                modifier = Modifier.padding(20.dp),
            )
            else -> {
                Summary(report)
                GroupHeading("Weak to")
                DefenseMatrix(report)
                GroupHeading("Hits super-effectively")
                Coverage(report)
                Text(
                    "${s.data.game.mechanics.typeChart.label} type chart" +
                        (if (s.data.game.mechanics.abilities) ", with Levitate, Flash Fire, Water Absorb, Volt Absorb and Thick Fat counted. " else ". ") +
                        "Coverage comes from the damaging moves you logged; a Pokémon with none counts its own types.",
                    style = MaterialTheme.typography.bodySmall,
                    color = c.inkMuted,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 16.dp),
                )
            }
        }
        Spacer(Modifier.navigationBarsPadding().height(24.dp))
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Summary(report: TeamReport) {
    val c = Locke.colors
    val shared = report.sharedWeaknesses
    val uncovered = report.uncovered
    Column(
        Modifier.padding(horizontal = 16.dp, vertical = 8.dp).fillMaxWidth().clip(LockeShapes.slot).background(c.surface).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        BigCount(shared.size, if (shared.size == 1) "weakness shared by two or more" else "weaknesses shared by two or more", if (shared.isEmpty()) c.leaf else c.berry)
        if (shared.isNotEmpty()) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                shared.forEach { row ->
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        TypeChip(row.type)
                        Text("${row.weak.size} weak" + if (row.unanswered) ", no answer" else "", style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
                    }
                }
            }
        }
        BigCount(uncovered.size, if (uncovered.size == 1) "type nobody hits super-effectively" else "types nobody hits super-effectively", if (uncovered.isEmpty()) c.leaf else if (c.isDark) c.gold else c.goldInk)
        if (uncovered.isNotEmpty()) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                uncovered.forEach { TypeChip(it) }
            }
        }
    }
}

@Composable
private fun BigCount(n: Int, label: String, color: androidx.compose.ui.graphics.Color) {
    Row(verticalAlignment = Alignment.Bottom) {
        Text("$n", style = MaterialTheme.typography.displaySmall, color = color)
        Text(label, style = MaterialTheme.typography.labelLarge, color = Locke.colors.inkMuted, modifier = Modifier.padding(start = 10.dp, bottom = 6.dp))
    }
}

private val CellWidth = 38.dp
private val RowHeight = 36.dp

@Composable
private fun DefenseMatrix(report: TeamReport) {
    val c = Locke.colors
    val scroll = rememberScrollState()
    Row(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
        // Left: the attacking type and how many are weak to it.
        Column {
            Box(Modifier.height(44.dp).width(124.dp), contentAlignment = Alignment.BottomStart) {
                Text("Attacking type", style = MaterialTheme.typography.labelMedium, color = c.inkMuted, modifier = Modifier.padding(bottom = 4.dp))
            }
            report.defense.forEach { row -> TypeLabel(row) }
        }
        Column(Modifier.weight(1f).horizontalScroll(scroll)) {
            Row(Modifier.height(44.dp), verticalAlignment = Alignment.Bottom) {
                report.members.forEach { m ->
                    Box(Modifier.width(CellWidth).padding(bottom = 4.dp), contentAlignment = Alignment.Center) { DexToken(m.species, size = 30.dp, dimmed = !m.onTeam) }
                }
            }
            report.defense.forEach { row ->
                Row(Modifier.height(RowHeight)) { row.cells.forEach { Cell(it.multiplier) } }
            }
        }
    }
}

@Composable
private fun TypeLabel(row: DefenseRow) {
    val c = Locke.colors
    Row(Modifier.height(RowHeight).width(124.dp), verticalAlignment = Alignment.CenterVertically) {
        TypeChip(row.type)
        val n = row.weak.size
        if (n > 0) {
            Text(
                "$n",
                modifier = Modifier.padding(start = 8.dp),
                fontFamily = ArchivoCondensed,
                fontWeight = if (row.shared) FontWeight(800) else FontWeight(500),
                style = MaterialTheme.typography.titleMedium,
                color = if (row.shared) c.berry else c.inkMuted,
            )
        }
    }
}

/** One matchup. The multiplier is always written, so colour is never the only signal. */
@Composable
private fun Cell(multiplier: Double) {
    val c = Locke.colors
    val (text, bg, fg) = when {
        multiplier >= 4.0 -> Triple("4×", c.berry, c.onBerry)
        multiplier > 1.0 -> Triple("2×", c.berry.copy(alpha = if (c.isDark) 0.28f else 0.16f), c.berry)
        multiplier == 0.0 -> Triple("0", c.lineStrong, c.ground)
        multiplier <= 0.25 -> Triple("¼", c.leaf, c.onLeaf)
        multiplier < 1.0 -> Triple("½", c.leafSoft, c.leaf)
        else -> Triple("", c.ground, c.inkMuted)
    }
    Box(Modifier.width(CellWidth).height(RowHeight).padding(2.dp).clip(LockeShapes.field).background(bg), contentAlignment = Alignment.Center) {
        Text(text, color = fg, fontFamily = ArchivoCondensed, fontWeight = FontWeight(800), style = MaterialTheme.typography.titleMedium, textAlign = TextAlign.Center)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Coverage(report: TeamReport) {
    val c = Locke.colors
    FlowRow(
        Modifier.padding(horizontal = 16.dp, vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        report.coverage.forEach { row ->
            val tc = row.type.color(c.isDark)
            val covered = row.covered
            Row(
                Modifier
                    .clip(LockeShapes.chip)
                    .then(if (covered) Modifier.background(c.leafSoft) else Modifier.border(1.5.dp, c.berry.copy(alpha = 0.7f), LockeShapes.chip))
                    .padding(horizontal = 10.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Box(Modifier.size(8.dp).clip(LockeShapes.chip).background(tc))
                Text(row.type.label, style = MaterialTheme.typography.labelMedium, color = c.ink)
                Text(
                    if (covered) "${row.hitters.size}" else "none",
                    style = MaterialTheme.typography.labelMedium,
                    color = if (covered) c.leaf else c.berry,
                    fontWeight = FontWeight.Bold,
                )
            }
        }
    }
    Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        report.members.forEach { m -> OffenseRow(m) }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun OffenseRow(m: Member) {
    val c = Locke.colors
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        DexToken(m.species, size = 32.dp, dimmed = !m.onTeam)
        Column(Modifier.weight(1f).padding(start = 10.dp)) {
            Text(m.name, style = MaterialTheme.typography.titleSmall)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(5.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                m.attackTypes.forEach { TypeChip(it) }
            }
        }
        Text(if (m.attackFromMoves) "From moves" else "Own types", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
    }
}
