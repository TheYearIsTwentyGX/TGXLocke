package com.twentygx.tgxlocke.ui.sheets

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.MoveSuggestion
import com.twentygx.tgxlocke.domain.logic.MoveSuggestions
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.ui.reference.MoveColumnHeads
import com.twentygx.tgxlocke.ui.reference.MoveRow
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/** One of a Pokémon's four move slots. Tapping it opens the full move list in a sheet. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun MoveField(
    data: GameData,
    index: Int,
    moveId: String,
    suggestions: List<MoveSuggestion>,
    level: Int?,
    onChange: (String) -> Unit,
) {
    val c = Locke.colors
    var open by rememberSaveable { mutableStateOf(false) }
    val name = data.move(moveId)?.name ?: moveId
    val focus = LocalFocusManager.current
    Row(
        Modifier
            .fillMaxWidth()
            .clip(LockeShapes.field)
            .border(1.dp, c.inkMuted, LockeShapes.field)
            // Dropped here too (the sheet does it for taps) so the keyboard stays down after the pick.
            .clickable(role = Role.DropdownList) { focus.clearFocus(); open = true }
            .heightIn(min = 56.dp)
            .padding(horizontal = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            name.ifBlank { "Move ${index + 1}" },
            style = MaterialTheme.typography.bodyLarge,
            color = if (name.isBlank()) c.inkMuted else c.ink,
        )
    }
    if (open) {
        ModalBottomSheet(
            onDismissRequest = { open = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            shape = LockeShapes.sheet,
            containerColor = c.surface,
        ) {
            Column(Modifier.keepScrollInSheet()) {
                MovePickerContent(data, index, moveId, suggestions, level, onPick = { open = false; onChange(it) })
            }
        }
    }
}

/**
 * The scrollable move list of one slot: the Pokémon's own moves, and any move in the game once
 * the player types. Text that matches no move can be kept as written.
 */
@Composable
internal fun MovePickerContent(
    data: GameData,
    index: Int,
    selected: String,
    suggestions: List<MoveSuggestion>,
    level: Int?,
    onPick: (String) -> Unit,
) {
    val c = Locke.colors
    var query by rememberSaveable { mutableStateOf("") }
    val matches = remember(data, suggestions, query) { MoveSuggestions.search(data, suggestions, query) }
    // A fixed height keeps the sheet still while the list is filtered.
    Column(Modifier.fillMaxWidth().fillMaxHeight(0.85f)) {
        Row(Modifier.fillMaxWidth().padding(start = 16.dp, end = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("Move ${index + 1}", Modifier.weight(1f), style = MaterialTheme.typography.titleLarge)
            if (selected.isNotBlank()) TextButton(onClick = { onPick("") }) { Text("Remove move", color = c.berry) }
        }
        OutlinedTextField(
            value = query,
            onValueChange = { query = it.take(20) },
            label = { Text("Search any move") },
            singleLine = true,
            shape = LockeShapes.field,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
        )
        MoveColumnHeads()
        LazyColumn(Modifier.fillMaxWidth().weight(1f)) {
            items(matches, key = { it.move.id }) { s ->
                MoveRow(
                    s.move.id,
                    data,
                    Modifier
                        .clickable { onPick(s.move.id) }
                        .background(if (s.move.id == selected) c.leafSoft else c.surface),
                    // Moves still ahead of the Pokémon's level are drawn quieter.
                    dimmed = s.level != null && level != null && s.level > level,
                    note = s.methods.ifEmpty { null },
                )
            }
            if (matches.isEmpty()) {
                item {
                    TextButton(onClick = { onPick(query.trim()) }, modifier = Modifier.padding(horizontal = 8.dp)) {
                        Text("Use \"${query.trim()}\"", color = c.leaf)
                    }
                }
            }
            item { Column(Modifier.navigationBarsPadding().padding(bottom = 16.dp)) {} }
        }
    }
}
