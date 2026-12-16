package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.EncounterOptions
import com.twentygx.tgxlocke.domain.logic.Learnsets
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.logic.WhereToFind
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Red, Blue and Yellow end to end, from the JSON the decomps built. */
class Gen1GameTest {
    private val games: Map<String, GameData> by lazy {
        listOf("red", "blue", "yellow").associateWith { runBlocking { gameDataRepository.load(GameId(it)) } }
    }
    private val red get() = games.getValue("red")
    private val blue get() = games.getValue("blue")
    private val yellow get() = games.getValue("yellow")

    private val everything = Ruleset.Nuzlocke.copy(giftsSeparate = true, staticsSeparate = true, tradesCount = true)

    private fun route(run: Run, d: GameData) = RouteBuilder.build(run, d)
    private fun slot(run: Run, d: GameData, key: String) =
        route(run, d).filterIsInstance<RouteEntry.Place>().flatMap { it.slots }.first { it.key == key }

    private fun yellowRun(path: String? = null) =
        RunEdits.create("y", "", GameId("yellow"), Ruleset.Nuzlocke, "pikachu", yellow, 1, rivalPathId = path)

    @Test
    fun `each game resolves to Gen 1 rules, with no natures, abilities, genders or held items`() {
        val groups = mapOf("red" to "red_blue", "blue" to "red_blue", "yellow" to "yellow")
        for ((id, d) in games) {
            val m = d.game.mechanics
            assertEquals(id, groups[id], d.game.versionGroup)
            assertEquals(1, m.generation)
            assertEquals(StatModel.GEN1_SPECIAL, m.statModel)
            assertEquals(CategorySplit.BY_TYPE, m.categorySplit)
            assertEquals(DamageFormula.GEN1, m.damageFormula)
            assertEquals(TypeChartEra.GEN1, m.typeChart)
            assertFalse(id, m.natures || m.abilities || m.genders || m.heldItems)
            assertNull(id, m.breeding)
            assertEquals("Smogon RBY", m.smogonLabel)
            assertEquals("DVs", m.ivLabel)
            assertEquals(15, d.types.size)
            assertFalse(PokemonType.DARK in d.types || PokemonType.STEEL in d.types)
            // One Special stat: the Pokémon page and the calc call both sides of it "Spc".
            assertEquals("Spc", m.statShort(Stat.SPA))
            assertEquals("Special", m.statLabel(Stat.SPD))
            assertEquals("Atk", m.statShort(Stat.ATK))
            assertTrue(d.species.all { it.baseStats!!.spa == it.baseStats!!.spd })
            // Gen 1 badges: Boulder for Attack, Thunder Defense, Soul Speed, Volcano Special.
            assertEquals(mapOf(Stat.ATK to "boulder", Stat.DEF to "thunder", Stat.SPE to "soul", Stat.SPA to "volcano", Stat.SPD to "volcano"), m.badgeBoosts)
        }
        assertEquals(listOf("bulbasaur", "charmander", "squirtle"), red.starters)
        assertEquals(listOf("pikachu"), yellow.starters)
        assertTrue(red.game.players.isEmpty() && red.game.rivalPaths == null)
        assertEquals(listOf("jolteon", "flareon", "vaporeon"), yellow.game.rivalPaths!!.options.map { it.id })
        // No tutors and no eggs: the Pokémon page offers level up and TMs only.
        for (d in games.values) assertEquals(setOf(LearnMethod.LEVEL_UP, LearnMethod.MACHINE), Learnsets.methodsIn(d))
        assertEquals(LearnMethod.entries.toSet(), Learnsets.methodsIn(frData))
    }

