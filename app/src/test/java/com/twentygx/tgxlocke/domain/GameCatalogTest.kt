package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.data.json.FileGameDataSource
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameAccent
import com.twentygx.tgxlocke.domain.model.GameCatalog
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.RegistryGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class GameCatalogTest {
    private fun reg(id: String, gen: Int, region: String = "kanto", accent: GameAccent = GameAccent.LEAF) =
        RegistryGame(id, id.replaceFirstChar(Char::uppercase), gen, region, accent)

    private fun game(id: String, gen: Int, status: GameStatus = GameStatus.COMPLETE) = Game(GameId(id), id.replaceFirstChar(Char::uppercase), "kanto", gen, status)

    @Test
    fun `a bundled complete game is supported, the rest are coming soon`() {
        val catalog = GameCatalog.build(listOf(reg("red", 1), reg("firered", 3), reg("emerald", 3, "hoenn")), listOf(game("firered", 3)))
        assertEquals(
            mapOf("red" to GameStatus.COMING_SOON, "firered" to GameStatus.COMPLETE, "emerald" to GameStatus.COMING_SOON),
            catalog.associate { it.id.value to it.status },
        )
    }

    @Test
    fun `a preview game is not offered`() {
        val catalog = GameCatalog.build(listOf(reg("ruby", 3)), listOf(game("ruby", 3, GameStatus.PREVIEW)))
        assertFalse(catalog.single().supported)
        assertEquals(GameStatus.PREVIEW, catalog.single().status)
    }

    @Test
    fun `a complete game the registry lacks still appears, under its generation`() {
        val catalog = GameCatalog.build(listOf(reg("red", 1)), listOf(game("crystal", 2)))
        val crystal = catalog.first { it.id.value == "crystal" }
        assertTrue(crystal.supported)
        assertEquals(2, crystal.generation)
        assertEquals(GameAccent.SLATE, crystal.accent)
        assertEquals("Pokémon Crystal", crystal.fullName)
    }

    @Test
    fun `groups run by generation, playable ones first, registry order inside`() {
        val catalog = GameCatalog.build(
            listOf(reg("red", 1), reg("gold", 2, "johto"), reg("emerald", 3, "hoenn"), reg("firered", 3), reg("leafgreen", 3), reg("diamond", 4, "sinnoh")),
            listOf(game("firered", 3), game("leafgreen", 3)),
        )
        val groups = GameCatalog.groups(catalog)
        assertEquals(listOf(3, 1, 2, 4), groups.map { it.generation })
        assertEquals(listOf("emerald", "firered", "leafgreen"), groups.first().games.map { it.id.value })
        assertEquals("Generation III", groups.first().title)
        assertEquals("Kanto and Hoenn", groups.first().regions)
        assertEquals(listOf("firered", "leafgreen", "emerald"), groups.first().ordered.map { it.id.value })
        assertEquals("Generation IV", groups.last().title)
    }

    @Test
    fun `a game names its pair from the catalog, else a tidied id`() {
        val fr = game("firered", 3).copy(counterpart = GameId("leafgreen"))
        val catalog = GameCatalog.build(listOf(reg("firered", 3), reg("leafgreen", 3)), listOf(fr, game("leafgreen", 3)))
        val firered = catalog.first { it.id.value == "firered" }
        assertEquals("Leafgreen", firered.counterpartName)
        assertEquals("Leafgreen", firered.nameOf("leafgreen"))
        assertEquals("Heart Gold", firered.nameOf("heart_gold"))
    }

    @Test
    fun `the real catalog lists FireRed and LeafGreen as supported, and every registry game with no data as coming soon`() {
        val catalog = gameDataRepository.games()
        val byId = catalog.associateBy { it.id.value }
        assertTrue(byId.getValue("firered").supported && byId.getValue("leafgreen").supported)
        assertEquals(GameAccent.OCHRE, byId.getValue("firered").accent)
        assertEquals("fr", byId.getValue("firered").nzsav)
        val withData = FileGameDataSource(dataDir).list("games").toSet()
        catalog.filter { it.id.value !in withData }.forEach { assertEquals(it.id.value, GameStatus.COMING_SOON, it.status) }
        // Every bundled game is in the catalog; the picker groups put the supported generations first, oldest first.
        assertTrue(withData.all { it in byId })
        assertEquals(listOf(2, 3), GameCatalog.groups(catalog).filter { it.hasSupported }.map { it.generation })
        // Every generation in the picker has at least one game and a title.
        assertTrue(GameCatalog.groups(catalog).all { it.games.isNotEmpty() && it.title.startsWith("Generation ") })
    }

    @Test
    fun `nuzlocke app game keys come from the registry`() {
        val keys = gameDataRepository.games().filter { it.supported }.mapNotNull { e -> e.nzsav?.let { it to e.id } }.toMap()
        assertEquals(
            mapOf(
                "ruby" to GameId("ruby"), "saph" to GameId("sapphire"), "em" to GameId("emerald"), "fr" to fireRed, "lg" to leafGreen,
                "gold" to GameId("gold"), "silv" to GameId("silver"), "crys" to GameId("crystal"),
            ),
            keys,
        )
        assertEquals(keys, NzsavImport.games)
    }
}
