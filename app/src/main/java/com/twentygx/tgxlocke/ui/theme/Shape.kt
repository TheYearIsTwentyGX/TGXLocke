package com.twentygx.tgxlocke.ui.theme

import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Shapes
import androidx.compose.ui.unit.dp

/**
 * Radius follows hierarchy: things you hold (sheets) are the roundest, things you read
 * (panels) are moderate, things you type into are tighter, and markers on the line
 * are circles or capsules. See docs/design.md, "Shape".
 */
object LockeShapes {
    val sheet = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp)
    val panel = RoundedCornerShape(20.dp)
    val slot = RoundedCornerShape(16.dp)
    val field = RoundedCornerShape(12.dp)
    val chip = CircleShape
    val node = CircleShape
}

val LockeMaterialShapes = Shapes(
    extraSmall = RoundedCornerShape(8.dp),
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(20.dp),
    extraLarge = RoundedCornerShape(28.dp),
)