    @Test
    fun `every starter gets the full line, in timeline order, with every boss`() {
        for ((id, d) in games) for (starter in d.starters) for (ruleset in listOf(Ruleset.Nuzlocke, everything)) {
            val run = newRun(ruleset, starter, d)
            val entries = route(run, d)
            val orders = entries.map {
                when (it) {
                    is RouteEntry.BossStop -> it.boss.order
                    is RouteEntry.Place -> d.location(it.locationId!!)!!.order
                }
            }
            assertEquals("$id/$starter: line out of order", orders.sorted(), orders)
            assertEquals("$id/$starter", d.bosses.map { it.id }, entries.filterIsInstance<RouteEntry.BossStop>().map { it.boss.id })
            val places = entries.filterIsInstance<RouteEntry.Place>()
            val keys = places.flatMap { p -> p.slots.map { it.key } }
            assertEquals("$id/$starter: slot keys collide", keys.size, keys.toSet().size)
            val wild = d.locations.filter { l -> l.areas.any { it.wild.isNotEmpty() } }.map { it.id }.toSet()
            assertTrue("$id/$starter: ${wild - places.map { it.id }.toSet()}", places.map { it.id }.containsAll(wild))
            assertEquals(RouteBuilder.STARTER_KEY, keys.first())
        }
        val ids = route(newRun(starter = "charmander", game = red), red).map { it.id }
        assertEquals(listOf("pallet_town", "boss:rival_oaks_lab", "route_1", "viridian_city"), ids.take(4))
        // Koga's badge is the fifth: Fuchsia comes before Saffron, and Cerulean Cave after the Champion.
        assertTrue(ids.indexOf("boss:koga") < ids.indexOf("boss:sabrina"))
        assertEquals("cerulean_cave", ids.last())
        // Yellow's Jessie and James wait in Mt. Moon.
        val y = route(yellowRun(), yellow).map { it.id }
        assertTrue(y.indexOf("mt_moon") < y.indexOf("boss:jessie_james_mt_moon") && y.indexOf("boss:jessie_james_mt_moon") < y.indexOf("boss:misty"))
    }

    @Test
    fun `Red and Blue's rival takes the starter that beats yours`() {
        val rivalHas = mapOf("bulbasaur" to "charmander", "charmander" to "squirtle", "squirtle" to "bulbasaur")
        for (d in listOf(red, blue)) for (starter in d.starters) {
            val run = newRun(starter = starter, game = d)
            val rivals = d.bosses.filter { it.group == BossGroup.RIVAL || it.id == "champion" }
            assertEquals(8, rivals.size)
            val theirs = d.species.filter { d.familyOf(it.id) == rivalHas.getValue(starter) }.map { it.id }.toSet()
            rivals.forEach { boss ->
                val team = boss.teamFor(run)
                assertEquals(boss.id, starter, team.playerStarter)
                assertTrue("${boss.id} vs $starter", team.party.any { it.speciesId in theirs })
            }
        }
        // The Champion's last Pokémon knows the move the rival's starter gets (Blizzard for Blastoise).
        val champ = red.boss("champion")!!.teamFor(newRun(starter = "charmander", game = red)).party
        assertEquals("blastoise" to "blizzard", champ.last().speciesId to champ.last().moveIds[2])
        assertEquals("sky_attack", champ.first().moveIds[2])
    }

    @Test
    fun `Yellow's rival follows the run's rival path, which the run can change`() {
        var run = yellowRun()
        assertEquals("a new run starts on the first path", "jolteon", run.rivalPath)
        assertNull(newRun(starter = "bulbasaur", game = red).rivalPath)
        val champion = yellow.boss("champion")!!
        assertEquals("jolteon", champion.teamFor(run).party.last().speciesId)
        // Lab and Route 22 come before the split: one team, with Eevee.
        assertEquals(1, yellow.boss("rival_oaks_lab")!!.variants.size)
        assertEquals("eevee", yellow.boss("rival_route_22")!!.teamFor(run).party.last().speciesId)

        run = RunEdits.setRivalPath(run, "vaporeon", yellow, 2).ok()
        assertEquals("vaporeon", run.rivalPath)
        for (id in listOf("rival_pokemon_tower", "rival_silph_co", "rival_route_22_late", "champion")) {
            val last = yellow.boss(id)!!.teamFor(run).party.last().speciesId
            assertTrue("$id: $last", last == "vaporeon" || (id == "rival_pokemon_tower" && last == "eevee"))
        }
        assertEquals("vaporeon", champion.teamFor(run).rivalPath)
        assertEquals(champion.teamFor(run).party.maxOf { it.level }, champion.levelCap(run))
        // Only known paths, and only in a game with paths.
        assertTrue(RunEdits.setRivalPath(run, "espeon", yellow, 3).rejected().isNotEmpty())
        assertTrue(RunEdits.setRivalPath(newRun(game = red), "jolteon", red, 3).rejected().isNotEmpty())
        assertEquals("flareon", yellowRun("flareon").rivalPath)
        // The path survives an export.
        assertEquals("vaporeon", RunCodec.decode(RunCodec.encode(run, 5)).rivalPath)
    }

