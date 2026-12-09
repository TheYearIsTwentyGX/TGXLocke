package com.twentygx.tgxlocke.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.ui.theme.Locke

/**
 * The lockout warning's mark: a gold triangle, point up, like a road sign seen small.
 * Its shape carries the meaning, so it still reads in greyscale beside a gold line.
 */
@Composable
fun LockoutMark(size: Dp = 10.dp, modifier: Modifier = Modifier) {
    val gold = Locke.colors.gold
    Canvas(modifier.size(size)) {
        val w = this.size.width
        val h = this.size.height
        val path = Path().apply {
            moveTo(w / 2, h * 0.06f)
            lineTo(w, h * 0.94f)
            lineTo(0f, h * 0.94f)
            close()
        }
        drawPath(path, gold)
    }
}

/** A catch that costs nothing: a leaf tick. */
@Composable
fun SafeMark(size: Dp = 10.dp, modifier: Modifier = Modifier) {
    val leaf = Locke.colors.leaf
    Canvas(modifier.size(size)) {
        val m = this.size.minDimension
        val stroke = m * 0.22f
        drawLine(leaf, Offset(m * 0.1f, m * 0.55f), Offset(m * 0.4f, m * 0.85f), stroke, StrokeCap.Round)
        drawLine(leaf, Offset(m * 0.4f, m * 0.85f), Offset(m * 0.92f, m * 0.18f), stroke, StrokeCap.Round)
    }
}

/** The mark and its sentence, top-aligned so a wrapped warning hangs from the triangle. */
@Composable
fun LockoutLine(text: String, modifier: Modifier = Modifier, style: TextStyle = MaterialTheme.typography.bodySmall, maxLines: Int = 3) {
    val c = Locke.colors
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.Top) {
        LockoutMark(modifier = Modifier.padding(top = 4.dp))
        Text(text, style = style, color = c.goldInk, maxLines = maxLines)
    }
}
