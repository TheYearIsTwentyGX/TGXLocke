package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunImportException
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class NzsavImportTest {
    private val text = javaClass.getResourceAsStream("/nzsav/first-nuzlocke.nzsav")!!.readBytes().decodeToString()
    private val result by lazy { NzsavImport.import(text, data, "imported", now = 99) }
    private val run get() = result.run

    @Test
    fun `the save is recognised and is for LeafGreen`() {
        assertTrue(NzsavImport.looksLikeNzsav(text))
        assertEquals(leafGreen, NzsavImport.gameOf(text))
    }

    @Test
    fun `every place and species in the save maps, so nothing is reported`() {
        assertEquals(emptyList<String>(), result.report)
        assertEquals(
            setOf(
                RouteBuilder.STARTER_KEY, "route_1", "route_2", "viridian_forest", "route_3", "route_4", "mt_moon",
                "route_24", "route_25", "route_5", "route_11", "digletts_cave", "cerulean_city",
            ),
            run.encounters.keys,
        )
        assertTrue(run.customLocations.isEmpty())
    }

    @Test
    fun `meta, starter and encounters carry over`() {
        assertEquals("First Nuzlocke", run.name)
        assertEquals(leafGreen, run.gameId)
        assertEquals(1, run.attempts)
        assertEquals("bulbasaur", run.starter)
        assertEquals("ivysaur", run.encounter(RouteBuilder.STARTER_KEY)!!.speciesId)
        val kadabra = run.encounter("route_25")!!
        assertEquals("kadabra", kadabra.speciesId)
        assertEquals("TP USA", kadabra.nickname)
        assertEquals(EncounterStatus.CAPTURED, run.encounter("route_11")!!.status)
        assertEquals("sandshrew", run.encounter("route_11")!!.speciesId)
    }

    @Test
    fun `a death keeps its cause and opponent`() {
        val geodude = run.encounter("mt_moon")!!
        assertEquals(EncounterStatus.DEAD, geodude.status)
        val death = geodude.death!!
        assertEquals(DeathCause.BOSS, death.cause)
        assertEquals("rival_cerulean", death.bossId)
        assertEquals("Blue", death.opponentName)
        assertEquals("squirtle", death.opponentSpeciesId)
        // nuzlocke.app's template placeholders are not carried over.
        assertEquals("", death.epitaph)
    }

    @Test
    fun `the team and boss wins carry over`() {
        assertEquals(listOf("starter", "route_1", "route_2", "viridian_forest", "route_25", "cerulean_city"), run.team)
        assertEquals(
            setOf("brock", "misty", "lt_surge", "rival_oaks_lab", "rival_route_22_early", "rival_cerulean", "rival_ss_anne"),
            run.victories.keys,
        )
        assertEquals(listOf("starter", "route_1", "viridian_forest"), run.victories.getValue("brock").teamSlotKeys)
    }

    @Test
    fun `the journal is rebuilt and ends with the import`() {
        val last = run.journal.last()
        assertEquals(JournalKind.IMPORTED, last.kind)
        assertEquals("Imported from nuzlocke.app", Journal.describe(last, data))
        assertTrue(run.journal.any { it.kind == JournalKind.DIED && it.slotKey == "mt_moon" })
        assertTrue(run.attemptHistory.isEmpty()) // one attempt: nothing finished yet
    }

    @Test
    fun `the settings digits become the ruleset`() {
        // "01110100": permadeath off, suggestions on, dupes highlight, gym caps, no team caps, nicknames on, misses not dupes.
        val rules = run.ruleset
        assertFalse(rules.permadeath)
        assertTrue(rules.encounterSuggestions)
        assertEquals(DupesMode.HIGHLIGHT, rules.dupes)
        assertEquals(LevelCapScope.GYMS, rules.levelCaps)
        assertFalse(rules.teamSizeCap)
        assertTrue(rules.nicknameClause)
        assertFalse(rules.missedCountAsDupes)
    }

    @Test
    fun `nuzlocke app spellings map onto ours`() {
        assertEquals("nidoran_f", NzsavImport.speciesId("nidoranf", data))
        assertEquals("mr_mime", NzsavImport.speciesId("mrmime", data))
        assertEquals("farfetchd", NzsavImport.speciesId("farfetchd", data))
        assertEquals(EncounterStatus.SHINY, NzsavImport.status(6))
        assertEquals(EncounterStatus.TRASH, NzsavImport.status(7))
        assertEquals("giovanni_silph_co", NzsavImport.bossId("g2", data))
        assertEquals("rival_route_22_late", NzsavImport.bossId("r7", data))
        assertEquals("lance", NzsavImport.bossId("e4", data))
        assertEquals("champion", NzsavImport.bossId("c", data))
        assertEquals("giovanni_viridian_gym", NzsavImport.bossId("8", data))
    }

    @Test
    fun `unknown places become custom places and are reported`() {
        val save = """
            {"__meta":{"name":"Odd","game":"lg","settings":"01110100"},
             "Vermillion City":{"pokemon":"krabby","status":1,"location":"Vermillion City"},
             "Route 99":{"pokemon":"pikachu","status":4,"location":"Route 99"},
             "Route 17":{"pokemon":"missingno","status":1,"location":"Route 17"},
             "abc":{"pokemon":"eevee","status":2,"location":"abc"},
             "__custom":[{"type":"custom","name":"Celadon Mansion","id":"abc","index":30}],
             "__teams":[{"id":"x9","name":"Mystery","team":[]}]}
        """.trimIndent()
        val result = NzsavImport.import(save, data, "odd", now = 1)
        val run = result.run
        assertEquals("krabby", run.encounter("vermilion_city")!!.speciesId)
        assertEquals(EncounterStatus.MISSED, run.encounter("nzsav:Route 99")!!.status)
        assertEquals("eevee", run.encounter("nzsav:abc")!!.speciesId)
        assertNull(run.encounter("route_17")!!.speciesId)
        assertEquals(setOf("Route 99", "Celadon Mansion"), run.customLocations.map { it.name }.toSet())
        assertEquals(3, result.report.size)
        assertTrue(result.report.any { it.startsWith("Route 99:") })
        assertTrue(result.report.any { it.startsWith("Route 17:") && "Missingno" in it })
        assertTrue(result.report.any { it.startsWith("Mystery:") })
        // Custom places land on the route line.
        val ids = RouteBuilder.build(run, data).map { it.id }
        assertTrue("nzsav:Route 99" in ids && "nzsav:abc" in ids)
    }

    @Test
    fun `saves for other games are refused with a reason`() {
        val e = assertThrows(RunImportException::class.java) { NzsavImport.gameOf("""{"__meta":{"game":"c"}}""") }
        assertTrue(e.message!!.contains("cannot import nuzlocke.app saves for this game"))
        assertEquals(GameId("emerald"), NzsavImport.gameOf("""{"__meta":{"game":"em"}}"""))
        assertThrows(RunImportException::class.java) { NzsavImport.gameOf("not json") }
    }

    @Test
    fun `a FireRed save is for FireRed and maps onto FireRed's data`() {
        val fr = text.replace("\"game\":\"lg\"", "\"game\":\"fr\"")
        assertEquals(fireRed, NzsavImport.gameOf(fr))
        val imported = NzsavImport.import(fr, frData, "fr-import", now = 1)
        assertEquals(fireRed, imported.run.gameId)
        assertEquals(run.encounters.keys, imported.run.encounters.keys)
        // Ekans, not Sandshrew, is what FireRed's Route 11 holds: the save's Sandshrew is a dex species but not on this route.
        assertEquals("sandshrew", imported.run.encounter("route_11")!!.speciesId)
        assertTrue(imported.report.none { it.contains("LeafGreen") })
    }
}
