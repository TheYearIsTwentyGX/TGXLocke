package com.twentygx.tgxlocke.data.json

import com.twentygx.tgxlocke.domain.leafGreen
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.dataDir
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.SpecialType
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import kotlin.system.measureTimeMillis

/** The JSON loader against the real generated data under data/. */
class JsonGameDataRepositoryTest {
    @Test
    fun `parses LeafGreen within the cold start budget`() = runBlocking {
        // A fresh repository each time, so nothing is cached. The first parse also pays
        // for class loading and JIT warm-up, which is what a cold app start sees.
        val cold = measureTimeMillis { JsonGameDataRepository(FileGameDataSource(dataDir)).load(leafGreen) }
        val warm = (1..3).minOf { measureTimeMillis { JsonGameDataRepository(FileGameDataSource(dataDir)).load(leafGreen) } }
        println("LeafGreen JSON parse: cold ${cold}ms, warm ${warm}ms")
        assertTrue("Cold parse took ${cold}ms", cold < 4_000)
        assertTrue("Warm parse took ${warm}ms", warm < 600)
    }

    @Test
    fun `loads are cached and concurrent callers share one parse`() = runBlocking {
        val repo = JsonGameDataRepository(FileGameDataSource(dataDir))
        val loads = (1..4).map { async { repo.load(leafGreen) } }.awaitAll()
        loads.forEach { assertSame(loads.first(), it) }
        assertSame(loads.first(), repo.load(leafGreen))
    }

    @Test
    fun `lists the bundled games in registry order, with the paired version named`() {
        val games = gameDataRepository.games().filter { it.supported }
        assertEquals(
            listOf(
                "red", "blue", "yellow", "gold", "silver", "crystal", "ruby", "sapphire", "emerald", "firered", "leafgreen",
                "emerald_imperium", "emerald_imperium_easy", "inclement_emerald", "inclement_emerald_strict", "run_and_bun",
                "emerald_kaizo",
                "radical_red", "radical_red_hardcore", "diamond", "pearl", "platinum",
                "renegade_platinum", "renegade_platinum_classic", "heartgold", "soulsilver",
                "black", "white", "black_2", "white_2", "black_2_challenge", "white_2_challenge", "x", "y",
                "sun", "moon", "ultra_sun", "ultra_moon",
                "sword", "shield", "brilliant_diamond", "shining_pearl", "scarlet", "violet",
            ),
            games.map { it.id.value },
        )
        val byId = games.associateBy { it.id.value }
        assertEquals("FireRed", byId.getValue("firered").name)
        assertEquals(GameId("leafgreen"), byId.getValue("firered").counterpart)
        assertEquals("LeafGreen", byId.getValue("firered").counterpartName)
        assertEquals("FireRed", byId.getValue("leafgreen").counterpartName)
        assertEquals("White 2", byId.getValue("black_2").counterpartName)
        assertEquals("Shield", byId.getValue("sword").counterpartName)
        assertEquals("Sapphire", byId.getValue("ruby").counterpartName)
        assertEquals("SoulSilver", byId.getValue("heartgold").counterpartName)
        assertEquals("Ruby", byId.getValue("sapphire").counterpartName)
        assertNull(byId.getValue("emerald").counterpart)
        assertEquals("Silver", byId.getValue("gold").counterpartName)
        assertNull(byId.getValue("crystal").counterpart)
    }

    @Test(expected = IllegalArgumentException::class)
    fun `an unknown game is refused`(): Unit = runBlocking { gameDataRepository.load(GameId("not_a_game")); Unit }

    @Test
    fun `Ruby, Sapphire and Emerald map through the same loader, sprites included`() = runBlocking {
        for ((id, champion) in listOf("ruby" to "steven", "sapphire" to "steven", "emerald" to "wallace")) {
            val d = gameDataRepository.load(GameId(id))
            assertEquals(id, 386, d.species.size)
            assertEquals(id, listOf("treecko", "torchic", "mudkip"), d.starters)
            assertEquals(id, 8, d.badges.size)
            assertEquals(id, 8, d.fieldMoves.size)
            assertEquals(id, champion, d.bosses.single { it.group == BossGroup.CHAMPION && !it.optional }.variants.single().trainerId)
            assertTrue(id, d.specials.any { it.type == SpecialType.ROAMER })
            d.species.forEach { s ->
                listOf(s.frontSprite, s.iconSprite).forEach { path -> assertTrue("$id: $path is missing", File(dataDir, path!!).isFile) }
            }
        }
        // FireRed's sprites are LeafGreen's: both point at the one shared file.
        assertEquals(data.species("bulbasaur")!!.frontSprite, gameDataRepository.load(GameId("firered")).species("bulbasaur")!!.frontSprite)
    }

