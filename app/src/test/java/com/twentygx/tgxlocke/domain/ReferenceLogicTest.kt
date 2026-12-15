package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.ItemFilter
import com.twentygx.tgxlocke.domain.logic.ItemGroupKind
import com.twentygx.tgxlocke.domain.logic.ItemReference
import com.twentygx.tgxlocke.domain.logic.Learnsets
import com.twentygx.tgxlocke.domain.logic.LocationReference
import com.twentygx.tgxlocke.domain.logic.Pokedex
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.logic.SpecialTreatment
import com.twentygx.tgxlocke.domain.logic.WhereToFind
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PokedexTest {
    @Test fun searchesByNameFragmentAndDexNumber() {
        assertEquals(listOf("pidgey", "pidgeotto", "pidgeot"), Pokedex.search(data, "pidge", null, false).map { it.id })
        assertEquals(listOf("pikachu"), Pokedex.search(data, "25", null, false).map { it.id })
        assertEquals(listOf("nidoran_f"), Pokedex.search(data, "nidoran f", null, false).map { it.id })
    }

    @Test fun filtersByType() {
        val electric = Pokedex.search(data, "", PokemonType.ELECTRIC, false).map { it.id }
        assertTrue("pikachu" in electric && "pidgey" !in electric)
        // A dual type matches on either of its types.
        assertTrue("bulbasaur" in Pokedex.search(data, "", PokemonType.POISON, false).map { it.id })
    }

    @Test fun availableOnlyDropsFamiliesLeafGreenCannotGet() {
        val all = Pokedex.search(data, "", null, false)
        val available = Pokedex.search(data, "", null, true)
        assertTrue(available.size < all.size)
        assertTrue(available.all { it.obtainable })
        // Ekans is FireRed's: not obtainable in LeafGreen without trading.
        assertTrue(data.species("ekans")?.let { !Pokedex.isAvailable(data, "ekans") } ?: true)
        assertTrue(Pokedex.isAvailable(data, "sandshrew"))
    }
}

class WhereToFindTest {
    @Test fun listsWildSpotsWithMethodRateLevelsAndGates() {
        val spots = WhereToFind.of(data, "pidgey").wild
        val route1 = spots.first { it.locationId == "route_1" }
        assertEquals(EncounterMethod.LAND, route1.method)
        assertEquals(50, route1.rate)
        assertEquals(2..5, route1.minLevel..route1.maxLevel)
        val surf = WhereToFind.of(data, "tentacool").wild.first { it.method == EncounterMethod.SURF }
        assertTrue(surf.requires.any { it.token == "field_move:surf" })
    }

    @Test fun mentionsSpecialsAndEvolutions() {
        val mime = WhereToFind.of(data, "mr_mime")
        assertTrue(mime.specials.any { it.id == "trade_mr_mime" })
        val venusaur = WhereToFind.of(data, "venusaur")
        assertTrue(venusaur.wild.isEmpty())
        assertEquals("ivysaur", venusaur.evolvesFrom?.id)
        assertEquals(32, venusaur.evolution?.level)
    }

    @Test fun nationalDexEvolutionsStayFlagged() {
        val crobat = data.species("golbat")!!.evolutions.single()
        assertTrue(crobat.requiresNationalDex)
    }
}

class LearnsetsTest {
    @Test fun splitsMethodsAndOrdersThem() {
        val view = Learnsets.of(data, "bulbasaur")
        assertEquals(10, view.levelUp.first { it.moveId == "vine_whip" }.level)
        assertEquals(view.levelUp.map { it.level }, view.levelUp.map { it.level }.sorted())
        // TMs in number order, HMs after them.
        val ids = view.machines.map { it.machineId }
        assertEquals(ids.filter { it.startsWith("tm") } + ids.filter { it.startsWith("hm") }, ids)
        assertTrue(view.machines.any { it.machineId == "tm36" && it.moveId == "sludge_bomb" })
        assertTrue(view.tutors.isNotEmpty())
    }

