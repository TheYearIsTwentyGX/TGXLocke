package com.twentygx.tgxlocke.ui.bosses

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.TextButton
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.ui.RunActions
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.route.RunHeader
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * Every boss in the run's order, each with the level it caps at. In a game whose story is free
 * (Scarlet and Violet), "Reorder" puts up and down arrows on each row, which move the boss
 * through [StoryOrder] ([onEdit] applies the edit; a refusal shows as a snackbar).
 */
@Composable
fun BossesTab(
    state: RunState,
    padding: PaddingValues,
    actions: RunActions,
    onEdit: ((block: (Run, Long) -> Edit) -> Unit)? = null,
    startReordering: Boolean = false,
) {
    val c = Locke.colors
    var group by rememberSaveable { mutableStateOf<BossGroup?>(null) }
    val canReorder = state.data.game.freeOrder && onEdit != null
    var reordering by rememberSaveable { mutableStateOf(startReordering) }
    val all = LevelCaps.progression(state.run, state.data)
    val bosses = all.filter { group == null || it.group == group }
    val visibleKeys = bosses.map { StoryOrder.bossKey(it.id) }

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = padding.calculateBottomPadding() + 24.dp)) {
        item(key = "header") { RunHeader(state, actions) }
        item(key = "groups") {
            Row(
                Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 12.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                if (canReorder) FilterPill(if (reordering) "Done" else "Reorder", reordering, onClick = { reordering = !reordering })
                FilterPill("Every boss", group == null, onClick = { group = null })
                all.map { it.group }.distinct().forEach { g -> FilterPill(g.labelIn(state.data.game), group == g, onClick = { group = g }) }
            }
        }
        if (canReorder && reordering) {
            item(key = "reorder") {
                Row(
                    Modifier.fillMaxWidth().padding(start = 16.dp, end = 4.dp, bottom = 4.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        if (StoryOrder.isCustom(state.run)) "Your own order. The level cap follows it."
                        else "The recommended order. Move a boss to plan your own; the level cap follows it.",
                        style = MaterialTheme.typography.bodySmall,
                        color = c.inkMuted,
                        modifier = Modifier.weight(1f),
                    )
                    if (StoryOrder.isCustom(state.run)) {
                        TextButton(onClick = { onEdit?.invoke { r, now -> Edit.Ok(StoryOrder.reset(r, now)) } }) { Text("Back to recommended") }
                    }
                }
            }
        }
        items(bosses, key = { it.id }) { boss ->
            val beaten = boss.id in state.run.victories
            val isNext = state.nextCap?.boss?.id == boss.id
            val team = boss.teamFor(state.run)
            Row(
                Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 4.dp)
                    .clip(LockeShapes.slot)
                    .background(if (isNext) c.gold.copy(alpha = if (c.isDark) 0.16f else 0.2f) else c.surface)
                    .clickable { actions.openBoss(boss.id) }
                    .heightIn(min = 84.dp)
                    .padding(horizontal = 16.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    "${boss.levelCap(state.run)}",
                    style = MaterialTheme.typography.displayMedium,
                    color = when {
                        beaten -> c.inkMuted
                        isNext -> if (c.isDark) c.gold else c.goldInk
                        else -> c.ink
                    },
                    modifier = Modifier.width(64.dp),
                )
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(boss.name, style = MaterialTheme.typography.titleLarge)
                    Text(
                        listOfNotNull(
                            state.data.bossSubtitle(boss),
                            boss.teamsFor(state.run).size.takeIf { it > 1 }?.let { "$it possible teams" },
                            if (beaten) "beaten" else null,
                        ).joinToString(", "),
                        style = MaterialTheme.typography.bodySmall,
                        color = if (beaten) c.leaf else c.inkMuted,
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        team.party.forEach { p -> DexToken(state.data.species(p.speciesId), size = 24.dp, dimmed = beaten) }
                    }
                }
                if (canReorder && reordering) {
                    val key = StoryOrder.bossKey(boss.id)
                    if (StoryOrder.canMove(state.data, key)) {
                        Column {
                            IconButton(onClick = { onEdit?.invoke { r, now -> StoryOrder.step(r, state.data, visibleKeys, key, up = true, now) } }) {
                                Icon(Icons.Filled.KeyboardArrowUp, contentDescription = "Move ${boss.name} up")
                            }
                            IconButton(onClick = { onEdit?.invoke { r, now -> StoryOrder.step(r, state.data, visibleKeys, key, up = false, now) } }) {
                                Icon(Icons.Filled.KeyboardArrowDown, contentDescription = "Move ${boss.name} down")
                            }
                        }
                    }
                }
            }
        }
    }
}
