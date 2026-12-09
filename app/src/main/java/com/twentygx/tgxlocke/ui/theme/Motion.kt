package com.twentygx.tgxlocke.ui.theme

import android.provider.Settings
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.platform.LocalContext

/**
 * Motion answers the player: the one signature moment is the "stamp" when an
 * encounter is logged (the node springs in with a slight overshoot). Everything else
 * is a short, quiet transition. See docs/design.md, "Motion".
 */
object LockeMotion {
    val Emphasized = CubicBezierEasing(0.2f, 0f, 0f, 1f)
    const val SHORT = 160
    const val MEDIUM = 260

    fun <T> stamp() = spring<T>(dampingRatio = 0.42f, stiffness = Spring.StiffnessMediumLow)
    fun <T> settle() = spring<T>(dampingRatio = Spring.DampingRatioNoBouncy, stiffness = Spring.StiffnessMedium)
    fun <T> quick() = tween<T>(SHORT, easing = Emphasized)
    fun <T> medium() = tween<T>(MEDIUM, easing = Emphasized)
}

/** True when the system's animator scale is 0 (Remove animations): motion is skipped. */
val LocalReducedMotion = staticCompositionLocalOf { false }

@Composable
fun rememberReducedMotion(): Boolean {
    val context = LocalContext.current
    return remember(context) {
        Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f
    }
}
