package com.twentygx.tgxlocke.data.fake

import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.repo.GameDataRepository

class FakeGameDataRepository : GameDataRepository {
    private val games = mapOf(GameId.LeafGreen to FakeLeafGreen.data)

    override fun games(): List<Game> = games.values.map { it.game }

    override suspend fun load(id: GameId): GameData =
        games[id] ?: throw IllegalArgumentException("No data for game ${id.value}")
}
