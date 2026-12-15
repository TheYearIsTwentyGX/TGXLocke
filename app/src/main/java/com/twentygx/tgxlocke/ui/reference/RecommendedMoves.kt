package com.twentygx.tgxlocke.ui.reference

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.LineMoveset
import com.twentygx.tgxlocke.domain.logic.MoveSource
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.RecommendedMove
import com.twentygx.tgxlocke.domain.logic.RecommendedSet
import com.twentygx.tgxlocke.domain.logic.SetKind
import com.twentygx.tgxlocke.domain.logic.SourceKind
import com.twentygx.tgxlocke.domain.logic.StoryTiming
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.SafeMark
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.color

/**
 * Recommended movesets for the line's final form(s): an in-game pick from the moves it can learn
 * here, against Smogon's ADV sets checked for this game. Every move says how and where to get it
 * and when in the run that becomes possible. With a run Pokémon, moves it knows are ticked and the
 * next one it can get leads.
 */
@Composable
fun RecommendedMoves(data: GameData, species: Species, encounter: Encounter? = null, run: Run? = null) {
    val lines = remember(data, species.id, encounter, run?.starter) { Movesets.forSpecies(data, species.id, encounter, run?.starter) }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        lines.forEach { line -> LineBlock(data, species, line, encounter, run) }
    }
}

@Composable
private fun LineBlock(data: GameData, species: Species, line: LineMoveset, encounter: Encounter?, run: Run?) {
    val c = Locke.colors
    var kind by rememberSaveable(line.finalEvo.id) { mutableStateOf(SetKind.IN_GAME) }
    var setIndex by rememberSaveable(line.finalEvo.id) { mutableIntStateOf(0) }
    val set: RecommendedSet = if (kind == SetKind.SMOGON && line.smogon.isNotEmpty()) line.smogon[setIndex.coerceIn(line.smogon.indices)] else line.inGame
    val next = remember(set, encounter, run) { if (encounter != null && run != null) Movesets.next(data, set, encounter, run) else null }

    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Column(Modifier.padding(horizontal = 20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            if (line.finalEvo.id != species.id) Text("As ${line.finalEvo.name}", style = MaterialTheme.typography.labelLarge, color = c.ink)
            if (line.smogon.isNotEmpty()) {
                PillSegments(
                    options = listOf(SetKind.IN_GAME, SetKind.SMOGON),
                    selected = kind,
                    label = { if (it == SetKind.IN_GAME) "In-game pick" else data.game.mechanics.smogonLabel ?: "Smogon" },
                    onSelect = { kind = it },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            if (kind == SetKind.SMOGON && line.smogon.size > 1) {
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    line.smogon.forEachIndexed { i, s -> FilterPill("${s.name}, ${s.format?.uppercase()}", i == setIndex, { setIndex = i }) }
                }
            }
            if (next != null) {
                Text("Next: ${next.text}", style = MaterialTheme.typography.labelLarge, color = c.leaf)
            }
        }
        Panel {
            if (set.moves.isEmpty()) {
                Text("No attacks it can learn here.", Modifier.padding(16.dp), style = MaterialTheme.typography.bodyMedium, color = c.inkMuted)
            }
            set.moves.forEach { RecommendedRow(data, it, showWhy = set.kind == SetKind.IN_GAME) }
        }
        Text(
            if (set.kind == SetKind.IN_GAME) {
                listOfNotNull(
                    "Picked from what ${line.finalEvo.name} learns in ${data.game.name}: its strongest STAB, then coverage, favouring moves you get early. Egg moves are left out.",
                    Movesets.noSetsNote(data),
                ).joinToString(" ")
            } else {
                "Smogon's ${set.format?.uppercase()} set for level 100 battles: a guide, not a plan for your run."
            },
            Modifier.padding(horizontal = 20.dp),
            style = MaterialTheme.typography.bodySmall,
            color = c.inkMuted,
        )
    }
}

@Composable
private fun RecommendedRow(data: GameData, m: RecommendedMove, showWhy: Boolean) {
    val c = Locke.colors
    val timing = StoryTiming.of(data)
    val shown = if (m.legal) m else m.substitute
    Row(
        Modifier.fillMaxWidth().heightIn(min = 56.dp).padding(horizontal = 16.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalAlignment = Alignment.Top,
    ) {
        val tc = m.move.type.color(c.isDark)
        Canvas(Modifier.padding(top = 6.dp).size(8.dp)) { drawCircle(tc) }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(m.name, style = MaterialTheme.typography.titleSmall, color = if (m.legal) c.ink else c.inkMuted)
                if (m.known) {
                    Row(horizontalArrangement = Arrangement.spacedBy(3.dp), verticalAlignment = Alignment.CenterVertically) {
                        SafeMark(size = 10.dp)
                        Text("Known", style = MaterialTheme.typography.labelSmall, color = c.leaf)
                    }
                }
                if (!m.legal) Text("Not in ${data.game.name}", style = MaterialTheme.typography.labelSmall, color = c.berry)
            }
            when {
                m.legal -> m.best?.let {
                    val ivs = if (m.hiddenPowerType != null) " Its type comes from the Pokémon's IVs." else ""
                    Text(it.how + ivs, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
                shown != null -> Text(
                    "Try ${shown.name}${if (shown.known) ", which it knows" else ""}: ${shown.best?.how.orEmpty()}",
                    style = MaterialTheme.typography.bodySmall,
                    color = c.ink,
                )
                else -> Text("Nothing it learns here does the same job.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
            val more = m.sources.drop(1).map(::shortSource).distinct()
            if (more.isNotEmpty()) Text("Also ${more.joinToString(", ")}", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
            if (m.alternatives.isNotEmpty()) Text("Or ${m.alternatives.joinToString(", ")}", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
            if (m.unavailableAlternatives.isNotEmpty()) {
                Text("Not in ${data.game.name}: ${m.unavailableAlternatives.joinToString(", ")}", style = MaterialTheme.typography.labelSmall, color = c.berry)
            }
        }
        Column(Modifier.widthIn(max = 120.dp), horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(2.dp)) {
            val best = shown?.best
            if (best != null) {
                Text(
                    if (best.luck) "By luck" else timing.label(best.position),
                    style = MaterialTheme.typography.labelMedium,
                    color = c.ink,
                    textAlign = TextAlign.End,
                )
            }
            if (showWhy && m.why != null) Text(m.why, style = MaterialTheme.typography.labelSmall, color = c.inkMuted, textAlign = TextAlign.End)
        }
    }
}

/** "Lv 36", "TM29", "tutor", "egg". */
private fun shortSource(s: MoveSource): String = when (s.kind) {
    SourceKind.LEVEL_UP -> "Lv ${s.level}" + (s.stage?.let { " as ${it.name}" } ?: "")
    SourceKind.MACHINE -> s.how.substringBefore(':')
    SourceKind.TUTOR -> "a tutor"
    SourceKind.EGG -> "as an egg move"
}
