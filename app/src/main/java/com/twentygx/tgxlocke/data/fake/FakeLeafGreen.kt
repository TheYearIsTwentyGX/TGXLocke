package com.twentygx.tgxlocke.data.fake

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.BossTeam
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterMethod.CAVE
import com.twentygx.tgxlocke.domain.model.EncounterMethod.GIFT
import com.twentygx.tgxlocke.domain.model.EncounterMethod.GOOD_ROD
import com.twentygx.tgxlocke.domain.model.EncounterMethod.GRASS
import com.twentygx.tgxlocke.domain.model.EncounterMethod.OLD_ROD
import com.twentygx.tgxlocke.domain.model.EncounterMethod.SUPER_ROD
import com.twentygx.tgxlocke.domain.model.EncounterMethod.SURF
import com.twentygx.tgxlocke.domain.model.EncounterMethod.TRADE
import com.twentygx.tgxlocke.domain.model.EncounterSlot
import com.twentygx.tgxlocke.domain.model.Evolution
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GenderRule
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.LearnsetEntry
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.domain.model.LocationKind
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory.PHYSICAL
import com.twentygx.tgxlocke.domain.model.MoveCategory.SPECIAL
import com.twentygx.tgxlocke.domain.model.MoveCategory.STATUS
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.PokemonType.BUG
import com.twentygx.tgxlocke.domain.model.PokemonType.ELECTRIC
import com.twentygx.tgxlocke.domain.model.PokemonType.FIGHTING
import com.twentygx.tgxlocke.domain.model.PokemonType.FIRE
import com.twentygx.tgxlocke.domain.model.PokemonType.FLYING
import com.twentygx.tgxlocke.domain.model.PokemonType.GHOST
import com.twentygx.tgxlocke.domain.model.PokemonType.GRASS as T_GRASS
import com.twentygx.tgxlocke.domain.model.PokemonType.GROUND
import com.twentygx.tgxlocke.domain.model.PokemonType.NORMAL
import com.twentygx.tgxlocke.domain.model.PokemonType.POISON
import com.twentygx.tgxlocke.domain.model.PokemonType.PSYCHIC
import com.twentygx.tgxlocke.domain.model.PokemonType.ROCK
import com.twentygx.tgxlocke.domain.model.PokemonType.STEEL
import com.twentygx.tgxlocke.domain.model.PokemonType.WATER
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.RequirementKind
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.Starter
import com.twentygx.tgxlocke.domain.model.StarterType
import com.twentygx.tgxlocke.domain.model.SubAreaGroup
import com.twentygx.tgxlocke.domain.model.TmLocation

/**
 * A small hand-written LeafGreen sample so every screen has something to show
 * before the generated dataset (data/games/leafgreen/) is wired in. Rates and levels
 * are close to the game but not checked against pret; do not treat them as reference.
 */
object FakeLeafGreen {
    val OldRod = Requirement(RequirementKind.ITEM, "old-rod", "Old Rod")
    val GoodRod = Requirement(RequirementKind.ITEM, "good-rod", "Good Rod")
    val SuperRod = Requirement(RequirementKind.ITEM, "super-rod", "Super Rod")
    val Surf = Requirement(RequirementKind.HM, "surf", "Surf")
    val SilphScope = Requirement(RequirementKind.ITEM, "silph-scope", "Silph Scope")
    val NationalDex = Requirement(RequirementKind.STORY, "national-dex", "National Dex")

    private val MtMoon = SubAreaGroup("mt-moon", "Mt. Moon")
    private val PokemonTower = SubAreaGroup("pokemon-tower", "Pokémon Tower")

    private fun sp(
        id: Int, name: String, types: List<PokemonType>, family: Int, abilities: List<String>,
        vararg evolutions: Evolution, gender: GenderRule = GenderRule.MIXED,
    ) = Species(id, name, types, family, abilities, evolutions.toList(), gender)

    private fun lv(to: Int, level: Int) = Evolution(to, "Level $level")

