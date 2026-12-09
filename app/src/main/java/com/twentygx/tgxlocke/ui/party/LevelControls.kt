package com.twentygx.tgxlocke.ui.party

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.border
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.CapCheck
import com.twentygx.tgxlocke.domain.logic.LevelStep
import com.twentygx.tgxlocke.ui.theme.ArchivoCondensed
import com.twentygx.tgxlocke.ui.theme.Locke

/**
 * The quick level button: a ring with "+1". A tap levels up, a long press takes a level back.
 * A step the hard cap refuses is drawn muted; tapping it still says why.
 */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun LevelUpButton(name: String, step: LevelStep?, onLevel: (by: Int) -> Unit, modifier: Modifier = Modifier, size: Dp = 48.dp) {
    val c = Locke.colors
    val haptics = LocalHapticFeedback.current
    val refused = step?.allowed == false
    Box(
        modifier
            .size(size)
            .clip(CircleShape)
            .border(1.5.dp, if (refused) c.line else c.inkMuted, CircleShape)
            .combinedClickable(
                role = Role.Button,
                onClickLabel = "Level up",
                onLongClickLabel = "Level down",
                onClick = {
                    haptics.performHapticFeedback(if (refused) HapticFeedbackType.Reject else HapticFeedbackType.SegmentTick)
                    onLevel(1)
                },
                onLongClick = {
                    haptics.performHapticFeedback(HapticFeedbackType.LongPress)
                    onLevel(-1)
                },
            )
            .semantics { contentDescription = "Level up $name" },
        contentAlignment = Alignment.Center,
    ) {
        Text(
            "+1",
            style = MaterialTheme.typography.titleMedium.copy(fontFamily = ArchivoCondensed, fontWeight = FontWeight(800)),
            color = if (refused) c.inkMuted else c.ink,
        )
    }
}

/** A level as a big condensed numeral, coloured by the cap rule, with "/14" in gold when caps are on. */
@Composable
fun LevelFigure(level: Int?, check: CapCheck, capLevel: Int?, hardCaps: Boolean, big: Boolean = false) {
    val c = Locke.colors
    val color = when {
        capLevel == null -> c.ink
        check == CapCheck.OVER -> if (hardCaps) c.berry else c.goldInk
        check == CapCheck.AT -> c.goldInk
        else -> c.ink
    }
    Row(verticalAlignment = Alignment.Bottom) {
        Text(
            level?.toString() ?: "–",
            style = if (big) MaterialTheme.typography.displayMedium else MaterialTheme.typography.displaySmall,
            color = color,
        )
        if (capLevel != null) {
            Text(
                "/$capLevel",
                style = if (big) MaterialTheme.typography.titleLarge.copy(fontFamily = ArchivoCondensed) else MaterialTheme.typography.labelLarge,
                color = c.goldInk,
                modifier = Modifier.padding(start = 2.dp).semantics { contentDescription = "level cap $capLevel" },
            )
        }
    }
}
