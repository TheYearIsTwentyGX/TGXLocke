package com.twentygx.tgxlocke.ui.components

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * A note the game data carries, as quiet as a row's caption. A long one collapses to a single
 * line with "more"; a short one shows whole and is not tappable.
 */
@Composable
fun DataNote(text: String, modifier: Modifier = Modifier) {
    val c = Locke.colors
    var expanded by rememberSaveable(text) { mutableStateOf(false) }
    var overflows by remember(text) { mutableStateOf(false) }
    Row(
        modifier.clickable(enabled = overflows || expanded, role = Role.Button) { expanded = !expanded },
        verticalAlignment = androidx.compose.ui.Alignment.Top,
    ) {
        Text(
            text,
            Modifier.weight(1f),
            style = MaterialTheme.typography.bodySmall,
            color = c.inkMuted,
            maxLines = if (expanded) Int.MAX_VALUE else 1,
            overflow = TextOverflow.Ellipsis,
            onTextLayout = { if (!expanded) overflows = it.hasVisualOverflow },
        )
        if (overflows || expanded) {
            Text(if (expanded) "less" else "more", Modifier.padding(start = 8.dp), style = MaterialTheme.typography.labelMedium, color = c.leaf)
        }
    }
}

/** Several notes in a column, each collapsing on its own. */
@Composable
fun DataNotes(notes: List<String>, modifier: Modifier = Modifier) {
    if (notes.isEmpty()) return
    Column(modifier) { notes.forEach { DataNote(it, Modifier.padding(top = 2.dp)) } }
}

/** "Approximate": the data's flag for a table that is not verified; tapping explains what that means. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ApproximateMark(modifier: Modifier = Modifier) {
    val c = Locke.colors
    var open by rememberSaveable { mutableStateOf(false) }
    Text(
        "Approximate",
        modifier.clickable(role = Role.Button) { open = true }.padding(vertical = 4.dp),
        style = MaterialTheme.typography.labelMedium,
        color = if (c.isDark) c.gold else c.goldInk,
    )
    if (open) {
        ModalBottomSheet(
            onDismissRequest = { open = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = c.surface,
            shape = LockeShapes.sheet,
        ) {
            ApproximateSheetContent()
        }
    }
}

/** What "Approximate" means, as the sheet shows it. */
@Composable
fun ApproximateSheetContent() {
    val c = Locke.colors
    Column(Modifier.padding(horizontal = 20.dp).padding(bottom = 32.dp)) {
            Text("Approximate data", style = MaterialTheme.typography.titleLarge)
            Text(
                "This table was not read straight from the game. It was worked out from the game's documentation or rules, so a rate or a level range may be a little off.",
                Modifier.padding(top = 8.dp),
                style = MaterialTheme.typography.bodyMedium,
            )
            Text(
                "Use it as a guide. If the game shows something different, trust the game.",
                Modifier.padding(top = 8.dp),
                style = MaterialTheme.typography.bodyMedium,
                color = c.inkMuted,
            )
    }
}