    private val species = listOf(
        sp(1, "Bulbasaur", listOf(T_GRASS, POISON), 1, listOf("Overgrow"), lv(2, 16)),
        sp(2, "Ivysaur", listOf(T_GRASS, POISON), 1, listOf("Overgrow"), lv(3, 32)),
        sp(3, "Venusaur", listOf(T_GRASS, POISON), 1, listOf("Overgrow")),
        sp(4, "Charmander", listOf(FIRE), 4, listOf("Blaze"), lv(5, 16)),
        sp(5, "Charmeleon", listOf(FIRE), 4, listOf("Blaze"), lv(6, 36)),
        sp(6, "Charizard", listOf(FIRE, FLYING), 4, listOf("Blaze")),
        sp(7, "Squirtle", listOf(WATER), 7, listOf("Torrent"), lv(8, 16)),
        sp(8, "Wartortle", listOf(WATER), 7, listOf("Torrent"), lv(9, 36)),
        sp(9, "Blastoise", listOf(WATER), 7, listOf("Torrent")),
        sp(10, "Caterpie", listOf(BUG), 10, listOf("Shield Dust"), lv(11, 7)),
        sp(11, "Metapod", listOf(BUG), 10, listOf("Shed Skin"), lv(12, 10)),
        sp(12, "Butterfree", listOf(BUG, FLYING), 10, listOf("Compound Eyes")),
        sp(13, "Weedle", listOf(BUG, POISON), 13, listOf("Shield Dust"), lv(14, 7)),
        sp(14, "Kakuna", listOf(BUG, POISON), 13, listOf("Shed Skin"), lv(15, 10)),
        sp(15, "Beedrill", listOf(BUG, POISON), 13, listOf("Swarm")),
        sp(16, "Pidgey", listOf(NORMAL, FLYING), 16, listOf("Keen Eye"), lv(17, 18)),
        sp(17, "Pidgeotto", listOf(NORMAL, FLYING), 16, listOf("Keen Eye"), lv(18, 36)),
        sp(18, "Pidgeot", listOf(NORMAL, FLYING), 16, listOf("Keen Eye")),
        sp(19, "Rattata", listOf(NORMAL), 19, listOf("Run Away", "Guts"), lv(20, 20)),
        sp(20, "Raticate", listOf(NORMAL), 19, listOf("Run Away", "Guts")),
        sp(21, "Spearow", listOf(NORMAL, FLYING), 21, listOf("Keen Eye"), lv(22, 20)),
        sp(22, "Fearow", listOf(NORMAL, FLYING), 21, listOf("Keen Eye")),
        sp(25, "Pikachu", listOf(ELECTRIC), 172, listOf("Static"), Evolution(26, "Thunder Stone")),
        sp(26, "Raichu", listOf(ELECTRIC), 172, listOf("Static")),
        sp(27, "Sandshrew", listOf(GROUND), 27, listOf("Sand Veil"), lv(28, 22)),
        sp(28, "Sandslash", listOf(GROUND), 27, listOf("Sand Veil")),
        sp(29, "Nidoran♀", listOf(POISON), 29, listOf("Poison Point"), lv(30, 16), gender = GenderRule.FEMALE_ONLY),
        sp(30, "Nidorina", listOf(POISON), 29, listOf("Poison Point"), Evolution(31, "Moon Stone"), gender = GenderRule.FEMALE_ONLY),
        sp(31, "Nidoqueen", listOf(POISON, GROUND), 29, listOf("Poison Point"), gender = GenderRule.FEMALE_ONLY),
        sp(32, "Nidoran♂", listOf(POISON), 32, listOf("Poison Point"), lv(33, 16), gender = GenderRule.MALE_ONLY),
        sp(33, "Nidorino", listOf(POISON), 32, listOf("Poison Point"), Evolution(34, "Moon Stone"), gender = GenderRule.MALE_ONLY),
        sp(34, "Nidoking", listOf(POISON, GROUND), 32, listOf("Poison Point"), gender = GenderRule.MALE_ONLY),
        sp(35, "Clefairy", listOf(NORMAL), 173, listOf("Cute Charm"), Evolution(36, "Moon Stone")),
        sp(36, "Clefable", listOf(NORMAL), 173, listOf("Cute Charm")),
        sp(39, "Jigglypuff", listOf(NORMAL), 174, listOf("Cute Charm"), Evolution(40, "Moon Stone")),
        sp(40, "Wigglytuff", listOf(NORMAL), 174, listOf("Cute Charm")),
        sp(41, "Zubat", listOf(POISON, FLYING), 41, listOf("Inner Focus"), lv(42, 22)),
        sp(42, "Golbat", listOf(POISON, FLYING), 41, listOf("Inner Focus"), Evolution(169, "Friendship", requiresNationalDex = true)),
        sp(169, "Crobat", listOf(POISON, FLYING), 41, listOf("Inner Focus")),
        sp(46, "Paras", listOf(BUG, T_GRASS), 46, listOf("Effect Spore"), lv(47, 24)),
        sp(47, "Parasect", listOf(BUG, T_GRASS), 46, listOf("Effect Spore")),
        sp(60, "Poliwag", listOf(WATER), 60, listOf("Water Absorb", "Damp"), lv(61, 25)),
        sp(
            61, "Poliwhirl", listOf(WATER), 60, listOf("Water Absorb", "Damp"),
            Evolution(62, "Water Stone"), Evolution(186, "Trade holding King's Rock", requiresNationalDex = true),
        ),
        sp(62, "Poliwrath", listOf(WATER, FIGHTING), 60, listOf("Water Absorb", "Damp")),
        sp(186, "Politoed", listOf(WATER), 60, listOf("Water Absorb", "Damp")),
        sp(63, "Abra", listOf(PSYCHIC), 63, listOf("Synchronize", "Inner Focus"), lv(64, 16)),
        sp(64, "Kadabra", listOf(PSYCHIC), 63, listOf("Synchronize", "Inner Focus"), Evolution(65, "Trade")),
        sp(65, "Alakazam", listOf(PSYCHIC), 63, listOf("Synchronize", "Inner Focus")),
        sp(69, "Bellsprout", listOf(T_GRASS, POISON), 69, listOf("Chlorophyll"), lv(70, 21)),
        sp(70, "Weepinbell", listOf(T_GRASS, POISON), 69, listOf("Chlorophyll"), Evolution(71, "Leaf Stone")),
        sp(71, "Victreebel", listOf(T_GRASS, POISON), 69, listOf("Chlorophyll")),
        sp(74, "Geodude", listOf(ROCK, GROUND), 74, listOf("Rock Head", "Sturdy"), lv(75, 25)),
        sp(75, "Graveler", listOf(ROCK, GROUND), 74, listOf("Rock Head", "Sturdy"), Evolution(76, "Trade")),
        sp(76, "Golem", listOf(ROCK, GROUND), 74, listOf("Rock Head", "Sturdy")),
        sp(
            79, "Slowpoke", listOf(WATER, PSYCHIC), 79, listOf("Oblivious", "Own Tempo"),
            lv(80, 37), Evolution(199, "Trade holding King's Rock", requiresNationalDex = true),
        ),
        sp(80, "Slowbro", listOf(WATER, PSYCHIC), 79, listOf("Oblivious", "Own Tempo")),
        sp(199, "Slowking", listOf(WATER, PSYCHIC), 79, listOf("Oblivious", "Own Tempo")),
        sp(92, "Gastly", listOf(GHOST, POISON), 92, listOf("Levitate"), lv(93, 25)),
        sp(93, "Haunter", listOf(GHOST, POISON), 92, listOf("Levitate"), Evolution(94, "Trade")),
        sp(94, "Gengar", listOf(GHOST, POISON), 92, listOf("Levitate")),
        sp(95, "Onix", listOf(ROCK, GROUND), 95, listOf("Rock Head", "Sturdy"), Evolution(208, "Trade holding Metal Coat", requiresNationalDex = true)),
        sp(208, "Steelix", listOf(STEEL, GROUND), 95, listOf("Rock Head", "Sturdy")),
        sp(104, "Cubone", listOf(GROUND), 104, listOf("Rock Head", "Lightning Rod"), lv(105, 28)),
        sp(105, "Marowak", listOf(GROUND), 104, listOf("Rock Head", "Lightning Rod")),
        sp(118, "Goldeen", listOf(WATER), 118, listOf("Swift Swim", "Water Veil"), lv(119, 33)),
        sp(119, "Seaking", listOf(WATER), 118, listOf("Swift Swim", "Water Veil")),
        sp(120, "Staryu", listOf(WATER), 120, listOf("Illuminate", "Natural Cure"), Evolution(121, "Water Stone"), gender = GenderRule.GENDERLESS),
        sp(121, "Starmie", listOf(WATER, PSYCHIC), 120, listOf("Illuminate", "Natural Cure"), gender = GenderRule.GENDERLESS),
        sp(122, "Mr. Mime", listOf(PSYCHIC), 122, listOf("Soundproof")),
        sp(129, "Magikarp", listOf(WATER), 129, listOf("Swift Swim"), lv(130, 20)),
        sp(130, "Gyarados", listOf(WATER, FLYING), 129, listOf("Intimidate")),
        sp(138, "Omanyte", listOf(ROCK, WATER), 138, listOf("Swift Swim", "Shell Armor"), lv(139, 40)),
        sp(139, "Omastar", listOf(ROCK, WATER), 138, listOf("Swift Swim", "Shell Armor")),
        sp(140, "Kabuto", listOf(ROCK, WATER), 140, listOf("Swift Swim", "Battle Armor"), lv(141, 40)),
        sp(141, "Kabutops", listOf(ROCK, WATER), 140, listOf("Swift Swim", "Battle Armor")),
    )

