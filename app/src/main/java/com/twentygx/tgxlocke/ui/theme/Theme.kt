package com.twentygx.tgxlocke.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.ReadOnlyComposable
import com.twentygx.tgxlocke.domain.model.ThemeMode

/** The app's colours beyond Material's roles. Use this for status, line and cap colours. */
object Locke {
    val colors: LockeColors
        @Composable @ReadOnlyComposable get() = LocalLockeColors.current
}

@Composable
fun TgxLockeTheme(mode: ThemeMode = ThemeMode.SYSTEM, content: @Composable () -> Unit) {
    val dark = when (mode) {
        ThemeMode.SYSTEM -> isSystemInDarkTheme()
        ThemeMode.LIGHT -> false
        ThemeMode.DARK -> true
    }
    val c = if (dark) DarkLocke else LightLocke
    val scheme = if (dark) {
        darkColorScheme(
            primary = c.leaf, onPrimary = c.onLeaf, primaryContainer = c.leafSoft, onPrimaryContainer = c.ink,
            secondary = c.tide, onSecondary = c.ground, tertiary = c.gold, onTertiary = c.ground,
            error = c.berry, onError = c.onBerry,
            background = c.ground, onBackground = c.ink, surface = c.surface, onSurface = c.ink,
            surfaceVariant = c.surfaceRaised, onSurfaceVariant = c.inkMuted,
            surfaceContainerLowest = c.ground, surfaceContainerLow = c.surface, surfaceContainer = c.surface,
            surfaceContainerHigh = c.surfaceRaised, surfaceContainerHighest = c.surfaceRaised,
            outline = c.inkMuted, outlineVariant = c.line, inverseSurface = c.ink, inverseOnSurface = c.ground,
        )
    } else {
        lightColorScheme(
            primary = c.leaf, onPrimary = c.onLeaf, primaryContainer = c.leafSoft, onPrimaryContainer = c.ink,
            secondary = c.tide, onSecondary = c.surfaceRaised, tertiary = c.goldInk, onTertiary = c.surfaceRaised,
            error = c.berry, onError = c.onBerry,
            background = c.ground, onBackground = c.ink, surface = c.surface, onSurface = c.ink,
            surfaceVariant = c.surfaceRaised, onSurfaceVariant = c.inkMuted,
            surfaceContainerLowest = c.surfaceRaised, surfaceContainerLow = c.surface, surfaceContainer = c.surface,
            surfaceContainerHigh = c.surfaceRaised, surfaceContainerHighest = c.surfaceRaised,
            outline = c.inkMuted, outlineVariant = c.line, inverseSurface = c.ink, inverseOnSurface = c.ground,
        )
    }
    val reduced = rememberReducedMotion()
    CompositionLocalProvider(LocalLockeColors provides c, LocalReducedMotion provides reduced) {
        MaterialTheme(colorScheme = scheme, typography = LockeTypography, shapes = LockeMaterialShapes) {
            // Text outside a Surface would otherwise fall back to black, unreadable in dark mode.
            CompositionLocalProvider(LocalContentColor provides c.ink, content = content)
        }
    }
}