    @Test fun levelOneMovesRelearnedLaterShowOnlyLater() {
        val ivysaur = Learnsets.of(data, "ivysaur").levelUp
        assertEquals(listOf(7), ivysaur.filter { it.moveId == "leech_seed" }.map { it.level })
        assertTrue(ivysaur.any { it.moveId == "tackle" && it.level == 1 })
    }

    @Test fun nextMoveIsTheFirstLevelAboveTheCurrentOne() {
        assertEquals(10, Learnsets.nextLevelUp(data, "bulbasaur", 9)?.level)
        assertEquals("vine_whip", Learnsets.nextLevelUp(data, "bulbasaur", 9)?.moveId)
        // At exactly the learn level the move is already known.
        assertEquals(15, Learnsets.nextLevelUp(data, "bulbasaur", 10)?.level)
        assertNull(Learnsets.nextLevelUp(data, "bulbasaur", 100))
        assertEquals(listOf(10, 15, 15), Learnsets.upcoming(data, "bulbasaur", 9).map { it.level })
    }
}

class LocationReferenceTest {
    private val route1 get() = data.location("route_1")!!

    private fun rows(run: com.twentygx.tgxlocke.domain.model.Run?) =
        LocationReference.tables(route1, run, data).single().methods.single { it.method == EncounterMethod.LAND }.rows.associateBy { it.species.id }

    @Test fun withoutARunEveryGateIsShownPlainlyAndNothingIsADupe() {
        val tables = LocationReference.tables(data.location("pallet_town")!!, null, data)
        val surf = tables.single().methods.single { it.method == EncounterMethod.SURF }
        assertTrue(surf.requires.isNotEmpty())
        assertFalse(surf.locked)
        assertTrue(surf.rows.all { !it.isDupe && it.oddsNow == it.rate })
    }

    @Test fun gatesAreGreyedUntilTheRunMeetsThem() {
        val run = newRun()
        val surf = LocationReference.tables(data.location("pallet_town")!!, run, data).single().methods.single { it.method == EncounterMethod.SURF }
        assertTrue(surf.locked)
        assertNull(surf.rows.first().oddsNow)
        val met = RunEdits.setObtained(run, "field_move:surf", true, 2)
        assertFalse(LocationReference.tables(data.location("pallet_town")!!, met, data).single().methods.single { it.method == EncounterMethod.SURF }.locked)
    }