    // Gen 3 splits physical and special by type, so Swift (Normal) is physical here.
    private val moves = listOf(
        Move("tackle", "Tackle", NORMAL, PHYSICAL, 35, 95, 35),
        Move("scratch", "Scratch", NORMAL, PHYSICAL, 40, 100, 35),
        Move("growl", "Growl", NORMAL, STATUS, null, 100, 40),
        Move("tail-whip", "Tail Whip", NORMAL, STATUS, null, 100, 30),
        Move("defense-curl", "Defense Curl", NORMAL, STATUS, null, null, 40),
        Move("harden", "Harden", NORMAL, STATUS, null, null, 30),
        Move("bind", "Bind", NORMAL, PHYSICAL, 15, 75, 20),
        Move("quick-attack", "Quick Attack", NORMAL, PHYSICAL, 40, 100, 30),
        Move("swift", "Swift", NORMAL, PHYSICAL, 60, null, 20),
        Move("recover", "Recover", NORMAL, STATUS, null, null, 20),
        Move("sand-attack", "Sand-Attack", GROUND, STATUS, null, 100, 15),
        Move("gust", "Gust", FLYING, PHYSICAL, 40, 100, 35),
        Move("ember", "Ember", FIRE, SPECIAL, 40, 100, 25),
        Move("metal-claw", "Metal Claw", STEEL, PHYSICAL, 50, 95, 35),
        Move("smokescreen", "Smokescreen", NORMAL, STATUS, null, 100, 20),
        Move("bubble", "Bubble", WATER, SPECIAL, 20, 100, 30),
        Move("withdraw", "Withdraw", WATER, STATUS, null, null, 40),
        Move("water-gun", "Water Gun", WATER, SPECIAL, 40, 100, 25),
        Move("water-pulse", "Water Pulse", WATER, SPECIAL, 60, 100, 20),
        Move("leech-seed", "Leech Seed", T_GRASS, STATUS, null, 90, 10),
        Move("vine-whip", "Vine Whip", T_GRASS, SPECIAL, 35, 100, 10),
        Move("poison-powder", "Poison Powder", POISON, STATUS, null, 75, 35),
        Move("bullet-seed", "Bullet Seed", T_GRASS, SPECIAL, 10, 100, 30),
        Move("rock-throw", "Rock Throw", ROCK, PHYSICAL, 50, 90, 15),
        Move("rock-tomb", "Rock Tomb", ROCK, PHYSICAL, 50, 80, 10),
        Move("dig", "Dig", GROUND, PHYSICAL, 60, 100, 10),
        Move("flash", "Flash", NORMAL, STATUS, null, 70, 20),
        Move("confusion", "Confusion", PSYCHIC, SPECIAL, 50, 100, 25),
        Move("teleport", "Teleport", PSYCHIC, STATUS, null, null, 20),
        Move("leer", "Leer", NORMAL, STATUS, null, 100, 30),
        Move("peck", "Peck", FLYING, PHYSICAL, 35, 100, 35),
        Move("splash", "Splash", NORMAL, STATUS, null, null, 40),
    )

