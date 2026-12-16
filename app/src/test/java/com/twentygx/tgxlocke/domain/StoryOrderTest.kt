package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Gates
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.StoryOrder
import com.twentygx.tgxlocke.domain.model.Badge
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.BossVariant
import com.twentygx.tgxlocke.domain.model.FieldMove
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.domain.model.LocationKind
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * A run's own story order in a game whose story is free ([StoryOrder]): moves, the gates that
 * refuse them, bosses placed by gym count, beating ahead of the plan, and the level cap.
 */
class StoryOrderTest {
    // A small open world: three gyms, a titan whose ride opens the sea, a league behind all three
    // badges, and a rival who waits at the player's second gym, whichever it is.
    private fun boss(id: String, group: BossGroup, order: Int, level: Int, badge: String? = null,
                     requires: List<Requirement> = emptyList(), beforeGym: Int? = null, location: String = "town") =
        Boss(id, id.replaceFirstChar { it.uppercase() }, group, location, order,
            listOf(BossVariant(null, party = listOf(BossPokemon("pidgey", level)))),
            badge = badge, requires = requires, beforeGym = beforeGym)

    private fun world(free: Boolean = true) = GameData(
        game = Game(GameId("open"), "Open", "paldea", 9, freeOrder = free),
        species = emptyList(), moves = emptyList(), learnsets = emptyMap(),
        locations = listOf(
            Location("field", "Field", 10, LocationKind.ROUTE),
            Location("town", "Town", 15, LocationKind.CITY),
            Location("hills", "Hills", 30, LocationKind.ROUTE),
            Location("sea", "Sea", 50, LocationKind.SEA, requires = listOf(Requirement.fieldMove("swim"))),
            Location("league", "League", 80, LocationKind.BUILDING, requires = listOf(Requirement.badges(3))),
        ),
        specials = emptyList(),
        bosses = listOf(
            boss("katy", BossGroup.GYM_LEADER, 20, 15, badge = "bug"),
            boss("titan", BossGroup.TITAN, 40, 20, location = "hills"),
            boss("rival", BossGroup.RIVAL, 55, 30, beforeGym = 2),
            boss("iono", BossGroup.GYM_LEADER, 60, 24, badge = "electric"),
            boss("grusha", BossGroup.GYM_LEADER, 70, 48, badge = "ice"),
            boss("geeta", BossGroup.CHAMPION, 90, 62, location = "league"),
            boss("finale", BossGroup.RIVAL, 100, 66, requires = listOf(Requirement.boss("geeta"), Requirement.boss("titan"))),
        ),
        badges = listOf(Badge("bug", 1, "Bug Badge", "katy"), Badge("electric", 2, "Electric Badge", "iono"), Badge("ice", 3, "Ice Badge", "grusha")),
        fieldMoves = listOf(FieldMove("swim", "Swim", listOf(Requirement.boss("titan")))),
        starters = emptyList(),
    )

    private val open = world()
    private val run = Run("r", "Run", GameId("open"), ruleset = Ruleset(levelCaps = LevelCapScope.EVERYTHING))
    private fun ids(r: Run, d: GameData = open) = StoryOrder.ids(r, d)
    private fun b(id: String) = StoryOrder.bossKey(id)

    @Test
    fun `with no order of its own the run follows the data, a place before a boss that shares its number`() {
        assertEquals(StoryOrder.recommended(open), ids(run))
        assertEquals(listOf("field", "town", b("katy"), "hills", b("titan"), "sea", b("rival"), b("iono"), b("grusha"), "league", b("geeta"), b("finale")), ids(run))
    }

    @Test
    fun `moving a gym later moves the rival who waits at the second gym along with the gyms`() {
        val moved = StoryOrder.moveAfter(run, open, b("iono"), b("grusha"), now = 2).ok()
        val order = ids(moved)
        assertTrue(order.indexOf(b("grusha")) < order.indexOf(b("iono")))
        // The rival now waits at Grusha's gym, the player's second.
        assertEquals(order.indexOf(b("grusha")) - 1, order.indexOf(b("rival")))
        assertEquals(listOf(b("katy"), b("titan"), b("rival"), b("grusha"), b("iono"), b("geeta"), b("finale")), StoryOrder.bosses(moved, open).map { b(it.id) })
    }