    @Test fun oddsRenormaliseAfterRemovingDupes() {
        val base = newRun(Ruleset.Nuzlocke.copy(dupes = DupesMode.HIDE))
        assertEquals(50, rows(base)["pidgey"]?.oddsNow)
        val caught = EncounterEdits.log(base, "route_2", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        val after = rows(caught)
        assertTrue(after["pidgey"]!!.isDupe)
        assertNull(after["pidgey"]!!.oddsNow)
        assertEquals(100, after["rattata"]!!.oddsNow)
        // Evolving relatives count too.
        val viaEvo = EncounterEdits.log(base, "route_2", "pidgeotto", EncounterStatus.CAPTURED, 2, 3).ok()
        assertTrue(rows(viaEvo)["pidgey"]!!.isDupe)
    }

    @Test fun dupesClauseOffKeepsEveryOdds() {
        val run = newRun(Ruleset.Nuzlocke.copy(dupes = DupesMode.OFF))
        val caught = EncounterEdits.log(run, "route_2", "pidgey", EncounterStatus.CAPTURED, 2, 3).ok()
        assertEquals(50, rows(caught)["pidgey"]?.oddsNow)
        assertFalse(rows(caught)["pidgey"]!!.isDupe)
    }

    @Test fun treatmentFollowsTheRulesetAndMatchesTheRoute() {
        val mime = data.specials.first { it.id == "trade_mr_mime" }
        val gift = data.specials.first { it.id == "magikarp_salesman" }
        assertEquals(SpecialTreatment.NOT_COUNTED, LocationReference.treatment(mime, Ruleset()))
        assertEquals(SpecialTreatment.OWN_SLOT, LocationReference.treatment(mime, Ruleset(tradesCount = true)))
        assertEquals(SpecialTreatment.SHARED, LocationReference.treatment(gift, Ruleset()))
        assertEquals(SpecialTreatment.OWN_SLOT, LocationReference.treatment(gift, Ruleset(giftsSeparate = true)))
        assertEquals(SpecialTreatment.UNCATCHABLE, LocationReference.treatment(data.specials.first { it.id == "marowak_ghost" }, Ruleset()))

        // The label agrees with RouteBuilder for every special in every combination of the switches.
        for (gifts in listOf(false, true)) for (statics in listOf(false, true)) for (trades in listOf(false, true)) {
            val rules = Ruleset(giftsSeparate = gifts, staticsSeparate = statics, tradesCount = trades)
            val route = RouteBuilder.build(newRun(rules), data)
            val keys = route.filterIsInstance<com.twentygx.tgxlocke.domain.logic.RouteEntry.Place>().flatMap { p -> p.slots.map { it.key } }.toSet()
            for (s in data.specials.filter { it.locationId != null && !it.uncatchable && !it.eventOnly }) {
                val own = RouteBuilder.specialKey(s) in keys
                assertEquals("${s.id} $rules", own, LocationReference.treatment(s, rules) == SpecialTreatment.OWN_SLOT)
            }
        }
    }

    @Test fun listsBossesTrainersAndItemsOfTheLocation() {
        val pewter = data.location("pewter_city")!!
        assertEquals(listOf("brock"), LocationReference.bosses(pewter, data).map { it.id })
        assertTrue(LocationReference.items(data.location("cerulean_city")!!, data).any { it.itemId == "tm28" && it.method == ItemMethod.GIFT })
        val trainers = LocationReference.trainers(data.location("viridian_forest")!!, data)
        assertTrue(trainers.isNotEmpty() && trainers.none { it.isBoss })
        assertEquals(trainers.map { it.maxLevel }, trainers.map { it.maxLevel }.sortedDescending())
    }
}

class ItemReferenceTest {
    @Test fun listsEveryTmAndHmWithAMoveInOrder() {
        val all = ItemReference.machines(data)
        assertEquals(58, all.size)
        assertEquals("TM01", all.first().label)
        assertEquals("HM08", all.last().label)
        assertEquals(50, all.count { !it.isHm })
        assertEquals("dig", all.first { it.label == "TM28" }.moveId)
        assertNotNull(all.first { it.label == "TM28" }.move)
    }

    @Test fun everyMachineHasAWayToGetItExceptDive() {
        val without = ItemReference.machines(data).filter { !it.obtainable }
        assertEquals(listOf("HM08"), without.map { it.label })
    }

    @Test fun tm10IsPickupOnly() {
        val tm10 = ItemReference.machine(data, "tm10")!!
        assertEquals(listOf(ItemMethod.PICKUP), tm10.sources.map { it.method })
        assertEquals("Pickup", ItemReference.summary(data, tm10))
    }

    @Test fun sourcesCarryPricesAndOrderGiftsBeforeShops() {
        val tm = ItemReference.machines(data).first { s -> s.sources.any { it.method == ItemMethod.MART } && s.sources.size > 1 }
        val ranks = tm.sources.map { it.method }
        assertTrue(ranks.indexOf(ItemMethod.MART) > ranks.indexOfFirst { it != ItemMethod.MART })
        assertTrue(tm.sources.first { it.method == ItemMethod.MART }.price!! > 0)
    }

    @Test fun summaryNamesTheFirstPlaceAndCountsTheRest() {
        val tm28 = ItemReference.machine(data, "tm28")!!
        assertTrue(ItemReference.summary(data, tm28).startsWith("Cerulean City"))
    }

    @Test fun gotItIsPerRun() {
        val run = newRun()
        assertFalse(ItemReference.has(run, "tm28"))
        val got = RunEdits.setObtained(run, ItemReference.token("tm28"), true, 2)
        assertTrue(ItemReference.has(got, "tm28"))
        assertEquals(1, ItemReference.gotCount(got, ItemReference.machines(data)))
        // Marking an HM also meets the field-move gate that needs it (badge still required).
        assertTrue(ItemReference.token("hm03") == "item:hm03")
    }

