package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.MoveSuggestions
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class MoveSuggestionsTest {
    private fun ids(species: String, level: Int?) = MoveSuggestions.of(data, species, level).map { it.move.id }

    @Test
    fun ivysaurIsOfferedRazorLeafBeforeAndAfterLearningIt() {
        assertTrue("razor_leaf" in ids("ivysaur", 20))
        assertTrue("razor_leaf" in ids("ivysaur", 25))
        val razorLeaf = MoveSuggestions.of(data, "ivysaur", 25).first { it.move.id == "razor_leaf" }
        assertEquals("Razor Leaf (Lv 22)", razorLeaf.label)
    }

    @Test
    fun reachedMovesComeLatestFirstThenUpcomingThenTheRest() {
        val at25 = ids("ivysaur", 25)
        assertEquals(listOf("razor_leaf", "poison_powder", "sleep_powder", "vine_whip", "tackle", "growl", "leech_seed"), at25.take(7))
        assertEquals(listOf("sweet_scent", "growth", "synthesis", "solar_beam"), at25.subList(7, 11))
        val all = MoveSuggestions.of(data, "ivysaur", 25)
        assertTrue(all.drop(11).all { it.level == null })
    }

    @Test
    fun repeatedLearnsetEntriesKeepTheEarliestLevel() {
        val growl = MoveSuggestions.of(data, "ivysaur", 20).single { it.move.id == "growl" }
        assertEquals(1, growl.level)
    }

    @Test
    fun noMoveIsListedTwice() {
        data.species.forEach { species ->
            val moves = ids(species.id, 50)
            assertEquals(species.id, moves.distinct(), moves)
        }
    }

    @Test
    fun methodsOfOneMoveAreMerged() {
        // Charizard learns Flamethrower by level and has the TM too.
        val flamethrower = MoveSuggestions.of(data, "charizard", 60).single { it.move.id == "flamethrower" }
        assertTrue(flamethrower.label, flamethrower.label.matches(Regex("Flamethrower \\(Lv \\d+, TM\\)")))
    }

    @Test
    fun evolvedFormsOfferWhatOnlyAPreEvolutionLearnsByLevel() {
        // Raichu's own list is four moves; Thunder Wave comes from Pikachu.
        val thunderWave = MoveSuggestions.of(data, "raichu", 30).single { it.move.id == "thunder_wave" }
        assertTrue(thunderWave.label, thunderWave.preEvo && "pre-evo" in thunderWave.label)
        // Two stages back: only Pichu learns Sweet Kiss.
        assertTrue("sweet_kiss" in ids("raichu", 30))
    }

    @Test
    fun venusaurLearnsEverythingItsPreEvolutionsDo() {
        val venusaur = MoveSuggestions.of(data, "venusaur", 40)
        assertTrue(venusaur.none { it.preEvo })
        assertTrue(venusaur.map { it.move.id }.containsAll(ids("ivysaur", 40).filter { it != "frenzy_plant" }))
    }

    @Test
    fun searchingFallsBackToAnyMove() {
        val suggestions = MoveSuggestions.of(data, "ivysaur", 25)
        val found = MoveSuggestions.search(data, suggestions, "thunder")
        assertTrue(found.any { it.move.id == "thunderbolt" && it.methods.isEmpty() })
        assertEquals("razor_leaf", MoveSuggestions.search(data, suggestions, " razor l").single().move.id)
        assertEquals(suggestions, MoveSuggestions.search(data, suggestions, ""))
    }
}
