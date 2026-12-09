package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause

object Epitaphs {
    /** A plain default epitaph the player can rewrite. */
    fun generate(name: String, death: Death, opponentSpecies: String?): String = "$name. ${how(death, opponentSpecies)}"

    /** How it ended, as a sentence without the Pokémon's name: "Fell to Brock's Onix at Pewter City, level 12." */
    fun how(death: Death, opponentSpecies: String?): String {
        val foe = listOfNotNull(
            death.opponentName.takeIf { it.isNotBlank() }?.let { if (opponentSpecies != null) "$it's" else it },
            opponentSpecies,
        ).joinToString(" ")
        val how = when (death.cause) {
            DeathCause.BOSS, DeathCause.TRAINER -> if (foe.isNotEmpty()) "Fell to $foe" else "Fell in battle"
            DeathCause.WILD -> if (opponentSpecies != null) "Fell to a wild $opponentSpecies" else "Fell to a wild Pokémon"
            DeathCause.OTHER -> "Lost"
        }
        val where = death.locationName.takeIf { it.isNotBlank() }?.let { " at $it" }.orEmpty()
        val level = death.level?.let { ", level $it" }.orEmpty()
        return "$how$where$level."
    }
}
