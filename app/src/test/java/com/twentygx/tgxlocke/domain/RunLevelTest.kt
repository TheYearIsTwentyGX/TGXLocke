package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.CapCheck
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.Epitaphs
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteFilter
import com.twentygx.tgxlocke.domain.logic.RouteFilters
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.RunImportException
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.RulesetPreset
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class LevelCapsTest {
    @Test
    fun `caps off means no cap`() {
        assertNull(LevelCaps.next(newRun(), data))
    }

    @Test
    fun `gyms scope skips rivals and the evil team`() {
        val run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS))
        val cap = LevelCaps.next(run, data)!!
        assertEquals("brock", cap.boss.id)
        assertEquals(14, cap.level)
    }

    @Test
    fun `gyms and rival includes the rival fights but not optional ones`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS_AND_RIVAL))
        assertEquals("rival_oaks_lab", LevelCaps.next(run, data)!!.boss.id)
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 2)
        // The early Route 22 rival is optional, so Brock sets the cap next.
        assertEquals("brock", LevelCaps.next(run, data)!!.boss.id)
    }

    @Test
    fun `beating a boss moves the cap to the next one in scope`() {
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING))
        listOf("rival_oaks_lab", "brock").forEach { run = RunEdits.beatBoss(run, it, 2) }
        assertEquals("rival_cerulean", LevelCaps.next(run, data)!!.boss.id)
        run = RunEdits.beatBoss(run, "rival_cerulean", 3)
        assertEquals("misty", LevelCaps.next(run, data)!!.boss.id)
    }

    @Test
    fun `beating a boss records the team used`() {
        val run = RunEdits.beatBoss(newRun(), "brock", 5)
        assertEquals(listOf(RouteBuilder.STARTER_KEY), run.victories["brock"]!!.teamSlotKeys)
    }

    @Test
    fun `cap check compares against the cap`() {
        val cap = LevelCaps.next(newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS)), data)
        assertEquals(CapCheck.UNDER, LevelCaps.check(13, cap))
        assertEquals(CapCheck.AT, LevelCaps.check(14, cap))
        assertEquals(CapCheck.OVER, LevelCaps.check(15, cap))
        assertEquals(CapCheck.UNDER, LevelCaps.check(null, cap))
    }

    @Test
    fun `rival caps follow the starter`() {
        val rival = data.boss("rival_cerulean")!!
        val grass = newRun(starter = "bulbasaur")
        assertEquals(18, rival.levelCap(grass.starter))
        // The player's Bulbasaur means the rival brings Charmander's line.
        assertTrue(rival.teamFor(grass.starter).party.any { data.familyOf(it.speciesId) == "charmander" })
    }
}

class RulesetTest {
    @Test
    fun `editing a preset relabels it custom, and matching a preset relabels it back`() {
        val custom = Ruleset.Nuzlocke.edit { copy(fishingPerRod = true) }
        assertEquals(RulesetPreset.CUSTOM, custom.preset)
        assertEquals(RulesetPreset.NUZLOCKE, custom.edit { copy(fishingPerRod = false) }.preset)
        val hardcore = custom.edit { Ruleset.Hardcore.copy(customRules = "No Pokémon Centers") }
        assertEquals(RulesetPreset.HARDCORE, hardcore.preset)
    }

    @Test
    fun `choosing a preset keeps the house rules`() {
        val rs = Ruleset.Nuzlocke.copy(customRules = "No healing items")
        val hard = Ruleset.forPreset(RulesetPreset.HARDCORE, rs)
        assertEquals("No healing items", hard.customRules)
        assertEquals(DupesMode.HIDE, hard.dupes)
        assertEquals(LevelCapScope.EVERYTHING, hard.levelCaps)
    }
}