    @Test fun keyItemsFilterToThoseThatUnlockEncounters() {
        val keys = ItemReference.keyItems(data, encountersOnly = true).map { it.id }
        assertTrue("old_rod" in keys || "silph_scope" in keys || "coin_case" in keys)
        assertTrue(ItemReference.keyItems(data, encountersOnly = false).size >= keys.size)
        assertTrue(ItemReference.hidden(data).all { it.method == ItemMethod.HIDDEN })
    }
}

class ItemsByLocationTest {
    private fun groups(filter: ItemFilter) = ItemReference.byLocation(data, filter)
    private fun placesOf(filter: ItemFilter, itemId: String) =
        groups(filter).filter { g -> g.entries.any { it.itemId == itemId } }

    @Test fun placesComeInStoryOrderWithPickupLast() {
        val tms = groups(ItemFilter.TMS)
        val orders = tms.filter { it.kind == ItemGroupKind.PLACE }.map { data.location(it.locationId!!)!!.order }
        assertEquals(orders.sorted(), orders)
        assertEquals(ItemGroupKind.PICKUP, tms.last().kind)
    }

    @Test fun tm28IsUnderCeruleanCity() {
        assertEquals("Cerulean City", placesOf(ItemFilter.TMS, "tm28").first().title)
    }

    @Test fun tm10IsUnderPickupAlone() {
        assertEquals(listOf("Anywhere: Pickup"), placesOf(ItemFilter.TMS, "tm10").map { it.title })
    }

    @Test fun aMultiSourceTmAppearsInEachPlaceWithThatPlacesSource() {
        val places = placesOf(ItemFilter.TMS, "tm28")
        assertEquals(listOf("cerulean_city", "celadon_city"), places.map { it.locationId })
        val methods = places.map { g -> g.entries.single { it.itemId == "tm28" }.sources.map { it.method } }
        assertEquals(listOf(listOf(ItemMethod.GIFT), listOf(ItemMethod.MART)), methods)
    }

    @Test fun everyObtainableMachineIsListed() {
        val listed = (groups(ItemFilter.TMS) + groups(ItemFilter.HMS)).flatMap { g -> g.entries.map { it.itemId } }.toSet()
        assertEquals(ItemReference.machines(data).filter { it.obtainable }.map { it.itemId }.toSet(), listed)
    }

    @Test fun keyItemsWithoutAPlacementComeLast() {
        val keys = groups(ItemFilter.KEY_ITEMS)
        assertEquals(ItemGroupKind.UNPLACED, keys.last().kind)
        assertEquals(
            ItemReference.keyItems(data, encountersOnly = false).map { it.id }.toSet(),
            keys.flatMap { g -> g.entries.map { it.itemId } }.toSet(),
        )
    }

    @Test fun hiddenItemsAreCollapsedPerPlace() {
        val mtMoon = groups(ItemFilter.HIDDEN).first { it.locationId == "mt_moon" }
        val mushroom = mtMoon.entries.single { it.itemId == "big_mushroom" }
        assertTrue(mushroom.sources.size > 1)
    }

    @Test fun sourceLinesNameThePartOfThePlace() {
        fun lines(id: String) = ItemReference.placementsOf(data, id).map { ItemReference.sourceLine(data, it) }
        assertEquals(listOf("B2F, item ball"), lines("tm46"))
        assertEquals(listOf("Gym, gift from Brock"), lines("tm39"))
        assertTrue("Department Store 2F, mart ¥2,000" in lines("tm28"))
        assertEquals(listOf("1F, item ball"), lines("hm07"))
        assertEquals("Game Corner, 4,000 coins", lines("tm13").single())
        assertTrue("North South Tunnel, hidden" in lines("antidote"))
        assertEquals(listOf("House 2, gift"), lines("good_rod"))
    }

