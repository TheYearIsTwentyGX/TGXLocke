package com.twentygx.tgxlocke.ui.journal

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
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
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.domain.logic.AttemptHistory
import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.JournalTime
import com.twentygx.tgxlocke.domain.model.ArchivedMon
import com.twentygx.tgxlocke.domain.model.AttemptRecord
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.JournalEntry
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.RunViewModel
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.ScreenHeader
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.StatusNode
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.sheets.EndAttemptSheet
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

private enum class JournalTab(val label: String) { TIMELINE("Timeline"), ATTEMPTS("Attempts") }

private enum class JournalFilter(val label: String, val kinds: Set<JournalKind>?) {
    ALL("All", null),
    CATCHES("Catches", setOf(JournalKind.CAUGHT, JournalKind.MISSED, JournalKind.RELEASED)),
    DEATHS("Deaths", setOf(JournalKind.DIED)),
    BOSSES("Bosses", setOf(JournalKind.BOSS_BEATEN, JournalKind.BOSS_UNMARKED)),
}

@Composable
fun JournalScreen(vm: RunViewModel, startOnAttempts: Boolean, onBack: () -> Unit) {
    val state by vm.state.collectAsStateWithLifecycle()
    val s = state ?: return
    JournalContent(s, vm, startOnAttempts, onBack, now = remember { System.currentTimeMillis() })
}

@Composable
fun JournalContent(s: RunState, vm: RunViewModel, startOnAttempts: Boolean, onBack: () -> Unit, now: Long) {
    val c = Locke.colors
    var tab by rememberSaveable { mutableStateOf(if (startOnAttempts) JournalTab.ATTEMPTS else JournalTab.TIMELINE) }
    var filter by rememberSaveable { mutableStateOf(JournalFilter.ALL) }
    var ending by remember { mutableStateOf(false) }

    Column(Modifier.fillMaxSize().background(c.ground)) {
        ScreenHeader("Journal", onBack = onBack, subtitle = s.run.name)
        PillSegments(JournalTab.entries, tab, { it.label }, { tab = it }, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp))
        when (tab) {
            JournalTab.TIMELINE -> Timeline(s, filter, onFilter = { filter = it }, now = now)
            JournalTab.ATTEMPTS -> Attempts(s, now, onEnd = { ending = true })
        }
    }
    if (ending) EndAttemptSheet(s, vm, onDismiss = { ending = false })
}

// --- timeline -------------------------------------------------------------------------------------

@Composable
private fun Timeline(s: RunState, filter: JournalFilter, onFilter: (JournalFilter) -> Unit, now: Long) {
    val c = Locke.colors
    val all = s.run.journal.asReversed()
    val entries = all.filter { filter.kinds == null || it.kind in filter.kinds }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 32.dp)) {
        item {
            androidx.compose.foundation.lazy.LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(JournalFilter.entries) { f -> FilterPill(f.label, filter == f, onClick = { onFilter(f) }) }
            }
        }
        if (entries.isEmpty()) {
            item {
                Text(
                    if (all.isEmpty()) "Nothing on the timeline yet. Catches, deaths, evolutions and boss wins land here on their own."
                    else "Nothing of that kind yet.",
                    style = MaterialTheme.typography.bodyLarge,
                    color = c.inkMuted,
                    modifier = Modifier.padding(20.dp),
                )
            }
        }
        items(entries.size) { i ->
            val e = entries[i]
            val previous = entries.getOrNull(i - 1)
            if (previous == null || previous.attempt != e.attempt) {
                if (s.run.attempts > 1 || e.attempt > 1) {
                    Text(
                        if (e.attempt == s.run.attempts) "Attempt ${e.attempt}, now" else "Attempt ${e.attempt}",
                        style = MaterialTheme.typography.titleMedium,
                        color = c.leaf,
                        modifier = Modifier.padding(start = 20.dp, top = 20.dp, bottom = 4.dp),
                    )
                }
            }
            TimelineRow(e, s, now, first = previous == null || previous.attempt != e.attempt, last = entries.getOrNull(i + 1)?.attempt != e.attempt)
        }
    }
}