    @Test
    fun `FireRed maps through the same loader`() = runBlocking {
        val fr = gameDataRepository.load(GameId("firered"))
        assertEquals("FireRed", fr.game.name)
        assertEquals(386, fr.species.size)
        assertEquals(data.locations.map { it.id }, fr.locations.map { it.id })
    }

    @Test
    fun `counts match game json`() {
        assertEquals(386, data.species.size)
        assertEquals(90, data.locations.size)
        assertEquals(29, data.bosses.size)
        assertEquals(39, data.specials.size)
        assertEquals(307, data.items.size)
        assertEquals(572, data.itemLocations.size)
        assertEquals(18, data.tutors.size)
        assertEquals(listOf("bulbasaur", "charmander", "squirtle"), data.starters)
        assertEquals(8, data.badges.size)
        assertEquals(7, data.fieldMoves.size)
    }

    @Test
    fun `every species has stats, types and both sprites on disk`() {
        data.species.forEach { s ->
            assertNotNull(s.id, s.baseStats)
            assertTrue(s.id, s.types.size in 1..2)
            assertTrue(s.id, s.abilities.isNotEmpty())
            listOf(s.frontSprite, s.iconSprite).forEach { path ->
                assertNotNull(s.id, path)
                assertTrue("$path is missing", File(dataDir, path!!).isFile)
            }
            assertNotNull("family ${s.family} of ${s.id}", data.species(s.family))
        }
        val bulba = data.species("bulbasaur")!!
        assertEquals(318, bulba.baseStats!!.total)
        assertEquals(45, bulba.catchRate)
        assertEquals("medium_slow", bulba.growthRate)
    }

    @Test
    fun `every id the data refers to resolves`() {
        val speciesIds = data.species.map { it.id }.toSet()
        val wild = data.locations.flatMap { l -> l.areas.flatMap { it.wild } }
        wild.forEach { assertTrue(it.speciesId, it.speciesId in speciesIds) }
        data.specials.flatMap { it.speciesOptions }.forEach { assertTrue(it, it in speciesIds) }
        data.species.flatMap { it.evolutions }.forEach { assertTrue(it.to, it.to in speciesIds) }
        data.bosses.forEach { b ->
            assertNotNull("${b.id} location", data.location(b.locationId))
            b.variants.forEach { v ->
                assertTrue(b.id, v.party.isNotEmpty())
                v.party.forEach { p ->
                    assertTrue(p.speciesId, p.speciesId in speciesIds)
                    p.moveIds.forEach { m -> assertNotNull("${b.id}: $m", data.move(m)) }
                    assertNotNull(p.nature)
                    assertNotNull(p.iv)
                }
            }
        }
        data.learnsets.forEach { (sp, entries) ->
            assertTrue(sp, sp in speciesIds)
            entries.forEach { assertNotNull("$sp: ${it.moveId}", data.move(it.moveId)) }
        }
        data.specials.mapNotNull { it.locationId }.forEach { assertNotNull(it, data.location(it)) }
        data.badges.forEach { assertNotNull(it.bossId, data.boss(it.bossId)) }
        data.itemLocations.forEach { il ->
            assertNotNull(il.itemId, data.item(il.itemId))
            if (il.method != ItemMethod.PICKUP) assertNotNull(il.itemId, il.locationId?.let(data::location))
        }
    }

    @Test
    fun `every gate token is one the app understands`() {
        val tokens = data.locations.flatMap { l -> l.requires + l.areas.flatMap { a -> a.requires + a.wild.flatMap { it.requires } } } +
            data.specials.flatMap { it.requires } + data.fieldMoves.flatMap { it.requires } + data.tutors.flatMap { it.requires }
        tokens.distinct().forEach { r ->
            val known = when (r.kind) {
                "badge" -> data.badges.any { it.id == r.value }
                "item" -> data.item(r.value) != null
                "field_move" -> data.fieldMoves.any { it.id == r.value }
                "flag" -> data.storyFlags.any { it.id == r.value }
                else -> false
            }
            assertTrue("Unknown gate ${r.token}", known)
        }
    }

    @Test
    fun `wild rates of each method in each area sum to 100`() {
        data.locations.flatMap { it.areas }.forEach { area ->
            area.wild.groupBy { it.method }.forEach { (method, list) ->
                assertEquals("${area.id} $method", 100, list.sumOf { it.rate })
            }
        }
    }

