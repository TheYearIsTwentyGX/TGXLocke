package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.Species

/** The real LeafGreen data (the shared fixture): real stats, moves, bosses and Gen 3 type chart. */
object RealBattleData {
    val game: GameData get() = data

    fun species(id: String): Species = game.species(id) ?: error("no species $id")
    fun move(id: String): Move = game.move(id) ?: error("no move $id")
}
