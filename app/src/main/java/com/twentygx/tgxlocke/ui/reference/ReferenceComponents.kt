package com.twentygx.tgxlocke.ui.reference

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.selection.toggleable
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.ui.theme.ArchivoCondensed
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import com.twentygx.tgxlocke.ui.theme.color

/** A gate in words, with what a field move needs spelled out: "Surf (HM03, Soul Badge)". */
fun gateText(data: GameData, req: Requirement): String {
    if (req.kind == "field_move") {
        val move = data.fieldMoves.firstOrNull { it.id == req.value }
        if (move != null && move.requires.isNotEmpty()) {
            return "${move.name} (${move.requires.joinToString(", ") { data.requirementLabel(it) }})"
        }
    }
    return data.requirementLabel(req)
}

enum class GateState { PLAIN, MET, UNMET }

/**
 * A requirement as a small outlined badge. Unmet gates use the gold of warnings and the
 * text says "Needs"; met gates turn leaf green. Without a run (state PLAIN) it is muted.
 */
@Composable
fun GateChip(text: String, state: GateState, modifier: Modifier = Modifier) {
    val c = Locke.colors
    val (fg, border) = when (state) {
        GateState.UNMET -> (if (c.isDark) c.gold else c.goldInk) to (if (c.isDark) c.gold else c.gold)
        GateState.MET -> c.leaf to c.leaf
        GateState.PLAIN -> c.inkMuted to c.line
    }
    Text(
        text = if (state == GateState.MET) "Have $text" else "Needs $text",
        modifier = modifier
            .clip(LockeShapes.chip)
            .border(1.dp, border.copy(alpha = if (state == GateState.UNMET) 0.9f else 1f), LockeShapes.chip)
            .padding(horizontal = 9.dp, vertical = 3.dp),
        style = MaterialTheme.typography.labelSmall,
        color = fg,
    )
}

/** A rounded panel on the surface colour: the container for a block of reference rows. */
@Composable
fun Panel(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Column(
        modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(LockeShapes.slot).background(Locke.colors.surface),
    ) { content() }
}

/** The "got it" mark: a hollow ring that fills leaf green with a tick, like the route's nodes. */
@Composable
fun GotMark(got: Boolean, label: String, onToggle: (Boolean) -> Unit, modifier: Modifier = Modifier) {
    val c = Locke.colors
    Box(
        modifier
            .size(48.dp)
            .toggleable(got, role = Role.Checkbox, onValueChange = onToggle)
            .semantics { contentDescription = label },
        contentAlignment = Alignment.Center,
    ) {
        if (got) {
            Box(Modifier.size(24.dp).clip(LockeShapes.node).background(c.leaf), contentAlignment = Alignment.Center) {
                Icon(Icons.Filled.Check, contentDescription = null, tint = c.onLeaf, modifier = Modifier.size(16.dp))
            }
        } else {
            Box(Modifier.size(24.dp).border(2.dp, c.inkMuted, LockeShapes.node))
        }
    }
}

private val PowerWidth = 36.dp
private val AccWidth = 36.dp
private val PpWidth = 30.dp

/** The column heads for a list of [MoveRow]s, set once above the list. */
@Composable
fun MoveColumnHeads(modifier: Modifier = Modifier, lead: Dp = 0.dp, trailing: Dp = 0.dp) {
    val c = Locke.colors
    Row(modifier.fillMaxWidth().padding(start = 16.dp, end = if (trailing > 0.dp) 4.dp else 16.dp), verticalAlignment = Alignment.CenterVertically) {
        Spacer(Modifier.width(lead).weight(1f, fill = true))
        listOf("Power" to PowerWidth, "Acc" to AccWidth, "PP" to PpWidth).forEach { (t, w) ->
            Text(t, Modifier.width(w), style = MaterialTheme.typography.labelSmall, color = c.inkMuted, textAlign = TextAlign.End)
        }
        Spacer(Modifier.width(trailing))
    }
}

