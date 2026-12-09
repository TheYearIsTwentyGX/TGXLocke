package com.twentygx.tgxlocke.ui.route

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.ui.RunActions
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * The top of every run tab: which run this is (tap to switch), and the one number that
 * matters most in a level-capped run, set huge. Without caps, the run's tally instead.
 */
@Composable
fun RunHeader(state: RunState, actions: RunActions, modifier: Modifier = Modifier) {
    val c = Locke.colors
    val run = state.run
    val alive = run.encounters.values.count { it.isAvailable }
    val dead = run.encounters.values.count { it.status == EncounterStatus.DEAD }
    val slots = state.route.sumOf { e -> (e as? RouteEntry.Place)?.slots?.size ?: 0 }
    val open = state.route.sumOf { e ->
        (e as? RouteEntry.Place)?.slots?.count { run.encounter(it.key)?.status == null } ?: 0
    }

    Column(modifier.fillMaxWidth().statusBarsPadding().padding(start = 20.dp, end = 8.dp, top = 12.dp, bottom = 8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(
                Modifier
                    .weight(1f)
                    .clip(LockeShapes.field)
                    .clickable(role = Role.Button, onClickLabel = "Switch run", onClick = actions.switchRun)
                    .padding(vertical = 4.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(run.name, style = MaterialTheme.typography.headlineMedium, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f, fill = false))
                    Icon(Icons.Filled.ArrowDropDown, contentDescription = null, tint = c.inkMuted)
                }
                val attempt = if (run.attempts > 1) ", attempt ${run.attempts}" else ""
                Text("${state.data.game.name}, ${run.ruleset.preset.label}$attempt", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
            }
            IconButton(onClick = actions.runSettings) { Icon(Icons.Filled.Settings, contentDescription = "Run settings", tint = c.inkMuted) }
        }

        val cap = state.nextCap
        if (cap != null) {
            Row(Modifier.padding(top = 14.dp).clickable(role = Role.Button) { actions.openBoss(cap.boss.id) }, verticalAlignment = Alignment.Bottom) {
                Text("${cap.level}", style = MaterialTheme.typography.displayLarge, color = if (c.isDark) c.gold else c.goldInk)
                Column(Modifier.padding(start = 14.dp, bottom = 10.dp)) {
                    Text("Level cap", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
                    Text("${cap.boss.name}, ${state.data.bossSubtitle(cap.boss)}", style = MaterialTheme.typography.titleSmall)
                }
            }
        }
        Text(
            "$alive in play, $dead dead, $open of $slots encounters open",
            style = MaterialTheme.typography.labelMedium,
            color = c.inkMuted,
            modifier = Modifier.padding(top = if (cap == null) 10.dp else 2.dp),
        )
        // The dupes clause makes some catches cost others: how many new encounters are left to win.
        if (run.ruleset.dupes != DupesMode.OFF) {
            val possible = state.lockout.maxEncounters
            Text(
                if (possible == 1) "Up to 1 new encounter still possible" else "Up to $possible new encounters still possible",
                style = MaterialTheme.typography.labelMedium,
                color = c.inkMuted,
            )
        }
        if (run.ruleset.customRules.isNotBlank()) {
            Column(
                Modifier
                    .padding(top = 12.dp, end = 12.dp)
                    .fillMaxWidth()
                    .clip(LockeShapes.slot)
                    .background(c.surface)
                    .padding(horizontal = 14.dp, vertical = 10.dp),
                verticalArrangement = Arrangement.spacedBy(2.dp),
            ) {
                Text("House rules", style = MaterialTheme.typography.labelLarge, color = c.leaf)
                Text(run.ruleset.customRules, style = MaterialTheme.typography.bodySmall, maxLines = 4, overflow = TextOverflow.Ellipsis)
            }
        }
    }
}