class RouteFiltersTest {
    private val run = newRun()
        .let { EncounterEdits.log(it, "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok() }
        .let { EncounterEdits.log(it, "route_22", "rattata", null, 3).ok() }
        .let { EncounterEdits.log(it, "route_2", "weedle", EncounterStatus.MISSED, 4).ok() }
        .let { EncounterEdits.update(it, "route_1", 5) { e -> e.copy(nickname = "Sky") }.ok() }
    private val entries = RouteBuilder.build(run, data)

    private fun ids(filter: RouteFilter, group: BossGroup? = null, query: String = "") =
        RouteFilters.apply(entries, run, data, filter, group, query).map { it.id }

    @Test
    fun `planned and missed find the right places`() {
        assertEquals(listOf("route_22"), ids(RouteFilter.PLANNED))
        assertEquals(listOf("route_2"), ids(RouteFilter.MISSED))
    }

    @Test
    fun `upcoming hides places and bosses already dealt with`() {
        val upcoming = ids(RouteFilter.UPCOMING)
        assertTrue("route_1" !in upcoming)
        assertTrue("route_22" in upcoming)
        assertTrue("boss:brock" in upcoming)
    }

    @Test
    fun `bosses filter by group`() {
        val leaders = listOf("brock", "misty", "lt_surge", "erika", "koga", "sabrina", "blaine", "giovanni_viridian_gym")
        assertEquals(leaders.map { "boss:$it" }, ids(RouteFilter.BOSSES, BossGroup.GYM_LEADER))
    }

    @Test
    fun `search matches nicknames, species, places and bosses`() {
        assertEquals(listOf("route_1"), ids(RouteFilter.ALL, query = "sky"))
        assertEquals(listOf("route_2"), ids(RouteFilter.ALL, query = "weedle"))
        assertEquals(listOf("boss:misty"), ids(RouteFilter.ALL, query = "misty"))
        assertTrue("viridian_forest" in ids(RouteFilter.ALL, query = "forest"))
        assertTrue("boss:brock" in ids(RouteFilter.ALL, query = "boulder"))
    }
}

class RunCodecTest {
    @Test
    fun `a run survives export and import`() {
        var run = EncounterEdits.log(newRun(), "route_1", "pidgey", EncounterStatus.CAPTURED, 2).ok()
        run = EncounterEdits.markDead(run, "route_1", Death(DeathCause.TRAINER, opponentName = "Bug Catcher", opponentSpeciesId = "weedle"), 3).ok()
        run = RunEdits.insertLocationAfter(run, "route_1", "Somewhere", "custom-x", 4)
        run = RunEdits.setObtained(run, "item:old_rod", true, 5)
        assertEquals(run, RunCodec.decode(RunCodec.encode(run, 99)))
    }

    @Test
    fun `other files are refused with a readable reason`() {
        val notJson = assertThrows(RunImportException::class.java) { RunCodec.decode("hello") }
        assertTrue(notJson.message!!.contains("not a TGXLocke run"))
        val otherFormat = RunCodec.encode(newRun(), 1).replace(RunCodec.FORMAT, "something-else")
        assertThrows(RunImportException::class.java) { RunCodec.decode(otherFormat) }
    }

    @Test
    fun `files from a newer version ask for an update`() {
        val future = RunCodec.encode(newRun(), 1).replace("\"version\": ${RunCodec.VERSION}", "\"version\": 99")
        val e = assertThrows(RunImportException::class.java) { RunCodec.decode(future) }
        assertTrue(e.message!!.contains("newer"))
    }

    @Test
    fun `file names are safe`() {
        assertEquals("kanto-run.tgxlocke.json", RunCodec.fileName(newRun().copy(name = "Kanto run!/")))
    }
}

class EpitaphTest {
    @Test
    fun `boss deaths name the boss's Pokemon and the place`() {
        val death = Death(DeathCause.BOSS, opponentName = "Brock", locationName = "Pewter City Gym", level = 12)
        assertEquals("Sprout. Fell to Brock's Onix at Pewter City Gym, level 12.", Epitaphs.generate("Sprout", death, "Onix"))
    }

    @Test
    fun `wild deaths read plainly without optional parts`() {
        assertEquals("Sprout. Fell to a wild Pokémon.", Epitaphs.generate("Sprout", Death(DeathCause.WILD), null))
    }
}
