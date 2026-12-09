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
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Fill
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.ui.theme.Locke

/**
 * The lockout warning's mark: a gold triangle, point up, like a road sign seen small.
 * Its shape carries the meaning, so it still reads in greyscale beside a gold line.
 * Hollow is the lesser warning: the catch thins a shared pool but empties no place.
 */
@Composable
fun LockoutMark(size: Dp = 10.dp, modifier: Modifier = Modifier, hollow: Boolean = false) {
    val gold = Locke.colors.gold
    Canvas(modifier.size(size)) {
        val w = this.size.width
        val h = this.size.height
        val stroke = if (hollow) w * 0.15f else 0f
        val path = Path().apply {
            moveTo(w / 2, h * 0.06f + stroke)
            lineTo(w - stroke, h * 0.94f - stroke / 2)
            lineTo(stroke, h * 0.94f - stroke / 2)
            close()
        }
        drawPath(path, gold, style = if (hollow) Stroke(stroke, join = StrokeJoin.Round) else Fill)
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
fun LockoutLine(text: String, modifier: Modifier = Modifier, style: TextStyle = MaterialTheme.typography.bodySmall, maxLines: Int = 3, hollow: Boolean = false) {
    val c = Locke.colors
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.Top) {
        LockoutMark(modifier = Modifier.padding(top = 4.dp), hollow = hollow)
        Text(text, style = style, color = c.goldInk, maxLines = maxLines)
    }
}

/** The pool warning: as quiet as the row's other notes, with the hollow mark. */
@Composable
fun PoolLockoutLine(text: String, modifier: Modifier = Modifier) {
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.Top) {
        LockoutMark(size = 9.dp, modifier = Modifier.padding(top = 3.dp), hollow = true)
        Text(text, style = MaterialTheme.typography.labelSmall, color = Locke.colors.inkMuted, maxLines = 2)
    }
}