    @Test fun finishedPlacesCanBeDropped() {
        val tms = groups(ItemFilter.TMS)
        val pickup = tms.last()
        var run = newRun()
        assertEquals(tms, ItemReference.unfinished(run, tms))
        run = RunEdits.setObtained(run, ItemReference.token("tm10"), true, 2)
        assertEquals(1, ItemReference.gotIn(run, pickup))
        assertEquals(tms - pickup, ItemReference.unfinished(run, tms))
    }
}

class EvolutionAndContextTest {
    @Test fun evolutionTextCoversMethodsAndGates() {
        val ivy = data.species("bulbasaur")!!.evolutions.single()
        assertEquals("Level 16", com.twentygx.tgxlocke.domain.logic.EvolutionText.method(ivy, data))
        val raichu = data.species("pikachu")!!.evolutions.single()
        assertEquals("Thunderstone", com.twentygx.tgxlocke.domain.logic.EvolutionText.method(raichu, data))
        val crobat = data.species("golbat")!!.evolutions.single()
        assertEquals("Needs the National Pokédex", com.twentygx.tgxlocke.domain.logic.EvolutionText.blocker(crobat, false, data.game))
        assertNull(com.twentygx.tgxlocke.domain.logic.EvolutionText.blocker(crobat, true, data.game))
        assertNull(com.twentygx.tgxlocke.domain.logic.EvolutionText.blocker(ivy, false, data.game))
        val umbreon = com.twentygx.tgxlocke.domain.model.Evolution("umbreon", com.twentygx.tgxlocke.domain.model.EvolutionMethod.FRIENDSHIP, condition = "night", possible = false)
        assertEquals("High friendship at night", com.twentygx.tgxlocke.domain.logic.EvolutionText.method(umbreon, data))
        assertEquals("Not possible in LeafGreen", com.twentygx.tgxlocke.domain.logic.EvolutionText.blocker(umbreon, true, data.game))
    }

    @Test fun howToGetNamesTheFirstPlaceOrTheEarlierStage() {
        val index = com.twentygx.tgxlocke.domain.logic.HowToGet.index(data)
        assertTrue(index["pidgey"]!!.startsWith("Route 1"))
        assertEquals("Evolves from Ivysaur", index["venusaur"])
        assertEquals("Starter", index["bulbasaur"])
    }

    @Test fun contextLevelPrefersTheNamedSlotThenTheTeam() {
        var run = newRun()
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(level = 13) }.ok()
        assertEquals(13, Learnsets.contextLevel(run, "bulbasaur", RouteBuilder.STARTER_KEY))
        assertEquals(13, Learnsets.contextLevel(run, "bulbasaur", null))
        assertNull(Learnsets.contextLevel(run, "pidgey", null))
        // A slot that holds another species gives no level for this one.
        assertNull(Learnsets.contextLevel(run, "pidgey", RouteBuilder.STARTER_KEY))
    }
}

class ReferenceDataMappingTest {
    @Test fun trainersMapWithLocationClassAndTopLevel() {
        val forest = data.trainers.filter { it.locationId == "viridian_forest" && !it.isBoss }
        assertTrue(forest.size >= 3)
        assertTrue(forest.all { it.className.isNotBlank() && it.partySize > 0 && it.maxLevel > 0 })
        assertTrue(data.trainers.any { it.isBoss && it.name == "Rival" })
        // Every trainer sits at a location the game data knows.
        assertEquals(emptyList<String>(), data.trainers.filter { data.location(it.locationId) == null }.map { it.id }.distinct().take(5))
    }

    @Test fun everyReferenceFieldTheScreensReadIsFilled() {
        assertTrue(data.species.all { it.baseStats != null && it.pokemondbUrl != null })
        assertTrue(data.species.any { it.versionExclusive == "firered" })
        assertTrue(data.species.any { !it.obtainable })
        assertEquals(15, data.tutors.count { it.oneTime })
        assertTrue(data.items.any { it.keyItem && it.unlocks != null })
        assertTrue(data.itemLocations.any { it.method == ItemMethod.HIDDEN })
        assertEquals(1, data.itemLocations.count { it.method == ItemMethod.PICKUP && it.itemId == "tm10" })
        assertTrue(data.abilityDescriptions.isNotEmpty())
        // Real learnsets carry egg moves and tutors.
        assertTrue(Learnsets.of(data, "pikachu").eggs.isNotEmpty())
    }
}
