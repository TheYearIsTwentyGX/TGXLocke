package com.twentygx.tgxlocke.ui.runs

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.disabled
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.model.GameAccent
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameCatalog
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/** The design token a game's accent names, in the current light or dark palette. */
@Composable
fun GameAccent.color(): Color = Locke.colors.let {
    when (this) {
        GameAccent.LEAF -> it.leaf
        GameAccent.TIDE -> it.tide
        GameAccent.OCHRE -> it.ochre
        GameAccent.BERRY -> it.berry
        GameAccent.GOLD -> it.gold
        GameAccent.SLATE -> it.slate
    }
}

/**
 * The game list for New run, grouped by generation. A supported game is a card with its
 * accent as a stripe; one with no data yet is a dashed, muted pill, visible but not
 * selectable. Generations that have a playable game come first, then the ROM hacks, one card
 * to a row because their names run long, each subtitled with the game it is built on.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun GamePicker(games: List<Game>, selected: String, onSelect: (Game) -> Unit, modifier: Modifier = Modifier) {
    val c = Locke.colors
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(18.dp)) {
        GameCatalog.groups(games).forEach { group ->
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.Bottom) {
                    Text(group.title, style = MaterialTheme.typography.titleSmall)
                    Text(group.regions, style = MaterialTheme.typography.labelMedium, color = c.inkMuted, modifier = Modifier.padding(bottom = 1.dp))
                }
                val (ready, later) = group.ordered.partition { it.supported }
                ready.chunked(if (group.hacks) 1 else 2).forEach { pair ->
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        pair.forEach { GameCard(it, it.id.value == selected, { onSelect(it) }, Modifier.weight(1f)) }
                        if (pair.size == 1 && !group.hacks) Box(Modifier.weight(1f))
                    }
                }
                if (later.isNotEmpty()) {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp), itemVerticalAlignment = Alignment.CenterVertically) {
                        Text("Coming soon", style = MaterialTheme.typography.labelMedium, color = c.slate, modifier = Modifier.padding(end = 4.dp))
                        later.forEach { SoonPill(it) }
                    }
                }
            }
        }
    }
}

@Composable
private fun GameCard(game: Game, selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier) {
    val c = Locke.colors
    val accent = game.accent.color()
    Row(
        modifier
            .height(IntrinsicSize.Min)
            .clip(LockeShapes.slot)
            .background(if (selected) c.surfaceRaised else c.surface)
            .border(if (selected) 2.dp else 1.dp, if (selected) accent else c.line, LockeShapes.slot)
            .selectable(selected, role = Role.RadioButton, onClick = onClick),
    ) {
        Box(Modifier.width(8.dp).fillMaxHeight().background(accent))
        Column(Modifier.weight(1f).padding(start = 12.dp, top = 12.dp, bottom = 12.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(game.nameWithoutMode, style = MaterialTheme.typography.titleMedium, maxLines = 1)
            Text(
                game.modeName ?: game.hackOfName?.let { "$it hack" } ?: game.region.replaceFirstChar(Char::uppercase),
                style = MaterialTheme.typography.labelMedium, color = c.inkMuted,
            )
        }
        Box(Modifier.padding(12.dp).size(20.dp).clip(CircleShape).then(
            if (selected) Modifier.background(accent) else Modifier.border(2.dp, c.inkMuted, CircleShape),
        ), contentAlignment = Alignment.Center) {
            if (selected) Box(Modifier.size(7.dp).clip(CircleShape).background(c.surfaceRaised))
        }
    }
}

/** A game with no data yet: the dashed outline of the route line's open slot. */
@Composable
private fun SoonPill(game: Game) {
    val c = Locke.colors
    val stroke = c.line
    Row(
        Modifier
            .heightIn(min = 36.dp)
            .semantics(mergeDescendants = true) { disabled(); contentDescription = "${game.name}, coming soon" }
            .drawBehind {
                drawRoundRect(
                    stroke, cornerRadius = CornerRadius(size.height / 2), size = Size(size.width, size.height),
                    style = Stroke(1.5.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(10f, 8f))),
                )
            }
            .padding(horizontal = 14.dp, vertical = 8.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(game.name, style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
    }
}
