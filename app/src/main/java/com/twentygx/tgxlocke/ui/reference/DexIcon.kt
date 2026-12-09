package com.twentygx.tgxlocke.ui.reference

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.unit.dp

/** The Dex tab's icon: a ring cut by a band with a centre dot, like a ball seen from the side. */
val DexIcon: ImageVector by lazy {
    ImageVector.Builder("Dex", 24.dp, 24.dp, 24f, 24f).apply {
        // Outer ring.
        path(stroke = SolidColor(Color.Black), strokeLineWidth = 2f, fill = null) {
            moveTo(12f, 3f)
            arcToRelative(9f, 9f, 0f, true, true, 0f, 18f)
            arcToRelative(9f, 9f, 0f, true, true, 0f, -18f)
            close()
        }
        // Equator.
        path(stroke = SolidColor(Color.Black), strokeLineWidth = 2f, strokeLineCap = StrokeCap.Butt) {
            moveTo(3f, 12f)
            lineTo(8.5f, 12f)
            moveTo(15.5f, 12f)
            lineTo(21f, 12f)
        }
        // Centre.
        path(fill = SolidColor(Color.Black), pathFillType = PathFillType.NonZero) {
            moveTo(12f, 9.5f)
            arcToRelative(2.5f, 2.5f, 0f, true, true, 0f, 5f)
            arcToRelative(2.5f, 2.5f, 0f, true, true, 0f, -5f)
            close()
        }
    }.build()
}
