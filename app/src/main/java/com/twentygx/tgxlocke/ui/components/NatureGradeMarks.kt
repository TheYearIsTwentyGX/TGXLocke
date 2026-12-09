package com.twentygx.tgxlocke.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.NatureGrade
import com.twentygx.tgxlocke.domain.logic.SpeciesNatureGrade
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/** A grade's colour: leaf for the good ones, goldInk for Poor (a warning), berry for Bad. */
@Composable
fun NatureGrade.color(): Color {
    val c = Locke.colors
    return when (this) {
        NatureGrade.GREAT, NatureGrade.GOOD -> c.leaf
        NatureGrade.NEUTRAL -> c.inkMuted
        NatureGrade.POOR -> c.goldInk
        NatureGrade.BAD -> c.berry
    }
}

/**
 * The grade's mark, so it reads without colour: chevrons pointing up (two for Great, one for
 * Good) or down (one for Poor, two for Bad), and a flat bar for Neutral.
 */
@Composable
fun NatureGradeMark(grade: NatureGrade, modifier: Modifier = Modifier, size: Dp = 12.dp) {
    val color = grade.color()
    Canvas(modifier.size(size)) {
        val m = this.size.minDimension
        val stroke = m * 0.17f
        fun chevron(y: Float, up: Boolean) {
            val tip = if (up) y - m * 0.18f else y + m * 0.18f
            val arms = if (up) y + m * 0.12f else y - m * 0.12f
            drawLine(color, Offset(m * 0.14f, arms), Offset(m * 0.5f, tip), stroke, StrokeCap.Round)
            drawLine(color, Offset(m * 0.5f, tip), Offset(m * 0.86f, arms), stroke, StrokeCap.Round)
        }
        when (grade) {
            NatureGrade.GREAT -> { chevron(m * 0.36f, true); chevron(m * 0.72f, true) }
            NatureGrade.GOOD -> chevron(m * 0.56f, true)
            NatureGrade.NEUTRAL -> drawLine(color, Offset(m * 0.18f, m / 2), Offset(m * 0.82f, m / 2), stroke, StrokeCap.Round)
            NatureGrade.POOR -> chevron(m * 0.44f, false)
            NatureGrade.BAD -> { chevron(m * 0.28f, false); chevron(m * 0.64f, false) }
        }
    }
}

/** The graded chip: mark and word on a light wash of the grade's colour. */
@Composable
fun NatureGradeChip(grade: NatureGrade, modifier: Modifier = Modifier) {
    val color = grade.color()
    Row(
        modifier
            .clip(LockeShapes.chip)
            .background(color.copy(alpha = 0.10f))
            .border(1.dp, color.copy(alpha = 0.45f), LockeShapes.chip)
            .padding(start = 7.dp, end = 10.dp, top = 3.dp, bottom = 3.dp),
        horizontalArrangement = Arrangement.spacedBy(5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        NatureGradeMark(grade, size = 11.dp)
        Text(grade.label, style = MaterialTheme.typography.labelMedium, color = color)
    }
}

/**
 * A nature's grade with its reason. A Pokémon that can still evolve is graded against its final
 * form ("As Alakazam"), and a branching line gets one row per branch ("As Vaporeon", "As Jolteon").
 */
@Composable
fun NatureGradeRows(grade: SpeciesNatureGrade, ownSpeciesId: String?, modifier: Modifier = Modifier) {
    val c = Locke.colors
    Column(modifier, verticalArrangement = Arrangement.spacedBy(8.dp)) {
        grade.branches.forEach { v ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.Top) {
                NatureGradeChip(v.grade, Modifier.widthIn(min = 78.dp))
                Column(Modifier.padding(top = 2.dp)) {
                    if (v.against.id != ownSpeciesId) {
                        Text("As ${v.against.name}", style = MaterialTheme.typography.labelMedium, color = c.ink)
                    }
                    Text(v.reason, style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
            }
        }
    }
}

/** The team card's quiet flag for a Bad nature: the mark and "Bad nature" in berry. */
@Composable
fun BadNatureFlag(natureName: String, modifier: Modifier = Modifier) {
    Row(
        modifier.clearAndSetSemantics { contentDescription = "Bad nature: $natureName" },
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        NatureGradeMark(NatureGrade.BAD, size = 10.dp)
        Text("$natureName, bad nature", style = MaterialTheme.typography.labelSmall, color = Locke.colors.berry)
    }
}