    private fun lu(vararg pairs: Pair<String, Int>) = pairs.map { (m, l) -> LearnsetEntry(m, LearnMethod.LEVEL_UP, l) }
    private fun tm(vararg ids: String) = ids.map { LearnsetEntry(it, LearnMethod.TM) }

    private val learnsets = mapOf(
        1 to lu("tackle" to 1, "growl" to 4, "leech-seed" to 7, "vine-whip" to 10, "poison-powder" to 15) + tm("bullet-seed", "flash"),
        4 to lu("scratch" to 1, "growl" to 1, "ember" to 7, "metal-claw" to 13, "smokescreen" to 19) + tm("dig", "rock-tomb"),
        7 to lu("tackle" to 1, "tail-whip" to 4, "bubble" to 7, "withdraw" to 10, "water-gun" to 13) + tm("water-pulse", "dig", "rock-tomb"),
        16 to lu("tackle" to 1, "sand-attack" to 5, "gust" to 9, "quick-attack" to 13),
        19 to lu("tackle" to 1, "tail-whip" to 1, "quick-attack" to 7) + tm("dig", "water-pulse"),
        21 to lu("peck" to 1, "growl" to 1, "leer" to 7),
        74 to lu("tackle" to 1, "defense-curl" to 6, "rock-throw" to 11) + tm("rock-tomb", "dig"),
        95 to lu("tackle" to 1, "harden" to 1, "bind" to 9, "rock-throw" to 13) + tm("rock-tomb", "dig"),
        120 to lu("tackle" to 1, "harden" to 1, "water-gun" to 6) + tm("water-pulse", "flash"),
        129 to lu("splash" to 1, "tackle" to 15),
    )

