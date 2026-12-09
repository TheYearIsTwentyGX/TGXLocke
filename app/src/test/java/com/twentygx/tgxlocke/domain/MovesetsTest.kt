package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Gen3
import com.twentygx.tgxlocke.domain.logic.Movesets
import com.twentygx.tgxlocke.domain.logic.NatureGrades
import com.twentygx.tgxlocke.domain.logic.SetKind
import com.twentygx.tgxlocke.domain.logic.SourceKind
import com.twentygx.tgxlocke.domain.logic.StoryTiming
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Species
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MovesetsTest {
    private fun sp(id: String): Species = data.species(id)!!
    private val timing get() = StoryTiming.of(data)

    @Test
    fun `Alakazam's Smogon sets are checked against LeafGreen`() {
        val sets = Movesets.smogon(data, sp("alakazam"))
        assertTrue(sets.isNotEmpty())
        // Every move in Alakazam's ADV sets can be had in FRLG; the elemental punches only as Abra egg moves.
        sets.flatMap { it.moves }.forEach { m -> assertTrue("${m.name} should be learnable", m.legal) }
        val firePunch = sets.flatMap { it.moves }.first { it.move.id == "fire_punch" }
        assertEquals(listOf(SourceKind.EGG), firePunch.sources.map { it.kind })
        // Breeding opens on Four Island, after the Champion.
        assertEquals("After the Champion", timing.label(firePunch.best!!.position))
        assertNull(firePunch.substitute)
    }

    @Test
    fun `a move the line can't learn here is flagged with the closest substitute`() {
        // Gengar's ADV sets use Ice Punch, an Emerald tutor move, and Gengar has no other Ice move here.
        val offensive = Movesets.smogon(data, sp("gengar")).first { it.name == "Offensive" }
        val icePunch = offensive.moves.first { it.move.id == "ice_punch" }
        assertFalse(icePunch.legal)
        assertNull(icePunch.substitute)
        // Pikachu's Volt Tackle is an Emerald breeding trick: Thunderbolt (TM24) stands in.
        val wallbreaker = Movesets.smogon(data, sp("pikachu")).first { it.name == "Special Wallbreaker" }
        val voltTackle = wallbreaker.moves.first { it.move.id == "volt_tackle" }
        assertFalse(voltTackle.legal)
        val sub = voltTackle.substitute!!
        assertEquals("thunderbolt", sub.move.id)
        assertTrue(sub.legal)
        assertEquals("tm24", sub.sources.first { it.kind == SourceKind.MACHINE }.itemId)
        // An option the line can't learn is named apart from the ones it can.
        val utility = Movesets.smogon(data, sp("gengar")).first { it.name == "Utility" }
        val slot = utility.moves.first { "Ice Punch" in it.unavailableAlternatives || it.move.id == "ice_punch" }
        assertTrue(slot.legal)
        assertTrue("Ice Punch" in slot.unavailableAlternatives)
    }

    @Test
    fun `status moves with no LeafGreen counterpart get no substitute`() {
        val restTalk = Movesets.smogon(data, sp("golem")).first { it.name == "RestTalk" }
        val sleepTalk = restTalk.moves.first { it.move.id == "sleep_talk" }
        assertFalse(sleepTalk.legal)
        assertNull(sleepTalk.substitute)
    }

    @Test
    fun `Gyarados's in-game pick respects the Gen 3 split`() {
        val pick = Movesets.inGame(data, sp("gyarados"))
        assertEquals(SetKind.IN_GAME, pick.kind)
        assertEquals(4, pick.moves.size)
        val attacks = pick.moves.filter { NatureGrades.movePower(it.move) > 0 }
        assertTrue(attacks.size >= 2)
        // Gyarados attacks from Attack, so no Water or Dragon move: they are special in Gen 3.
        attacks.forEach { assertTrue("${it.name} is ${it.move.type}", Gen3.isPhysical(it.move.type)) }
        assertTrue(attacks.none { it.move.type == PokemonType.WATER || it.move.type == PokemonType.DRAGON })
        assertTrue(pick.moves.any { it.move.id == "earthquake" })
        // Nothing in an in-game pick comes from breeding.
        pick.moves.forEach { m -> assertTrue(m.sources.none { it.kind == SourceKind.EGG }) }
    }

    @Test
    fun `a special attacker's in-game pick stays special`() {
        val pick = Movesets.inGame(data, sp("alakazam"))
        assertEquals("psychic", pick.moves.first().move.id)
        pick.moves.filter { NatureGrades.movePower(it.move) > 0 }.forEach { assertFalse(it.name, Gen3.isPhysical(it.move.type)) }
    }

    @Test
    fun `a TM source names where item_locations put it, and comes after its giver`() {
        val tm = Movesets.sources(data, sp("gyarados"), "earthquake").single { it.kind == SourceKind.MACHINE }
        assertEquals("tm26", tm.itemId)
        val placement = data.itemLocations.single { it.itemId == "tm26" }
        assertTrue(tm.how, tm.how.startsWith("TM26: ${data.locationName(placement.locationId!!)}"))
        // Giovanni hands it over in the Viridian Gym, so not from the start.
        assertEquals("After Giovanni (Viridian Gym)", timing.label(tm.position))

        val thief = Movesets.sources(data, sp("alakazam"), "thief").single { it.kind == SourceKind.MACHINE }
        val ball = data.itemLocations.single { it.itemId == "tm46" }
        assertEquals("mt_moon", ball.locationId)
        assertTrue(thief.how, thief.how.startsWith("TM46: Mt. Moon"))
        assertEquals("After Brock", timing.label(thief.position))
    }

    @Test
    fun `Hidden Power comes only from Pickup in FRLG`() {
        val hp = Movesets.recommend(data, sp("gyarados"), "hidden_power_flying")!!
        assertEquals("Hidden Power Flying", hp.name)
        assertTrue(hp.legal)
        assertTrue(hp.best!!.luck)
    }

    @Test
    fun `a level-up move only a pre-evolution learns must be learned before evolving`() {
        val bite = Movesets.sources(data, sp("jolteon"), "bite").first { it.kind == SourceKind.LEVEL_UP }
        assertEquals("eevee", bite.stage!!.id)
        assertTrue(bite.beforeEvolving)
        assertTrue(bite.how, bite.how.endsWith("as Eevee, before it evolves"))
    }

    @Test
    fun `story timing follows gates`() {
        assertEquals("After Brock", timing.label(timing.position(Requirement("badge:boulder"))))
        assertEquals("After Koga", timing.label(timing.itemPosition("hm03")))
        assertEquals("From the start", timing.label(timing.position("route_1")))
        // Level 36 is reached while preparing for Koga, whose cap is 43.
        assertEquals("After Erika", timing.label(timing.levelPosition(36, "bulbasaur")))
    }

    @Test
    fun `a run Pokémon sees what it knows and the next one it can get`() {
        val kadabra = Encounter("route_24", speciesId = "kadabra", status = EncounterStatus.CAPTURED, level = 20, moves = listOf("psychic", "confusion"))
        val pick = Movesets.forSpecies(data, "kadabra", kadabra).single().inGame
        assertTrue(pick.moves.first { it.move.id == "psychic" }.known)
        var run = newRun()
        val next = Movesets.next(data, pick, kadabra, run)!!
        // Thief is TM46 in Mt. Moon, the earliest of the moves it doesn't know.
        assertEquals("thief", next.move.move.id)
        run = run.copy(obtained = run.obtained + "item:tm46")
        assertEquals("Thief (TM46, already got)", Movesets.next(data, pick, kadabra, run)!!.text)
        // Branching lines get one recommendation per final form.
        assertEquals(setOf("vaporeon", "jolteon", "flareon"), Movesets.forSpecies(data, "eevee").map { it.finalEvo.id }.toSet())
    }

    @Test
    fun `an evolved stage's level 1 moves aren't a way to learn them`() {
        // Raichu lists Thunderbolt at level 1, but evolving teaches nothing: Pikachu learns it at 26.
        val levels = Movesets.sources(data, sp("raichu"), "thunderbolt").filter { it.kind == SourceKind.LEVEL_UP }
        assertEquals(listOf("pikachu" to 26), levels.map { it.stage!!.id to it.level })
        assertTrue(levels.single().beforeEvolving)
        // Pikachu learns Thunder Wave as early as Pichu does, so Pichu isn't named.
        val wave = Movesets.sources(data, sp("raichu"), "thunder_wave").filter { it.kind == SourceKind.LEVEL_UP }
        assertEquals(listOf("pikachu"), wave.map { it.stage!!.id })
    }
}