    @Test
    fun `a move is refused when it puts a place or boss before what its gate needs`() {
        // The sea needs Swim, which the titan gives.
        val sea = StoryOrder.moveAfter(run, open, "sea", "field", now = 2).rejected()
        assertEquals("Sea needs Titan first.", sea)
        // The league needs any three badges.
        assertEquals("League needs 3 badges first.", StoryOrder.moveBefore(run, open, "league", b("grusha"), now = 2).rejected())
        // And a boss can't go after what needs it: the sea is the first thing it would strand.
        assertEquals("Sea needs Titan first.", StoryOrder.moveAfter(run, open, b("titan"), b("finale"), now = 2).rejected())
    }

    @Test
    fun `the rival placed by gym count, and every game with a set order, can't be moved`() {
        assertTrue(StoryOrder.moveAfter(run, open, b("rival"), "field", now = 2).rejected().contains("2nd gym"))
        assertFalse(StoryOrder.canMove(open, b("rival")))
        val fixed = world(free = false)
        assertEquals("This game's story has a set order.", StoryOrder.moveAfter(run, fixed, b("iono"), b("grusha"), now = 2).rejected())
        // A saved order is ignored where the story is set.
        assertEquals(StoryOrder.recommended(fixed), ids(run.copy(storyOrder = listOf(b("grusha"), "field")), fixed))
    }

    @Test
    fun `moving back to the recommended order stores nothing, and reset clears a custom order`() {
        val moved = StoryOrder.moveAfter(run, open, b("iono"), b("grusha"), now = 2).ok()
        assertTrue(StoryOrder.isCustom(moved))
        val back = StoryOrder.moveBefore(moved, open, b("iono"), b("grusha"), now = 3).ok()
        assertFalse(StoryOrder.isCustom(back))
        assertEquals(emptyList<String>(), StoryOrder.reset(moved, now = 4).storyOrder)
    }

    @Test
    fun `an id the saved order lacks keeps its recommended place after its predecessor, and unknown ids drop`() {
        val saved = run.copy(storyOrder = listOf("field", "town", b("katy"), b("grusha"), "gone", "hills", b("titan"), "sea", b("iono"), "league", b("geeta")))
        val order = ids(saved)
        assertFalse("gone" in order)
        // The finale was missing: it comes back after the boss before it in the data, Geeta.
        assertEquals(order.indexOf(b("geeta")) + 1, order.indexOf(b("finale")))
        assertEquals(StoryOrder.recommended(open).toSet(), order.toSet())
    }

    @Test
    fun `the level cap follows the player's order`() {
        assertEquals("katy", LevelCaps.next(run, open)!!.boss.id)
        val grushaFirst = StoryOrder.moveAfter(run, open, b("grusha"), "field", now = 2).ok()
        assertEquals("grusha", LevelCaps.next(grushaFirst, open)!!.boss.id)
        assertEquals(48, LevelCaps.next(grushaFirst, open)!!.level)
        // Under "Gyms" the titan doesn't cap; under "Every boss" it does.
        val gyms = run.copy(ruleset = Ruleset(levelCaps = LevelCapScope.GYMS))
        val titanNext = RunEdits.beatBoss(gyms, open, "katy", now = 3)
        assertEquals("iono", LevelCaps.next(titanNext, open)!!.boss.id)
        assertEquals("titan", LevelCaps.next(RunEdits.beatBoss(run, open, "katy", now = 3), open)!!.boss.id)
    }

    @Test
    fun `a boss beaten ahead of the plan moves up to where it was fought`() {
        val beaten = RunEdits.beatBoss(run, open, "grusha", now = 2)
        val order = ids(beaten)
        // Grusha now comes before Katy, who was next (only the rival, placed by gym count, sits
        // between them). The rival, who now waits at Katy's gym, the player's second, is the cap.
        assertEquals(listOf(b("grusha"), b("rival"), b("katy")), order.subList(order.indexOf(b("grusha")), order.indexOf(b("katy")) + 1))
        assertEquals("rival", LevelCaps.next(beaten, open)!!.boss.id)
        // Grusha is now the first gym, so the rival waits at the next one: Katy's.
        assertEquals(order.indexOf(b("katy")) - 1, order.indexOf(b("rival")))
        // A boss beaten where planned stays put; the order is not stored.
        assertTrue(RunEdits.beatBoss(run, open, "katy", now = 2).storyOrder.isEmpty())
        // A set-order game never moves.
        assertTrue(RunEdits.beatBoss(run, world(free = false), "grusha", now = 2).storyOrder.isEmpty())
    }