    @Test
    fun `level caps walk Brock, then Misty`() {
        for ((id, d) in games) {
            var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.GYMS), d.starters.first(), d)
            assertEquals(id, "brock" to if (id == "yellow") 12 else 14, LevelCaps.next(run, d)!!.let { it.boss.id to it.level })
            run = RunEdits.beatBoss(run, "brock", 2)
            assertEquals(id, "misty" to 21, LevelCaps.next(run, d)!!.let { it.boss.id to it.level })
        }
    }

    @Test
    fun `a Gen 1 damage roll uses the one Special stat, DVs and the 217 to 255 spread`() {
        // Bite and Gust are Normal-type in Gen 1, so physical; Fire is special.
        assertEquals(MoveCategory.PHYSICAL, red.game.mechanics.categoryOf(red.move("bite")!!))
        assertEquals(MoveCategory.PHYSICAL, red.game.mechanics.categoryOf(red.move("gust")!!))
        // Level 20 Charmeleon's Ember into level 20 Ivysaur, DVs of 8 and no stat experience:
        // Special is (65+8)*2*20/100+5 = 34 against (80+8)*2*20/100+5 = 40;
        // base (10*40*34/40)/50+2 = 8; STAB 12; ×2 = 24.
        val charmeleon = Combatant(red.species("charmeleon")!!, 20, Spread(8, 0))
        val ivysaur = Combatant(red.species("ivysaur")!!, 20, Spread(8, 0))
        val r = DamageCalc.calculate(DamageInput(charmeleon, ivysaur, red.move("ember")!!), red) as DamageOutcome.Calculated
        assertFalse(r.physical)
        assertEquals(34, r.attackStat)
        assertEquals(40, r.defenseStat)
        assertEquals(39, r.rolls.size)
        assertEquals(24 * 217 / 255, r.rolls.first())
        assertEquals(24, r.rolls.last())
        // The Volcano Badge boosts Special on both sides; the note names it Gen 1's way.
        val boosted = DamageCalc.calculate(
            DamageInput(charmeleon.copy(playerSide = true), ivysaur, red.move("ember")!!, badges = setOf("volcano")), red,
        ) as DamageOutcome.Calculated
        assertEquals(listOf("Spc ×1.1 from your badges"), boosted.badgeNotes)
        // Ghost can't touch Psychic in Gen 1.
        val gastly = Combatant(red.species("gastly")!!, 20, Spread(8, 0))
        val abra = Combatant(red.species("abra")!!, 20, Spread(8, 0))
        val lick = DamageCalc.calculate(DamageInput(gastly, abra, red.move("lick")!!), red) as DamageOutcome.Calculated
        assertEquals(0, lick.rolls.max())
    }

    @Test
    fun `gates - rods, Surf, the Silph Scope's ghosts and the Safari Zone`() {
        var run = newRun(everything.copy(fishingPerRod = true), "squirtle", red)
        val tower = EncounterOptions.candidates(slot(run, red, "pokemon_tower"), run, red).first { it.species.id == "gastly" }
        assertTrue(tower.missing.contains(Requirement.item("silph_scope")))
        run = RunEdits.setObtained(run, "item:silph_scope", true, 2)
        val ghost = EncounterOptions.candidates(slot(run, red, "pokemon_tower"), run, red).first { it.species.id == "gastly" }
        assertFalse(ghost.missing.contains(Requirement.item("silph_scope")))
        // Super Rod tables are each spot's own: Route 12's differs from the Safari Zone's.
        val r12 = slot(run, red, "route_12#super_rod").candidates.map { it.speciesId }.toSet()
        val safari = slot(run, red, "safari_zone#super_rod").candidates.map { it.speciesId }.toSet()
        assertEquals(setOf("tentacool", "krabby", "goldeen", "magikarp"), r12)
        assertTrue("dratini" in safari && "dratini" !in r12)
        // The Safari Zone's grass is its own method, with its notes.
        val tables = LocationReference.tables(red.location("safari_zone")!!, run, red)
        assertTrue(tables.flatMap { it.methods }.any { it.method == EncounterMethod("safari") })
        assertTrue(WhereToFind.of(red, "tauros").wild.let { w -> w.isNotEmpty() && w.all { it.method == EncounterMethod("safari") } })
    }

    @Test
    fun `version exclusives - Red, Blue and Yellow differ`() {
        assertEquals("red", red.species("ekans")!!.versionExclusive)
        assertFalse(red.species("sandshrew")!!.obtainable)
        assertEquals("blue", blue.species("sandshrew")!!.versionExclusive)
        assertTrue(WhereToFind.of(red, "scyther").let { it.wild.isNotEmpty() || it.specials.isNotEmpty() })
        // Yellow has no exclusives, but no wild Ekans, Meowth or Koffing.
        assertTrue(yellow.species.none { it.versionExclusive != null })
        assertFalse(yellow.species("meowth")!!.obtainable)
        // Yellow's gift starters.
        val gifts = yellow.specials.filter { it.speciesOptions.any { s -> s in setOf("bulbasaur", "charmander", "squirtle") } && it.type != com.twentygx.tgxlocke.domain.model.SpecialType.STARTER }
        assertEquals(setOf("cerulean_city", "route_24", "vermilion_city"), gifts.mapNotNull { it.locationId }.toSet())
    }

    @Test
    fun `lockout - Rattata and Spearow leave Route 9 down to Ekans`() {
        var run = EncounterEdits.log(newRun(starter = "squirtle", game = red), "route_1", "rattata", EncounterStatus.CAPTURED, 2).ok()
        run = EncounterEdits.log(run, "route_3", "spearow", EncounterStatus.CAPTURED, 3).ok()
        val analysis = EncounterLockout.analyse(run, red)
        // Route 9 has only Spearow, Ekans and Rattata (Route 4 also has its fishing).
        assertEquals("ekans", analysis.slot("route_9")!!.lastFamily)
        assertNull(analysis.slot("route_4")?.lastFamily)
        // Ekans anywhere else would now empty Route 9.
        val cost = analysis.cost("route_11", "ekans", red)!!
        assertTrue(cost.emptied.contains("route_9"))
    }

    @Test
    fun `a Yellow nuzlocke app save maps places, Pikachu and Jessie and James`() {
        val text = javaClass.getResourceAsStream("/nzsav/yellow-synthetic.nzsav")!!.readBytes().decodeToString()
        assertEquals(GameId("yellow"), NzsavImport.gameOf(text))
        assertEquals(GameId("red"), NzsavImport.gameOf("""{"__meta":{"game":"red"}}"""))
        assertEquals(GameId("blue"), NzsavImport.gameOf("""{"__meta":{"game":"blue"}}"""))
        val result = NzsavImport.import(text, yellow, "imported", now = 99)
        assertEquals(emptyList<String>(), result.report)
        val run = result.run
        assertEquals("pikachu", run.starter)
        assertEquals("pidgey", run.encounter("route_1")!!.speciesId)
        assertEquals(EncounterStatus.DEAD, run.encounter("viridian_forest")!!.status)
        assertEquals(setOf("rival_oaks_lab", "rival_route_22", "brock", "jessie_james_mt_moon"), run.victories.keys)
    }
}
