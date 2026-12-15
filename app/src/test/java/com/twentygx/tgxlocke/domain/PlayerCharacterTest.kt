package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.GameId
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Hoenn's player characters: who you play picks the rival (Brendan's rival is May). */
class PlayerCharacterTest {
    private val emerald by lazy { runBlocking { gameDataRepository.load(GameId("emerald")) } }
    private val ruby by lazy { runBlocking { gameDataRepository.load(GameId("ruby")) } }

    private fun rivalName(game: com.twentygx.tgxlocke.domain.model.GameData, bossId: String, starter: String, player: String?): String {
        val variant = game.boss(bossId)!!.teamFor(starter, player)
        return game.trainers.first { it.id == variant.trainerId }.name
    }

    @Test
    fun `the Hoenn games list Brendan and May, FRLG none`() {
        assertEquals(listOf("brendan", "may"), emerald.game.players.map { it.id })
        assertEquals(listOf("Brendan", "May"), ruby.game.players.map { it.name })
        assertTrue(data.game.players.isEmpty())
    }

    @Test
    fun `the player picks the rival, and the starter picks its team`() {
        for (game in listOf(emerald, ruby)) {
            assertEquals("May", rivalName(game, "rival_route_103", "mudkip", "brendan"))
            assertEquals("Brendan", rivalName(game, "rival_route_103", "mudkip", "may"))
        }
        // Emerald's Rustboro rival differs by player: May leads Torkoal, Brendan Slugma.
        val boss = emerald.boss("rival_rustboro")!!
        assertEquals("torkoal", boss.teamFor("torchic", "brendan").party.first().speciesId)
        assertEquals("slugma", boss.teamFor("torchic", "may").party.first().speciesId)
        // Bosses without player variants ignore the player.
        assertEquals(emerald.boss("roxanne")!!.teamFor("torchic"), emerald.boss("roxanne")!!.teamFor("torchic", "may"))
    }

    @Test
    fun `a new Hoenn run defaults to the first player, and the choice is kept`() {
        assertEquals("brendan", newRun(starter = "treecko", game = emerald).player)
        assertEquals("may", RunEdits.create("r", "", emerald.game.id, newRun().ruleset, "treecko", emerald, 1, "may").player)
        assertNull("FRLG runs have no player", newRun().player)
        // An unknown player falls back to the first.
        assertEquals("brendan", RunEdits.create("r", "", emerald.game.id, newRun().ruleset, "treecko", emerald, 1, "red").player)
    }

    @Test
    fun `setPlayer switches the rival team and refuses unknown players`() {
        val run = newRun(starter = "torchic", game = emerald)
        val may = RunEdits.setPlayer(run, "may", emerald, 2).ok()
        assertEquals("may", may.player)
        assertEquals("slugma", emerald.boss("rival_rustboro")!!.teamFor(may.starter, may.player).party.first().speciesId)
        assertTrue(RunEdits.setPlayer(run, "red", emerald, 2) is Edit.Rejected)
        assertTrue(RunEdits.setPlayer(newRun(), "may", data, 2) is Edit.Rejected)
    }

    @Test
    fun `a run saved before players existed loads with no player and sees the first player's rival`() {
        val saved = RunCodec.encode(newRun(starter = "torchic", game = emerald).copy(player = null), 5)
        val field = Regex(""""player"\s*:\s*null\s*,?""")
        val legacy = saved.replace(field, "")
        assertTrue("the old format has no player field", !Regex(""""player"\s*:""").containsMatchIn(legacy))
        val run = RunCodec.decode(legacy)
        assertNull(run.player)
        assertEquals("May", rivalName(emerald, "rival_route_103", "torchic", run.player))
        assertEquals(15, emerald.boss("rival_rustboro")!!.levelCap(run.starter, run.player))
    }
}