    @Test
    fun `a boss whose move up would break a gate is recorded where it stands`() {
        // The finale needs Geeta and the titan: beating it "early" can't put it before them.
        val r = RunEdits.beatBoss(RunEdits.beatBoss(run, open, "geeta", now = 2), open, "finale", now = 3)
        val order = ids(r)
        assertTrue(order.indexOf(b("titan")) < order.indexOf(b("finale")))
        assertTrue("finale" in r.victories)
    }

    @Test
    fun `the badges gate counts any badges, in any order`() {
        val league = Requirement.badges(3)
        var r = run
        for (id in listOf("grusha", "katy")) r = RunEdits.beatBoss(r, open, id, now = 2)
        assertFalse(Gates.satisfied(league, r, open))
        r = RunEdits.beatBoss(r, open, "iono", now = 3)
        assertTrue(Gates.satisfied(league, r, open))
        assertTrue(Gates.satisfied(Requirement.badges(0), run, open))
    }

    @Test
    fun `the route line follows the run's order`() {
        val moved = StoryOrder.moveAfter(run, open, b("grusha"), "field", now = 2).ok()
        assertEquals(ids(moved).filter { it.startsWith("boss:") }, RouteBuilder.build(moved, open).filter { it.id.startsWith("boss:") }.map { it.id })
    }

    @Test
    fun `stepping moves past the neighbour the player sees, skipping the boss placed by gym count`() {
        // On the Bosses tab filtered to gyms, Iono up goes before Katy.
        val gyms = listOf(b("katy"), b("iono"), b("grusha"))
        val up = StoryOrder.step(run, open, gyms, b("iono"), up = true, now = 2).ok()
        assertEquals(listOf("iono", "katy", "grusha"),
            StoryOrder.bosses(up, open).filter { it.group == BossGroup.GYM_LEADER }.map { it.id })
        // On the route line, Grusha up steps over the rival (placed by gym count) to land before Iono.
        val line = RouteBuilder.build(run, open).map(StoryOrder::keyOf)
        val grushaUp = StoryOrder.step(run, open, line, b("grusha"), up = true, now = 2).ok()
        val order = ids(grushaUp)
        assertTrue(order.indexOf(b("grusha")) < order.indexOf(b("iono")))
        // The ends refuse, and so does a step that breaks a gate.
        assertEquals("That's already first.", StoryOrder.step(run, open, gyms, b("katy"), up = true, now = 2).rejected())
        assertEquals("That's already last.", StoryOrder.step(run, open, gyms, b("grusha"), up = false, now = 2).rejected())
        assertEquals("Sea needs Titan first.", StoryOrder.step(run, open, listOf(b("titan"), "sea"), "sea", up = true, now = 2).rejected())
    }

    // ---- every other game is unchanged

    /** The order every game had before runs could have their own: by `order`, a place before a boss at the same number. */
    private fun legacyOrder(d: GameData): List<String> =
        (d.locations.map { Triple(it.order, 0, it.id) } + d.bosses.map { Triple(it.order, 1, "boss:" + it.id) })
            .sortedWith(compareBy({ it.first }, { it.second }))
            .map { it.third }

    @Test
    fun `every bundled game with a set story keeps its route line and caps exactly`() {
        val games = gameDataRepository.games().filter { it.status != com.twentygx.tgxlocke.domain.model.GameStatus.COMING_SOON }
        assertTrue(games.size > 20)
        for (g in games) {
            val d = runBlocking { gameDataRepository.load(g.id) }
            if (d.game.freeOrder) continue
            val starter = d.starters.firstOrNull()
            // A saved order is ignored: a run can't reorder a game whose story is set.
            val r = Run("r", "Run", g.id, ruleset = Ruleset(levelCaps = LevelCapScope.EVERYTHING), starter = starter,
                storyOrder = legacyOrder(d).reversed())
            assertEquals(g.id.value, legacyOrder(d), StoryOrder.ids(r, d))
            assertEquals(g.id.value, d.bosses.sortedBy { it.order }.map { it.id }, LevelCaps.progression(r, d).map { it.id })
            // The cap walks the bosses in data order as they fall.
            var walk = r
            for (boss in d.bosses.sortedBy { it.order }) {
                val legacy = d.bosses.sortedBy { it.order }.firstOrNull { !it.optional && it.id !in walk.victories }
                assertEquals(g.id.value, legacy?.id, LevelCaps.next(walk, d)?.boss?.id)
                walk = RunEdits.beatBoss(walk, d, boss.id, now = 2)
                assertTrue(g.id.value, walk.storyOrder == r.storyOrder)
            }
        }
    }
}