@Composable
private fun TimelineRow(e: JournalEntry, s: RunState, now: Long, first: Boolean, last: Boolean) {
    val c = Locke.colors
    val dead = e.kind == JournalKind.DIED
    Row(Modifier.fillMaxWidth().height(IntrinsicSize.Min)) {
        Box(
            Modifier.width(56.dp).fillMaxSize().drawBehind {
                val x = 28.dp.toPx()
                val w = 4.dp.toPx()
                val mid = size.height / 2f
                if (!first) drawRect(c.line, Offset(x - w / 2, 0f), Size(w, mid))
                if (!last) drawRect(c.line, Offset(x - w / 2, mid), Size(w, size.height - mid))
            },
            contentAlignment = Alignment.Center,
        ) { JournalNode(e) }
        Column(Modifier.weight(1f).heightIn(min = 56.dp).padding(end = 20.dp, top = 8.dp, bottom = 8.dp), verticalArrangement = Arrangement.Center) {
            Text(
                Journal.describe(e, s.data),
                style = if (e.kind == JournalKind.BOSS_BEATEN) MaterialTheme.typography.titleMedium else MaterialTheme.typography.titleSmall,
                color = if (dead) c.berry else c.ink,
            )
            val sub = listOfNotNull(e.detail.takeIf { it.isNotBlank() && e.kind != JournalKind.CAUGHT }, e.place.takeIf { it.isNotBlank() && !(dead && e.detail.contains(it)) }).joinToString(". ")
            if (sub.isNotBlank()) Text(sub, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            Text(JournalTime.stamp(e.at, now), style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
        }
    }
}

/** A journal event's marker: the route line's node for Pokémon events, its own shapes for the rest. */
@Composable
private fun JournalNode(e: JournalEntry) {
    val c = Locke.colors
    when (e.kind) {
        JournalKind.CAUGHT -> StatusNode(EncounterStatus.entries.firstOrNull { it.label == e.detail } ?: EncounterStatus.CAPTURED, planned = false, size = 18.dp)
        JournalKind.MISSED -> StatusNode(EncounterStatus.MISSED, planned = false, size = 18.dp)
        JournalKind.RELEASED -> StatusNode(EncounterStatus.TRASH, planned = false, size = 18.dp)
        JournalKind.DIED -> StatusNode(EncounterStatus.DEAD, planned = false, size = 22.dp)
        JournalKind.TEAM_JOINED -> StatusNode(null, planned = true, size = 14.dp)
        JournalKind.TEAM_LEFT -> StatusNode(null, planned = false, size = 14.dp)
        JournalKind.EVOLVED -> Canvas(Modifier.size(20.dp)) {
            val stroke = 2.5.dp.toPx()
            drawCircle(c.gold, size.minDimension / 2)
            val m = size.minDimension
            drawLine(c.ground, Offset(m * 0.5f, m * 0.72f), Offset(m * 0.5f, m * 0.28f), stroke, StrokeCap.Round)
            drawLine(c.ground, Offset(m * 0.3f, m * 0.46f), Offset(m * 0.5f, m * 0.26f), stroke, StrokeCap.Round)
            drawLine(c.ground, Offset(m * 0.7f, m * 0.46f), Offset(m * 0.5f, m * 0.26f), stroke, StrokeCap.Round)
        }
        JournalKind.BOSS_BEATEN -> Canvas(Modifier.size(width = 26.dp, height = 18.dp)) {
            val stroke = 2.5.dp.toPx()
            drawRoundRect(c.leaf, cornerRadius = androidx.compose.ui.geometry.CornerRadius(size.height / 2))
            drawLine(c.onLeaf, Offset(size.width * 0.3f, size.height * 0.52f), Offset(size.width * 0.44f, size.height * 0.7f), stroke, StrokeCap.Round)
            drawLine(c.onLeaf, Offset(size.width * 0.44f, size.height * 0.7f), Offset(size.width * 0.7f, size.height * 0.3f), stroke, StrokeCap.Round)
        }
        JournalKind.BOSS_UNMARKED -> Canvas(Modifier.size(width = 26.dp, height = 18.dp)) {
            drawRoundRect(c.inkMuted, cornerRadius = androidx.compose.ui.geometry.CornerRadius(size.height / 2), style = Stroke(2.dp.toPx()))
        }
        JournalKind.RUN_STARTED, JournalKind.ATTEMPT_ENDED, JournalKind.IMPORTED -> Canvas(Modifier.size(16.dp)) {
            val color = if (e.kind == JournalKind.ATTEMPT_ENDED) c.berry else c.ink
            val m = size.minDimension
            val path = androidx.compose.ui.graphics.Path().apply {
                moveTo(m / 2, 0f); lineTo(m, m / 2); lineTo(m / 2, m); lineTo(0f, m / 2); close()
            }
            drawPath(path, color)
        }
    }
}

// --- attempts -------------------------------------------------------------------------------------

@Composable
private fun Attempts(s: RunState, now: Long, onEnd: () -> Unit) {
    val c = Locke.colors
    val run = s.run
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 32.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            val live = AttemptHistory.summarise(run, s.data, cause = "", now = now)
            AttemptCard(live, s, now, running = true)
        }
        item {
            Button(
                onClick = onEnd,
                modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
                shape = LockeShapes.slot,
                colors = ButtonDefaults.buttonColors(containerColor = c.berry, contentColor = c.onBerry),
            ) { Text("End attempt ${run.attempts}", style = MaterialTheme.typography.labelLarge) }
        }
        if (run.attemptHistory.isEmpty()) {
            item {
                Text(
                    "Finished attempts are kept here with how far they got and what ended them.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = c.inkMuted,
                    modifier = Modifier.padding(horizontal = 4.dp, vertical = 8.dp),
                )
            }
        }
        items(run.attemptHistory.asReversed()) { a -> AttemptCard(a, s, now, running = false) }
        item { androidx.compose.foundation.layout.Spacer(Modifier.navigationBarsPadding()) }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AttemptCard(a: AttemptRecord, s: RunState, now: Long, running: Boolean) {
    val c = Locke.colors
    Column(
        Modifier.fillMaxWidth().clip(LockeShapes.panel).background(if (running) c.surfaceRaised else c.surface).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Row(verticalAlignment = Alignment.Bottom) {
            Text("${a.number}", style = MaterialTheme.typography.displaySmall, color = if (running) c.leaf else c.ink)
            Column(Modifier.padding(start = 12.dp, bottom = 6.dp).weight(1f)) {
                Text(if (running) "Attempt, running" else "Attempt", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
                val range = JournalTime.range(a.startedAt, if (running) now else a.endedAt, now)
                if (range.isNotBlank()) Text(range, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
        }
        if (!running) {
            Text(
                when {
                    !a.recorded -> "Not recorded. This attempt ended before the app kept a history."
                    a.cause.isBlank() -> "No cause noted."
                    else -> a.cause
                },
                style = if (a.recorded && a.cause.isNotBlank()) MaterialTheme.typography.titleMedium else MaterialTheme.typography.bodyMedium,
                color = if (a.recorded && a.cause.isNotBlank()) c.berry else c.inkMuted,
            )
        }
        if (a.recorded) {
            val lastBoss = a.lastBossId?.let { s.data.boss(it)?.name }
            Text(
                listOfNotNull(
                    if (a.bossesBeaten == 0) "No bosses beaten" else "${a.bossesBeaten} ${if (a.bossesBeaten == 1) "boss" else "bosses"} beaten" + (lastBoss?.let { ", last $it" } ?: ""),
                    "${a.badges} ${if (a.badges == 1) "badge" else "badges"}",
                    "${a.caught} caught",
                    "${a.deaths} fallen",
                ).joinToString(". ") + ".",
                style = MaterialTheme.typography.bodyMedium,
            )
            if (a.team.isNotEmpty()) {
                MonRow(a.team, s, label = if (running) "Team now" else "Team at the end")
            }
            if (a.fallen.isNotEmpty() && !running) MonRow(a.fallen, s, label = "Fell", dimmed = true)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun MonRow(mons: List<ArchivedMon>, s: RunState, label: String, dimmed: Boolean = false) {
    val c = Locke.colors
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(label, style = MaterialTheme.typography.labelMedium, color = c.inkMuted)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            mons.take(12).forEach { m ->
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                    DexToken(s.data.species(m.speciesId), size = 26.dp, dimmed = dimmed)
                    Text(m.nickname.ifBlank { s.data.species(m.speciesId)?.name.orEmpty() }, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Medium)
                }
            }
        }
    }
}