/**
 * One move: name, type and category (the contract's: by type up to Gen 3, per move from Gen 4), then
 * power, accuracy and PP in condensed figures. [lead] is the level or TM label on the left.
 */
@Composable
fun MoveRow(
    moveId: String,
    data: GameData,
    modifier: Modifier = Modifier,
    lead: String? = null,
    leadWidth: Dp = 44.dp,
    leadStrong: Boolean = false,
    dimmed: Boolean = false,
    note: String? = null,
    trailing: @Composable (() -> Unit)? = null,
) {
    val c = Locke.colors
    val move = data.move(moveId)
    Row(
        modifier.fillMaxWidth().heightIn(min = 56.dp).padding(start = 16.dp, end = if (trailing == null) 16.dp else 4.dp, top = 6.dp, bottom = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (lead != null) {
            Text(
                lead,
                modifier = Modifier.width(leadWidth),
                style = MaterialTheme.typography.titleLarge.copy(fontFamily = ArchivoCondensed, fontWeight = FontWeight(800)),
                color = if (leadStrong) c.leaf else if (dimmed) c.inkMuted else c.ink,
            )
        }
        Column(Modifier.weight(1f)) {
            Text(move?.name ?: GameData.prettify(moveId), style = MaterialTheme.typography.titleSmall, color = if (dimmed) c.inkMuted else c.ink)
            if (move != null) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    val tc = move.type.color(c.isDark)
                    Canvas(Modifier.size(8.dp)) { drawCircle(tc) }
                    Spacer(Modifier.width(6.dp))
                    Text(
                        "${move.type.label}, ${categoryLabel(move)}",
                        style = MaterialTheme.typography.bodySmall,
                        color = c.inkMuted,
                    )
                }
            }
            if (note != null) Text(note, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
        }
        if (move != null) {
            Stat(powerText(move), PowerWidth)
            Stat(accuracyText(move), AccWidth)
            Stat(move.pp.toString(), PpWidth)
        }
        trailing?.invoke()
    }
}

@Composable
private fun Stat(text: String, width: Dp) {
    Text(
        text,
        Modifier.width(width),
        style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed, fontWeight = FontWeight(700)),
        color = Locke.colors.ink,
        textAlign = TextAlign.End,
    )
}

fun categoryLabel(move: Move): String = when (move.category) {
    MoveCategory.PHYSICAL -> "physical"
    MoveCategory.SPECIAL -> "special"
    MoveCategory.STATUS -> "status"
}

/** Power as the games print it: a dash for status moves, "Var." for variable damage (power 1). */
fun powerText(move: Move): String = when {
    move.category == MoveCategory.STATUS || move.power == null || move.power == 0 -> "–"
    move.power == 1 -> "Var."
    else -> move.power.toString()
}

fun accuracyText(move: Move): String = if (move.accuracy == null || move.accuracy == 0) "–" else move.accuracy.toString()

/** A horizontal bar for stats and rates: leaf on a line-coloured track. */
@Composable
fun MeterBar(fraction: Float, modifier: Modifier = Modifier, fill: Color = Locke.colors.leaf, height: Dp = 8.dp) {
    val track = Locke.colors.line
    Canvas(modifier.fillMaxWidth().height(height)) {
        val r = CornerRadius(size.height / 2f)
        drawRoundRect(track, size = size, cornerRadius = r)
        val w = (size.width * fraction.coerceIn(0f, 1f)).coerceAtLeast(if (fraction > 0f) size.height else 0f)
        if (w > 0f) drawRoundRect(fill, size = Size(w, size.height), cornerRadius = r)
    }
}

/** A thin rule-less spacer between blocks. */
@Composable
fun BlockGap() = Spacer(Modifier.height(8.dp))

/** Clickable row wrapper with the 56dp floor the design asks for. */
fun Modifier.rowClick(onClick: () -> Unit): Modifier = this.fillMaxWidth().heightIn(min = 56.dp).clickable(onClick = onClick)
