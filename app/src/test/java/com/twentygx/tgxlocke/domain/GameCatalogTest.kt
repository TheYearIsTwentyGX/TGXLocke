package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.data.json.FileGameDataSource
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameAccent
import com.twentygx.tgxlocke.domain.model.GameCatalog
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.HackInfo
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
        assertEquals(listOf(1, 2, 3, 4, 5, 6, 7, 8, 9, 3), GameCatalog.groups(catalog).filter { it.hasSupported }.map { it.generation })
        // Every group in the picker has at least one game and a title; the hacks have one group, after the playable generations.
        val groups = GameCatalog.groups(catalog)
        assertTrue(groups.all { it.games.isNotEmpty() && (it.title.startsWith("Generation ") || it.hacks) })
        val hacks = groups.single { it.hacks }
        assertEquals("ROM hacks", hacks.title)
        assertEquals(setOf("emerald_imperium", "emerald_imperium_easy", "inclement_emerald", "inclement_emerald_strict",
            "run_and_bun", "emerald_kaizo", "radical_red", "radical_red_hardcore", "unbound", "unbound_difficult", "unbound_insane",
            "renegade_platinum", "renegade_platinum_classic",
            "sacred_gold", "sacred_gold_classic", "storm_silver", "storm_silver_classic", "blaze_black_2_redux", "blaze_black_2_redux_challenge",
            "volt_white_2_redux", "volt_white_2_redux_challenge"), hacks.games.map { it.id.value }.toSet())
        // Unbound, Sacred Gold, Storm Silver and Redux are previews: listed, not playable.
        assertEquals(setOf("unbound", "unbound_difficult", "unbound_insane", "sacred_gold", "sacred_gold_classic", "storm_silver",
            "storm_silver_classic", "blaze_black_2_redux", "blaze_black_2_redux_challenge", "volt_white_2_redux", "volt_white_2_redux_challenge"), hacks.games.filterNot { it.supported }.map { it.id.value }.toSet())
        // A hack is named by its root game, through any variant in between.
        for (h in hacks.games) {
            val root = when {
                h.id.value.startsWith("renegade_platinum") -> "platinum"
                h.id.value.startsWith("radical_red") || h.id.value.startsWith("unbound") -> "firered"
                h.id.value.startsWith("sacred_gold") -> "heartgold"
                h.id.value.startsWith("storm_silver") -> "soulsilver"
                h.id.value.startsWith("blaze_black_2") -> "black_2"
                h.id.value.startsWith("volt_white_2") -> "white_2"
                else -> "emerald"
            }
            assertEquals(h.id.value, byId.getValue(root).name, h.hackOfName)
        }
        assertEquals("incem", byId.getValue("inclement_emerald").nzsav)
        assertTrue(groups.indexOf(hacks) > groups.indexOfLast { !it.hacks && it.hasSupported })
    }

    @Test
    fun `ROM hacks get their own group, named after the original game under any variant`() {
        val emerald = game("emerald", 3)
        val hack = game("hack", 3).copy(hack = HackInfo(GameId("emerald")))
        val hard = game("hack_hard", 3).copy(hack = HackInfo(GameId("hack")))
        val catalog = GameCatalog.build(listOf(reg("emerald", 3), reg("red", 1)), listOf(emerald, hack, hard))
        val groups = GameCatalog.groups(catalog)
        assertEquals(listOf("Generation III", "ROM hacks", "Generation I"), groups.map { it.title })
        assertEquals(listOf("Emerald", "Emerald"), groups[1].games.map { it.hackOfName })
        assertEquals(null, catalog.first { it.id.value == "emerald" }.hackOfName)
    }

    @Test
    fun `a mode of the original game sits with its generation, not with the hacks`() {
        val b2 = game("black_2", 5)
        val challenge = game("black_2_challenge", 5).copy(hack = HackInfo(GameId("black_2"), mode = true))
        val catalog = GameCatalog.build(listOf(reg("black_2", 5, "unova"), reg("black_2_challenge", 5, "unova")), listOf(b2, challenge))
        val groups = GameCatalog.groups(catalog)
        assertEquals(listOf("Generation V"), groups.map { it.title })
        assertEquals(listOf("black_2", "black_2_challenge"), groups.single().games.map { it.id.value })
        assertFalse(catalog.last().isHack)
        assertEquals(null, catalog.last().hackOfName)
        val named = challenge.copy(name = "Black 2 (Challenge Mode)")
        assertEquals("Challenge Mode" to "Black 2", named.modeName to named.nameWithoutMode)
        assertEquals(null to "Black 2", b2.copy(name = "Black 2").let { it.modeName to it.nameWithoutMode })
    }

    @Test
    fun `nuzlocke app game keys come from the registry`() {
        val keys = gameDataRepository.games().filter { it.supported }.mapNotNull { e -> e.nzsav?.let { it to e.id } }.toMap()
        assertEquals(
            mapOf(
                "red" to GameId("red"), "blue" to GameId("blue"), "yel" to GameId("yellow"),
                "ruby" to GameId("ruby"), "saph" to GameId("sapphire"), "em" to GameId("emerald"), "fr" to fireRed, "lg" to leafGreen,
                "gold" to GameId("gold"), "silv" to GameId("silver"), "crys" to GameId("crystal"), "d" to GameId("diamond"), "p" to GameId("pearl"), "pt" to GameId("platinum"),
                "hg" to GameId("heartgold"), "ss" to GameId("soulsilver"),
                "bl" to GameId("black"), "wh" to GameId("white"), "bl2" to GameId("black_2"), "wh2" to GameId("white_2"),
                "x" to GameId("x"), "y" to GameId("y"),
                "sun" to GameId("sun"), "moon" to GameId("moon"), "usun" to GameId("ultra_sun"), "umoon" to GameId("ultra_moon"),
                "sw" to GameId("sword"), "sh" to GameId("shield"),
                "bd" to GameId("brilliant_diamond"), "sp" to GameId("shining_pearl"), "sc" to GameId("scarlet"), "vi" to GameId("violet"),
                "incem" to GameId("inclement_emerald"), "emrunbun" to GameId("run_and_bun"), "radred" to GameId("radical_red"),
                "emkaizo" to GameId("emerald_kaizo"), "radred_hard" to GameId("radical_red_hardcore"),
                "renplat" to GameId("renegade_platinum"),
            ),
            keys,
        )
        assertEquals(keys, NzsavImport.games)
    }
}