    private fun wild(id: Int, method: EncounterMethod, rate: Int, min: Int, max: Int = min, vararg req: Requirement) =
        EncounterSlot(id, method, rate, min, max, req.toList())

    private val locations = listOf(
        Location("pallet-town", "Pallet Town", 10, LocationKind.TOWN),
        Location(
            "route-1", "Route 1", 20, LocationKind.ROUTE,
            listOf(wild(16, GRASS, 50, 2, 5), wild(19, GRASS, 50, 2, 4)),
        ),
        Location(
            "route-22", "Route 22", 30, LocationKind.ROUTE,
            listOf(
                wild(19, GRASS, 45, 2, 5), wild(29, GRASS, 25, 2, 6), wild(32, GRASS, 20, 2, 6), wild(21, GRASS, 10, 3, 5),
                wild(60, SURF, 100, 20, 30, Surf),
                wild(129, OLD_ROD, 100, 5, 5, OldRod),
                wild(60, GOOD_ROD, 60, 5, 15, GoodRod), wild(118, GOOD_ROD, 40, 5, 15, GoodRod),
                wild(60, SUPER_ROD, 40, 15, 25, SuperRod), wild(118, SUPER_ROD, 60, 15, 25, SuperRod),
            ),
        ),
        Location(
            "route-2", "Route 2", 40, LocationKind.ROUTE,
            listOf(
                wild(16, GRASS, 45, 2, 5), wild(19, GRASS, 45, 2, 5), wild(10, GRASS, 5, 4, 5), wild(13, GRASS, 5, 4, 5),
                EncounterSlot(122, TRADE, minLevel = 12, note = "Trade an Abra"),
            ),
        ),
        Location(
            "viridian-forest", "Viridian Forest", 50, LocationKind.FOREST,
            listOf(
                wild(10, GRASS, 40, 3, 5), wild(11, GRASS, 10, 4, 6), wild(13, GRASS, 40, 3, 5),
                wild(14, GRASS, 5, 4, 6), wild(25, GRASS, 5, 3, 5),
            ),
        ),
        Location("pewter-city", "Pewter City", 55, LocationKind.TOWN),
        Location(
            "route-3", "Route 3", 60, LocationKind.ROUTE,
            listOf(
                wild(21, GRASS, 35, 6, 8), wild(16, GRASS, 30, 6, 8), wild(29, GRASS, 14, 6, 7),
                wild(39, GRASS, 10, 3, 7), wild(27, GRASS, 11, 6, 7),
            ),
        ),
        Location(
            "mt-moon-1f", "Mt. Moon 1F", 70, LocationKind.CAVE,
            listOf(wild(41, CAVE, 69, 7, 10), wild(74, CAVE, 25, 7, 9), wild(46, CAVE, 5, 8, 8), wild(35, CAVE, 1, 8, 8)),
            subAreaGroup = MtMoon,
        ),
        Location(
            "mt-moon-b1f", "Mt. Moon B1F", 71, LocationKind.CAVE,
            listOf(wild(41, CAVE, 49, 7, 10), wild(74, CAVE, 30, 7, 10), wild(46, CAVE, 15, 7, 10), wild(35, CAVE, 6, 8, 10)),
            subAreaGroup = MtMoon,
        ),
        Location(
            "mt-moon-b2f", "Mt. Moon B2F", 72, LocationKind.CAVE,
            listOf(
                wild(41, CAVE, 49, 8, 11), wild(74, CAVE, 30, 9, 10), wild(46, CAVE, 15, 10, 12), wild(35, CAVE, 6, 10, 12),
                EncounterSlot(138, GIFT, minLevel = 5, choiceGroup = "fossil", note = "Helix Fossil, revived on Cinnabar Island"),
                EncounterSlot(140, GIFT, minLevel = 5, choiceGroup = "fossil", note = "Dome Fossil, revived on Cinnabar Island"),
            ),
            subAreaGroup = MtMoon,
        ),
        Location(
            "route-4", "Route 4", 80, LocationKind.ROUTE,
            listOf(
                wild(19, GRASS, 35, 8, 12), wild(21, GRASS, 35, 8, 12), wild(27, GRASS, 30, 6, 12),
                EncounterSlot(129, GIFT, minLevel = 5, note = "Sold for ₽500 in the Pokémon Center"),
                wild(129, OLD_ROD, 100, 5, 5, OldRod),
                wild(60, GOOD_ROD, 60, 5, 15, GoodRod), wild(118, GOOD_ROD, 40, 5, 15, GoodRod),
                wild(79, SUPER_ROD, 40, 15, 25, SuperRod), wild(118, SUPER_ROD, 60, 15, 25, SuperRod),
            ),
        ),
        Location("cerulean-city", "Cerulean City", 90, LocationKind.TOWN),
        Location(
            "route-24", "Route 24", 100, LocationKind.ROUTE,
            listOf(
                wild(10, GRASS, 20, 7, 7), wild(13, GRASS, 20, 7, 7), wild(14, GRASS, 5, 8, 8),
                wild(16, GRASS, 15, 11, 13), wild(63, GRASS, 15, 8, 12), wild(69, GRASS, 25, 12, 14),
                wild(79, SURF, 100, 20, 40, Surf),
            ),
        ),
        Location(
            "pokemon-tower-3f", "Pokémon Tower 3F", 200, LocationKind.BUILDING,
            listOf(wild(92, CAVE, 90, 13, 19, SilphScope), wild(104, CAVE, 9, 15, 17, SilphScope), wild(93, CAVE, 1, 20, 20, SilphScope)),
            subAreaGroup = PokemonTower,
            requirements = listOf(SilphScope),
        ),
        Location(
            "pokemon-tower-4f", "Pokémon Tower 4F", 201, LocationKind.BUILDING,
            listOf(wild(92, CAVE, 86, 13, 19, SilphScope), wild(104, CAVE, 9, 15, 17, SilphScope), wild(93, CAVE, 5, 20, 20, SilphScope)),
            subAreaGroup = PokemonTower,
            requirements = listOf(SilphScope),
        ),
    )

