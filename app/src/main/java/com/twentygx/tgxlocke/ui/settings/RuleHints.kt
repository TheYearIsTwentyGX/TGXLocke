package com.twentygx.tgxlocke.ui.settings

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * The game's advice for choosing rules ([com.twentygx.tgxlocke.domain.model.Game.ruleHints]): a quiet panel
 * of plain sentences next to the ruleset. They are hints, so nothing here is a toggle and nothing is enforced.
 */
@Composable
fun RuleHints(hints: List<String>, modifier: Modifier = Modifier) {
    if (hints.isEmpty()) return
    val c = Locke.colors
    Column(
        modifier
            .padding(horizontal = 20.dp, vertical = 8.dp)
            .fillMaxWidth()
            .clip(LockeShapes.slot)
            .background(c.surface)
            .padding(horizontal = 14.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text("Worth knowing in this game", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
        hints.forEach { Text(it, style = MaterialTheme.typography.bodySmall, color = c.ink) }
    }
}
