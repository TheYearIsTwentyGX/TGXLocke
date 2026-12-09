package com.twentygx.tgxlocke.ui.reference

import androidx.compose.runtime.staticCompositionLocalOf

/**
 * How the reference screens (and the places that link to them: the encounter picker,
 * party rows, route rows) open each other. Provided by the nav host; a no-op default
 * keeps previews and screenshot tests free of navigation.
 */
class ReferenceNav(
    /** Opens a species. [slotKey] names the run Pokémon it was opened for, so the screen can say what it learns next. */
    val openSpecies: (speciesId: String, slotKey: String?) -> Unit = { _, _ -> },
    val openLocation: (locationId: String) -> Unit = {},
    val openBoss: (bossId: String) -> Unit = {},
) {
    fun species(id: String) = openSpecies(id, null)
}

val LocalReferenceNav = staticCompositionLocalOf { ReferenceNav() }