    private fun rivalTeam(starter: StarterType, starterLevel: Int, vararg rest: BossPokemon): BossTeam {
        // The rival takes the starter strong against the player's.
        val rivalStarter = when (starter) {
            StarterType.GRASS -> 4
            StarterType.FIRE -> 7
            StarterType.WATER -> 1
        }
        return BossTeam(starter, rest.toList() + BossPokemon(rivalStarter, starterLevel))
    }

    private fun rivalTeams(starterLevel: Int, vararg rest: BossPokemon) =
        StarterType.entries.map { rivalTeam(it, starterLevel, *rest) }

    private val bosses = listOf(
        Boss(
            "rival-lab", "Rival", "Professor Oak's lab", BossGroup.RIVAL, "pallet-town",
            rivalTeams(5),
        ),
        Boss(
            "rival-route-22", "Rival", "Route 22", BossGroup.RIVAL, "route-22",
            rivalTeams(9, BossPokemon(16, 9, listOf("tackle", "sand-attack"))),
        ),
        Boss(
            "brock", "Brock", "Pewter City Gym", BossGroup.GYM_LEADER, "pewter-city",
            listOf(
                BossTeam(
                    pokemon = listOf(
                        BossPokemon(74, 12, listOf("tackle", "defense-curl"), "Rock Head"),
                        BossPokemon(95, 14, listOf("tackle", "bind", "rock-tomb", "harden"), "Rock Head"),
                    ),
                ),
            ),
            badge = "Boulder Badge",
            reward = "TM39 Rock Tomb",
        ),
        Boss(
            "rocket-mt-moon", "Rocket grunt", "Mt. Moon B2F", BossGroup.EVIL_TEAM, "mt-moon-b2f",
            listOf(BossTeam(pokemon = listOf(BossPokemon(19, 13, listOf("tackle", "tail-whip", "quick-attack")), BossPokemon(41, 13)))),
        ),
        Boss(
            "rival-cerulean", "Rival", "Cerulean City", BossGroup.RIVAL, "cerulean-city",
            rivalTeams(
                18,
                BossPokemon(17, 17, listOf("gust", "quick-attack", "sand-attack")),
                BossPokemon(63, 16, listOf("teleport")),
                BossPokemon(19, 15, listOf("tackle", "quick-attack", "tail-whip")),
            ),
            order = 0,
        ),
        Boss(
            "misty", "Misty", "Cerulean City Gym", BossGroup.GYM_LEADER, "cerulean-city",
            listOf(
                BossTeam(
                    pokemon = listOf(
                        BossPokemon(120, 18, listOf("tackle", "harden", "water-pulse"), "Natural Cure"),
                        BossPokemon(121, 21, listOf("swift", "recover", "water-pulse", "harden"), "Natural Cure", "Sitrus Berry"),
                    ),
                ),
            ),
            badge = "Cascade Badge",
            reward = "TM03 Water Pulse",
            order = 1,
        ),
    )

    private val tms = listOf(
        TmLocation("TM39", "rock-tomb", "pewter-city", "Reward for beating Brock"),
        TmLocation("TM09", "bullet-seed", "mt-moon-1f", "Item ball"),
        TmLocation("HM05", "flash", "route-2", "From Professor Oak's aide once you own 10 species"),
        TmLocation("TM03", "water-pulse", "cerulean-city", "Reward for beating Misty"),
        TmLocation("TM28", "dig", "cerulean-city", "From the man in the house Team Rocket robbed"),
    )

    val data: GameData = GameData(
        game = Game(GameId.LeafGreen, "LeafGreen", "Kanto", 3),
        species = species,
        moves = moves,
        learnsets = learnsets,
        locations = locations,
        bosses = bosses,
        tmLocations = tms,
        starters = listOf(Starter(1, StarterType.GRASS), Starter(4, StarterType.FIRE), Starter(7, StarterType.WATER)),
        starterLocationId = "pallet-town",
    )
}