    @Test
    fun `wild gates fold the method, table and area gates`() {
        val b3f = data.location("seafoam_islands")!!.areas.first { it.id == "seafoam_islands_b3f" }
        val surf = b3f.wild.first { it.method.id == "surf" }
        assertEquals(setOf("field_move:surf", "field_move:strength"), surf.requires.map { it.token }.toSet())
        val tower = data.location("pokemon_tower")!!.areas.flatMap { it.wild }
        assertTrue(tower.all { w -> w.requires.any { it.token == "item:silph_scope" } })
    }

    @Test
    fun `event-only tables are dropped, event specials are kept but flagged`() {
        val altering = data.location("altering_cave")!!.areas.flatMap { it.wild }.map { it.speciesId }.toSet()
        assertEquals(setOf("zubat"), altering)
        assertTrue(data.specials.first { it.id == "deoxys" }.eventOnly)
    }

    @Test
    fun `rivals and the Champion have one party per player starter`() {
        data.bosses.filter { it.group == BossGroup.RIVAL || it.group == BossGroup.CHAMPION }.forEach { b ->
            assertEquals(b.id, data.starters.toSet(), b.variants.map { it.playerStarter }.toSet())
        }
        data.bosses.filter { it.group == BossGroup.GYM_LEADER }.forEach { b ->
            assertEquals(b.id, 1, b.variants.size)
            assertNull(b.variants.single().playerStarter)
            assertNotNull(b.id, b.badge)
        }
        // The Oak's Lab rival takes the starter strong against yours.
        assertEquals("charmander", data.boss("rival_oaks_lab")!!.teamFor("bulbasaur").party.single().speciesId)
        assertEquals("squirtle", data.boss("rival_oaks_lab")!!.teamFor("charmander").party.single().speciesId)
        assertEquals("bulbasaur", data.boss("rival_oaks_lab")!!.teamFor("squirtle").party.single().speciesId)
        assertEquals(14, data.boss("brock")!!.levelCap(null))
    }

    @Test
    fun `moves, machines, learnsets and the type chart map across`() {
        val thunderbolt = data.move("thunderbolt")!!
        assertEquals(PokemonType.ELECTRIC, thunderbolt.type)
        assertEquals(95, thunderbolt.power)
        assertEquals(10, thunderbolt.effectChance)
        assertNull(data.move("growl")!!.power)
        assertNull("Swift never misses", data.move("swift")!!.accuracy)
        assertEquals("focus_punch", data.machines["tm01"])
        val bulba = data.learnsets.getValue("bulbasaur")
        assertTrue(bulba.any { it.method == LearnMethod.MACHINE && it.moveId == "cut" })
        assertTrue(bulba.any { it.method == LearnMethod.LEVEL_UP && it.moveId == "vine_whip" && it.level == 10 })
        assertTrue(bulba.any { it.method == LearnMethod.EGG })
        assertEquals(0.0, data.effectiveness(PokemonType.NORMAL, listOf(PokemonType.GHOST)), 0.0)
        assertEquals(4.0, data.effectiveness(PokemonType.ICE, listOf(PokemonType.GROUND, PokemonType.FLYING)), 0.0)
        assertEquals(0.5, data.effectiveness(PokemonType.FIRE, listOf(PokemonType.WATER)), 0.0)
    }

    @Test
    fun `names read as the game writes them`() {
        assertEquals("Old Rod", data.itemName("old_rod"))
        assertEquals("Surf", data.fieldMoves.first { it.id == "surf" }.name)
        assertEquals("Compoundeyes", data.abilityName("compound_eyes"))
        assertEquals("Boulder Badge", data.badgeName("boulder"))
        assertEquals("Nidoran♀", data.species("nidoran_f")!!.name)
    }

    @Test
    fun `TM10 is a pickup-only find`() {
        val tm10 = data.itemLocations.filter { it.itemId == "tm10" }
        assertTrue(tm10.isNotEmpty())
        assertTrue(tm10.all { it.method == ItemMethod.PICKUP && it.locationId == null })
    }

    @Test
    fun `specials map their type, options and choice group`() {
        val fossils = data.specials.filter { it.choiceGroup == "mt_moon_fossil" }
        assertEquals(setOf("kabuto", "omanyte"), fossils.flatMap { it.speciesOptions }.toSet())
        assertTrue(fossils.all { it.type == SpecialType.FOSSIL })
        assertEquals("abra", data.specials.first { it.id == "trade_mr_mime" }.requestedSpecies)
        assertEquals(listOf("hitmonlee", "hitmonchan"), data.specials.first { it.id == "fighting_dojo" }.speciesOptions)
    }
}
