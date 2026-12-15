package com.twentygx.tgxlocke.ui.theme

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.PokemonType

/**
 * "Trail map" palette: the ground is a survey-map lichen grey-green, the ink is pine,
 * and colour is spent on meaning (encounter status, the level cap, types), never on
 * decoration. See docs/design.md.
 */
@Immutable
data class LockeColors(
    val ground: Color,
    val surface: Color,
    val surfaceRaised: Color,
    val ink: Color,
    val inkMuted: Color,
    val line: Color,
    val lineStrong: Color,
    val leaf: Color,
    val onLeaf: Color,
    val leafSoft: Color,
    val tide: Color,
    val ochre: Color,
    val gold: Color,
    val goldInk: Color,
    val berry: Color,
    val onBerry: Color,
    val slate: Color,
    val isDark: Boolean,
) {
    fun status(status: EncounterStatus?): Color = when (status) {
        null -> inkMuted
        EncounterStatus.CAPTURED -> leaf
        EncounterStatus.RECEIVED -> tide
        EncounterStatus.TRADED -> ochre
        EncounterStatus.SHINY -> gold
        EncounterStatus.MISSED -> slate
        EncounterStatus.DEAD -> berry
        EncounterStatus.TRASH -> slate
    }
}

val LightLocke = LockeColors(
    ground = Color(0xFFECF0EA),
    surface = Color(0xFFF7F9F5),
    surfaceRaised = Color(0xFFFFFFFF),
    ink = Color(0xFF13251C),
    inkMuted = Color(0xFF55665B),
    line = Color(0xFFC9D3CB),
    lineStrong = Color(0xFF13251C),
    leaf = Color(0xFF2E7A4C),
    onLeaf = Color(0xFFFFFFFF),
    leafSoft = Color(0xFFD3EBD9),
    tide = Color(0xFF2A6A8E),
    ochre = Color(0xFF9A5B22),
    gold = Color(0xFFD4A21C),
    goldInk = Color(0xFF7D5A00),
    berry = Color(0xFFB0263F),
    onBerry = Color(0xFFFFFFFF),
    slate = Color(0xFF7C877F),
    isDark = false,
)

val DarkLocke = LockeColors(
    ground = Color(0xFF0D1712),
    surface = Color(0xFF15211A),
    surfaceRaised = Color(0xFF1D2B23),
    ink = Color(0xFFE1EBE3),
    inkMuted = Color(0xFF9AAB9F),
    line = Color(0xFF2E3E34),
    lineStrong = Color(0xFFE1EBE3),
    leaf = Color(0xFF7DD29A),
    onLeaf = Color(0xFF0A2614),
    leafSoft = Color(0xFF1F3D2A),
    tide = Color(0xFF82C2E3),
    ochre = Color(0xFFE0A46A),
    gold = Color(0xFFEBC35C),
    goldInk = Color(0xFFEBC35C),
    berry = Color(0xFFF28196),
    onBerry = Color(0xFF3D0614),
    slate = Color(0xFF7F8C84),
    isDark = true,
)

val LocalLockeColors = staticCompositionLocalOf { LightLocke }

/** Type colours, tuned to sit on the lichen and pine grounds rather than the games' saturated set. */
fun PokemonType.color(dark: Boolean): Color {
    val c = when (this) {
        PokemonType.NORMAL -> 0xFF9A9A80
        PokemonType.FIRE -> 0xFFD8672F
        PokemonType.WATER -> 0xFF3F7FC9
        PokemonType.GRASS -> 0xFF4C9A3E
        PokemonType.ELECTRIC -> 0xFFD9AE1E
        PokemonType.ICE -> 0xFF5DB7B5
        PokemonType.FIGHTING -> 0xFFB23A2E
        PokemonType.POISON -> 0xFF8E4C9A
        PokemonType.GROUND -> 0xFFC29A4F
        PokemonType.FLYING -> 0xFF7F8FD6
        PokemonType.PSYCHIC -> 0xFFD8507A
        PokemonType.BUG -> 0xFF8DA22A
        PokemonType.ROCK -> 0xFFA48F3C
        PokemonType.GHOST -> 0xFF5E5191
        PokemonType.DRAGON -> 0xFF5B3EC4
        PokemonType.DARK -> 0xFF5C4A3E
        PokemonType.STEEL -> 0xFF8C98A8
        PokemonType.FAIRY -> 0xFFD47FA6
    }
    val base = Color(c)
    return if (dark) base.copy(alpha = 1f).let { lerpToward(it, Color.White, 0.18f) } else base
}

private fun lerpToward(a: Color, b: Color, t: Float) = Color(
    red = a.red + (b.red - a.red) * t,
    green = a.green + (b.green - a.green) * t,
    blue = a.blue + (b.blue - a.blue) * t,
    alpha = 1f,
)
