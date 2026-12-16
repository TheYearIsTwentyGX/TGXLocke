package com.twentygx.tgxlocke.domain.model

import kotlinx.serialization.Serializable

/**
 * Static game data, shaped after the data contract in docs/data-schema.md so the
 * generated JSON under data/games/<game id>/ maps onto it field for field. Ids are the
 * contract's snake_case strings (species `bulbasaur`, move `rock_tomb`, location
 * `mt_moon`, area `mt_moon_b1f`). Nothing here is user data.
 */
@JvmInline
@Serializable
value class GameId(val value: String) {
    companion object {
        /** For tests and fixtures only: no screen or rule names a game. */
        val LeafGreen = GameId("leafgreen")
    }
}

/** A design token the New run picker tints a game's card with (docs/design.md, "Palette"). */
enum class GameAccent {
    LEAF, TIDE, OCHRE, BERRY, GOLD, SLATE;

    companion object {
        fun fromId(id: String?): GameAccent = entries.firstOrNull { it.name.equals(id, ignoreCase = true) } ?: SLATE
    }
}

/**
 * One game the app knows: an entry of the registry, [com.twentygx.tgxlocke.domain.repo.GameDataRepository.games].
 * Mainline games and ROM hacks alike; a hack carries [hack] (its base game). A game with no data
 * yet comes from `data/registry.json` and is [GameStatus.COMING_SOON]. [GameData.game] is the same type.
 */
data class Game(
    val id: GameId,
    /** Short name, without "Pokémon ": `FireRed`. */
    val name: String,
    val region: String,
    val generation: Int,
    val status: GameStatus = GameStatus.COMPLETE,
    /** PokeAPI-style version group id (`firered_leafgreen`, `platinum`); see [VersionGroups]. */
    val versionGroup: String? = VersionGroups.forGame(id.value)?.id,
    val mechanics: Mechanics = VersionGroups.mechanicsFor(versionGroup, generation),
    /** Set for ROM hacks: the base game and provenance. */
    val hack: HackInfo? = null,
    /** For a ROM hack, the short name of the original game under it (`Emerald`), through any difficulty variant. */
    val hackOfName: String? = null,
    /** The villain team's name for labels: "Team Rocket", "Team Galactic". */
    val evilTeam: String = "Team Rocket",
    /** The paired version (`leafgreen` for FireRed), and its short name, for "Only in Pokémon …" notes. */
    val counterpart: GameId? = null,
    val counterpartName: String? = null,
    /** The picker card's tint, from the registry. */
    val accent: GameAccent = GameAccent.SLATE,
    /** The game's key in a nuzlocke.app save (`fr`), from the registry. */
    val nzsav: String? = null,
    /** The player characters a run picks from, when bosses differ by them (Brendan, May); empty otherwise. */
    val players: List<PlayerCharacter> = emptyList(),
    /** The rival's paths, where its teams follow how early battles went rather than the starter (Yellow); null elsewhere. */
    val rivalPaths: RivalPaths? = null,
    /** Every known game's short name by id (the registry's), for wording that names another game. */
    val gameNames: Map<String, String> = emptyMap(),
    /** Advice for choosing rules in this game (the Exp. Share that can't be turned off): shown, never enforced. */
    val ruleHints: List<String> = emptyList(),
    /**
     * The story can be played in any order (Scarlet and Violet's three storylines): a run may
     * reorder its route line ([Run.storyOrder]), within what the gates allow. See `StoryOrder`.
     */
    val freeOrder: Boolean = false,
) {
    val isPreview: Boolean get() = status == GameStatus.PREVIEW
    /** A ROM hack, or a variant of one; a mode of the original game ([HackInfo.mode]) is listed with its generation instead. */
    val isHack: Boolean get() = hack != null && !hack.mode

    /** A mode's own name, from the parenthesis of its game name (`Black 2 (Challenge Mode)` gives `Challenge Mode`); null for any other game. */
    val modeName: String? get() = if (hack?.mode == true) name.substringAfter(" (", "").removeSuffix(")").ifEmpty { null } else null

    /** The name without its mode (`Black 2`), for a card that shows the mode on its own line. */
    val nameWithoutMode: String get() = if (modeName != null) name.substringBefore(" (") else name

    /** A run can be started in it. */
    val supported: Boolean get() = status == GameStatus.COMPLETE

    /** `Pokémon FireRed`. */
    val fullName: String get() = "Pokémon $name"

    /** The short name of [gameId]: the registry's, the paired version's when it is that, else a tidied id. */
    fun nameOf(gameId: String): String =
        gameNames[gameId] ?: if (gameId == counterpart?.value && counterpartName != null) counterpartName else GameData.prettify(gameId)
}

/**
 * Every real type of any generation; ids are the contract's (`fire`, `water`…). A game uses
 * the subset in its chart ([GameData.types]): Gen 1 has no Dark or Steel, Fairy is Gen 6 on.
 */
enum class PokemonType(val label: String) {
    NORMAL("Normal"), FIRE("Fire"), WATER("Water"), GRASS("Grass"), ELECTRIC("Electric"),
    ICE("Ice"), FIGHTING("Fighting"), POISON("Poison"), GROUND("Ground"), FLYING("Flying"),
    PSYCHIC("Psychic"), BUG("Bug"), ROCK("Rock"), GHOST("Ghost"), DRAGON("Dragon"),
    DARK("Dark"), STEEL("Steel"), FAIRY("Fairy"),
    ;

    val id: String get() = name.lowercase()

    companion object {
        fun fromId(id: String): PokemonType? = entries.firstOrNull { it.id == id }
    }
}

/** From the contract's `female_percent`: null genderless, 0 male only, 100 female only. */
enum class GenderRule {
    MIXED, MALE_ONLY, FEMALE_ONLY, GENDERLESS;

    companion object {
        fun fromFemalePercent(percent: Double?): GenderRule = when (percent) {
            null -> GENDERLESS
            0.0 -> MALE_ONLY
            100.0 -> FEMALE_ONLY
            else -> MIXED
        }
    }
}

/** Gen 3 base stats; ids match the contract (`hp`, `atk`, `def`, `spa`, `spd`, `spe`). */
data class BaseStats(val hp: Int, val atk: Int, val def: Int, val spa: Int, val spd: Int, val spe: Int) {
    val total: Int get() = hp + atk + def + spa + spd + spe
}

data class Species(
    val id: String,
    /** National Dex number, for display and ordering. */
    val dex: Int,
    val name: String,
    val types: List<PokemonType>,
    /** Root of the evolution line (babies included): the dupes clause matches on this. */
    val family: String,
    /** Ability ids; [GameData.abilityName] gives display names. */
    val abilities: List<String>,
    val evolutions: List<Evolution> = emptyList(),
    /** Gen 5's Hidden Ability (Dream World, Hidden Grottoes), when the species has one apart from [abilities]. */
    val hiddenAbility: String? = null,
    val gender: GenderRule = GenderRule.MIXED,
    val baseStats: BaseStats? = null,
    val evolvesFrom: String? = null,
    /** Sprite paths relative to `data/` (`shared/gen3/sprites/icon/bulbasaur-<sha8>.png`); bundled as assets. */
    val frontSprite: String? = null,
    val iconSprite: String? = null,
    val catchRate: Int? = null,
    /** `medium_fast`, `slow`… as in the contract. */
    val growthRate: String? = null,
    val eggGroups: List<String> = emptyList(),
    /** Non-zero EV yields by stat id. */
    val evYield: Map<String, Int> = emptyMap(),
    /** The game id whose pool holds this family when the counterpart's does not. */
    val versionExclusive: String? = null,
    /** The family can be obtained in this game without trading. */
    val obtainable: Boolean = true,
    val pokemondbUrl: String? = null,
) {
    /** Every ability a caught one can have: its regular abilities, then its Hidden Ability. */
    val allAbilities: List<String> get() = (abilities + listOfNotNull(hiddenAbility)).distinct()
}

enum class EvolutionMethod { LEVEL, ITEM, TRADE, TRADE_ITEM, FRIENDSHIP, BEAUTY }

data class Evolution(
    val to: String,
    val method: EvolutionMethod,
    val level: Int? = null,
    /** Item id for ITEM and TRADE_ITEM. */
    val item: String? = null,
    /** FRLG cancels this evolution until the National Dex is obtained. */
    val requiresNationalDex: Boolean = false,
    /** False for evolutions the game cannot perform (Espeon/Umbreon in FRLG). */
    val possible: Boolean = true,
    /** The contract's `condition`: `day`, `atk_gt_def`, `personality_silcoon`… */
    val condition: String? = null,
)

enum class MoveCategory { PHYSICAL, SPECIAL, STATUS }

data class Move(
    val id: String,
    val name: String,
    val type: PokemonType,
    val category: MoveCategory,
    /** Null for status moves; 1 means variable damage, as in the contract. */
    val power: Int? = null,
    /** Null or 0 means it never misses. */
    val accuracy: Int? = null,
    val pp: Int,
    val priority: Int = 0,
    /** Secondary effect chance in percent; 0 when there is none. */
    val effectChance: Int = 0,
    /** Decomp `EFFECT_*`, lowercased (`poison_hit`). */
    val effect: String? = null,
    val description: String? = null,
)

enum class LearnMethod { LEVEL_UP, MACHINE, TUTOR, EGG }

data class LearnsetEntry(
    val moveId: String,
    val method: LearnMethod,
    /** Level for [LearnMethod.LEVEL_UP]. */
    val level: Int? = null,
)

/**
 * A wild encounter method: the contract's `method` value (docs/data-schema.md). The set is
 * open: methods of later generations (`headbutt`, `horde`, `sos`, `overworld`…) are known by
 * [CATALOGUE] for their labels and order, and an id nobody listed still loads, with a tidied label.
 */
@JvmInline
value class EncounterMethod(val id: String) {
    private val known: Known? get() = CATALOGUE[id]

    val label: String get() = known?.label ?: GameData.prettify(id)

    /** Display order: the catalogue's, unknown methods last. */
    val sortOrder: Int get() = known?.order ?: Int.MAX_VALUE

    /** A fishing rod: the "one encounter per rod" rule gives each its own slot. */
    val isRod: Boolean get() = known?.rod == true

    /** Calling for help (SOS) or the Island Scan: a run counts them only when [Ruleset.sosAndIslandScan] opts in. */
    val isOptIn: Boolean get() = id == "sos" || id == "island_scan"

    /** A Grand Underground Hideaway's Pokémon: a run counts them only when [Ruleset.hideaways] opts in. */
    val isHideaway: Boolean get() = id == "hideaway"
    /** A Max Raid den: a run counts it only when [Ruleset.maxRaidDens] opts in. */
    val isRaidDen: Boolean get() = id == "max_raid"

    /** A Tera Raid Battle: a run counts it only when [Ruleset.teraRaids] opts in. */
    val isTeraRaid: Boolean get() = id == "tera_raid"

    private class Known(val label: String, val order: Int, val rod: Boolean = false)

    companion object {
        val LAND = EncounterMethod("land")
        val SURF = EncounterMethod("surf")
        val ROCK_SMASH = EncounterMethod("rock_smash")
        val OLD_ROD = EncounterMethod("old_rod")
        val GOOD_ROD = EncounterMethod("good_rod")
        val SUPER_ROD = EncounterMethod("super_rod")

        private val CATALOGUE: Map<String, Known> = listOf(
            "land" to "Grass or cave", "safari" to "Safari Zone", "dark_grass" to "Dark grass", "rustling_grass" to "Rustling grass",
            // Gen 6 terrain: X and Y's grass colours, swamp and snow, the flower beds; Omega Ruby and Alpha Sapphire's sand.
            "tall_grass" to "Tall grass", "swamp" to "Swamp", "snow" to "Snow", "sand" to "Sand",
            "yellow_flowers" to "Yellow flowers", "red_flowers" to "Red flowers", "purple_flowers" to "Purple flowers", "rough_terrain" to "Rough terrain",
            "surf" to "Surfing", "rippling_water" to "Rippling water", "seaweed" to "Seaweed", "rock_smash" to "Rock Smash", "headbutt" to "Headbutt",
            "old_rod" to "Old Rod", "good_rod" to "Good Rod", "super_rod" to "Super Rod", "fishing_bubbles" to "Fishing in bubbles",
            "dust_cloud" to "Dust cloud", "shadows" to "Flying shadows", "honey_tree" to "Honey tree", "horde" to "Horde",
            // X and Y's ambushes: a Pokémon drops, rustles or pops out.
            "ceiling" to "From the ceiling", "rustling_bush" to "Rustling bush", "dirt" to "Dirt pile", "sky" to "From the sky", "trash_can" to "Trash can",
            // Sun and Moon's one rod, and the ambushes of Alola: a tree shakes, sand swirls, water splashes, a berry pile is shaken.
            "fishing_rod" to "Fishing Rod", "rustling_tree" to "Rustling tree", "sand_cloud" to "Sand cloud", "water_splashes" to "Water splashes",
            "berry_pile" to "Berry pile", "chase" to "Fleeing Pokémon",
            "sos" to "SOS call", "island_scan" to "Island Scan", "hideaway" to "Hideaway", "overworld" to "Overworld", "symbol" to "Symbol encounter",
            // Sword and Shield: the overworld Pokémon in the air, under the ground and on the water, and Berry trees.
            "overworld_flying" to "Overworld (flying)", "overworld_ground" to "Overworld (ground)", "overworld_water" to "Overworld (water)",
            "berry_tree" to "Berry tree", "wanderer" to "Wanderer", "wanderer_water" to "Wanderer (water)", "bug_contest" to "Bug-Catching Contest", "raid" to "Raid",
            "max_raid" to "Max Raid", "tera_raid" to "Tera Raid", "gift_egg" to "Gift egg", "trade" to "Trade",
            // Scarlet and Violet: a Pokémon always standing at the same spot, and the Terastallized ones.
            "fixed" to "Fixed spawn", "fixed_tera" to "Fixed spawn (Terastallized)",
        ).mapIndexed { i, (id, label) -> id to Known(label, i, rod = id.endsWith("_rod")) }.toMap()

        /** Every catalogued method, in display order. */
        val known: List<EncounterMethod> get() = CATALOGUE.keys.map(::EncounterMethod)

        fun fromId(id: String): EncounterMethod = EncounterMethod(id)
    }
}

/**
 * An encounter condition from the contract: a circumstance, not a gate. `time:night`,
 * `season:winter`, `weather:rain`, `swarm` (or `swarm:<species>`), `radar`, `dual_slot:ruby`… Rates sum to 100 per
 * method and set of conditions; a table without conditions is the default one.
 */
object EncounterConditions {
    private val TIME = mapOf("morning" to "Morning", "day" to "Day", "dusk" to "Dusk", "night" to "Night")

    /** Sword and Shield's weather, by the names the games show. */
    private val WEATHER = mapOf(
        "normal" to "Clear", "overcast" to "Cloudy", "raining" to "Rain", "intense_sun" to "Harsh sunlight", "snowing" to "Snow",
        "snowstorm" to "Blizzard",
    )

    /** [nameOf] words a game id (`dual_slot:firered`): pass [Game.nameOf]. */
    fun label(token: String, nameOf: (String) -> String = GameData::prettify): String {
        val kind = token.substringBefore(':')
        val value = token.substringAfter(':', "")
        return when (kind) {
            "time" -> TIME[value] ?: GameData.prettify(value)
            // Scarlet and Violet's biomes: `biome:rocky_area` reads "Rocky area".
            "biome" -> value.replace('_', ' ').replaceFirstChar { it.uppercase() }
            "season" -> GameData.prettify(value)
            "weather" -> WEATHER[value] ?: GameData.prettify(value)
            // Raids by star rating: `stars:3` reads "3★" (the method says Max Raid or Tera Raid).
            "stars" -> "$value★"
            // A place with several swarming species has one table each: `swarm:joltik` reads "Swarm: Joltik".
            "swarm" -> if (value.isEmpty()) "Swarm" else "Swarm: ${GameData.prettify(value)}"
            "radar" -> "Poké Radar"
            "dual_slot" -> "With ${nameOf(value)} inserted"
            "radio" -> "Radio: ${GameData.prettify(value)}"
            "daily" -> "Daily: ${GameData.prettify(value)}"
            // Headbutt trees: each tree is a common or a rare one for your Trainer ID.
            "tree" -> "${GameData.prettify(value)} tree"
            "story" -> if (value == "national_dex") "National Pokédex" else "After ${GameData.prettify(value)}"
            // Sentence case for anything else ("munchlax_tree" reads "Munchlax tree").
            else -> GameData.prettify(token.replace(':', '_')).lowercase().replaceFirstChar { it.uppercase() }
        }
    }

    /**
     * Sorts a set of conditions after the default table, with times in the order the day runs
     * (Morning, Day, Dusk, Night) and anything else alphabetically.
     */
    fun sortKey(tokens: List<String>): String = "${tokens.size}|" + tokens.joinToString(",") { t ->
        val time = TIME.keys.indexOf(t.removePrefix("time:")).takeIf { t.startsWith("time:") && it >= 0 }
        if (time != null) "time:$time" else t
    }

    /**
     * Conditions that need extra hardware or a device run rules may leave out: the Poké Radar and
     * a GBA cartridge in the DS (dual slot). Off unless [Ruleset.radarAndDualSlot].
     */
    fun isOptIn(token: String): Boolean = token == "radar" || token.startsWith("dual_slot:")

    /** "Night", "Swarm, Day": a set of conditions in words; empty for the default table. */
    fun label(tokens: List<String>, nameOf: (String) -> String = GameData::prettify): String = tokens.joinToString(", ") { label(it, nameOf) }
}

/**
 * A gate token from the contract: `badge:boulder`, `item:old_rod`, `field_move:surf`,
 * `flag:national_dex`. Unknown kinds are kept and treated as unsatisfied.
 */
@JvmInline
value class Requirement(val token: String) {
    val kind: String get() = token.substringBefore(':')
    val value: String get() = token.substringAfter(':')

    companion object {
        fun item(id: String) = Requirement("item:$id")
        fun badge(id: String) = Requirement("badge:$id")
        fun fieldMove(id: String) = Requirement("field_move:$id")
        fun flag(id: String) = Requirement("flag:$id")
        fun boss(id: String) = Requirement("boss:$id")
        fun badges(count: Int) = Requirement("badges:$count")
    }
}

/** One species in one wild method of one area: the contract's aggregated `species[]` entry. */
data class WildEncounter(
    val speciesId: String,
    val method: EncounterMethod,
    /** Percent; the rates of one table (method and conditions) in one area sum to 100. */
    val rate: Int,
    val minLevel: Int,
    val maxLevel: Int = minLevel,
    /** The method's gate plus any table gate (Silph Scope in Pokémon Tower). */
    val requires: List<Requirement> = emptyList(),
    /** The table's conditions (`time:night`, `swarm`); empty for the default table. */
    val conditions: List<String> = emptyList(),
    /** The method's own note ("The Old Rod hooks a Lv5 Magikarp everywhere"); null when it has none. */
    val notes: String? = null,
    /** The table is approximated or unverified in the data. */
    val approximate: Boolean = false,
) {
    /** The table this entry belongs to: its rate is a share of that table. */
    val table: EncounterTable get() = EncounterTable(method, conditions)
}

/** One wild table of an area: a method under a set of conditions. Its rates sum to 100. */
data class EncounterTable(val method: EncounterMethod, val conditions: List<String> = emptyList()) {
    val isDefault: Boolean get() = conditions.isEmpty()

    /** "Grass or cave", "Grass or cave, Night". */
    val label: String get() = label(GameData::prettify)

    /** "Grass or cave, Night"; [nameOf] words a game id in a condition: pass [Game.nameOf]. */
    fun label(nameOf: (String) -> String): String =
        if (conditions.isEmpty()) method.label else "${method.label}, ${EncounterConditions.label(conditions, nameOf)}"
}

/** A decomp map inside a location; only areas with wild tables are kept here. */
data class Area(
    val id: String,
    val name: String,
    val wild: List<WildEncounter> = emptyList(),
    val requires: List<Requirement> = emptyList(),
    /** Notes that apply to the area's tables as a whole (Safari Zone rules). */
    val notes: List<String> = emptyList(),
)

enum class LocationKind { TOWN, CITY, ROUTE, SEA, CAVE, FOREST, BUILDING, SAFARI, EVENT, WILD_AREA, OTHER }

data class Location(
    val id: String,
    val name: String,
    /** Timeline position: shared with bosses, so the two interleave. */
    val order: Int,
    val kind: LocationKind,
    val region: String = "kanto",
    /** The contract's `encounter_areas`, in order. More than one makes this a sub-area group. */
    val areas: List<Area> = emptyList(),
    val requires: List<Requirement> = emptyList(),
    val postgame: Boolean = false,
) {
    val hasSubAreas: Boolean get() = areas.size > 1
}

enum class SpecialType(val label: String) {
    STARTER("Starter"),
    GIFT("Gift"),
    FOSSIL("Fossil"),
    EGG("Egg"),
    STATIC("Static"),
    ROAMER("Roamer"),
    TRADE("Trade"),
    GAME_CORNER("Game Corner"),
    /** The Bug-Catching Contest: one catch from its own pool, always its own encounter. */
    BUG_CONTEST("Bug-Catching Contest"),
    ;

    /** Which ruleset switch decides whether this kind is its own encounter. */
    val isGiftLike: Boolean get() = this == GIFT || this == FOSSIL || this == EGG || this == GAME_CORNER
}

/** A starter, gift, fossil, egg, static, roamer, trade or prize: the contract's special_encounters. */
data class SpecialEncounter(
    val id: String,
    val type: SpecialType,
    val name: String,
    /** Null for roamers. */
    val locationId: String?,
    val areaId: String? = null,
    /** `species` or `species_options` in the contract, as one list. */
    val speciesOptions: List<String>,
    /** Null for trades: the received Pokémon takes the level of the one given. */
    val level: Int? = null,
    /** Records sharing a group are one choice (the Mt. Moon fossils). */
    val choiceGroup: String? = null,
    val requires: List<Requirement> = emptyList(),
    val notes: String? = null,
    /** For trades: the species the NPC wants. */
    val requestedSpecies: String? = null,
    val uncatchable: Boolean = false,
    val eventOnly: Boolean = false,
    /** The odds and levels of each species, where the encounter draws from a pool (the Bug-Catching Contest). */
    val pool: List<SpecialPoolEntry> = emptyList(),
)

/** One species of a special encounter's pool: its chance in % and its level range. */
data class SpecialPoolEntry(val speciesId: String, val rate: Int, val minLevel: Int, val maxLevel: Int)

enum class BossGroup(val id: String, val label: String, val single: String) {
    GYM_LEADER("gym_leader", "Gym leaders", "Gym leader"),
    RIVAL("rival", "Rival", "Rival"),
    EVIL_TEAM("evil_team", "Team Rocket", "Team Rocket"),
    ELITE_FOUR("elite_four", "Elite Four", "Elite Four"),
    CHAMPION("champion", "Champion", "Champion"),
    /** Notable optional or mid-game fights that are not a rival, gym leader or evil team (Run & Bun's Chelle, Eusine, Elder Li). */
    MINI_BOSS("mini_boss", "Mini-bosses", "Mini-boss"),
    /** Scarlet and Violet's Titans: a storyline of its own, which sets the cap under "Every boss". */
    TITAN("titan", "Titans", "Titan"),
    ;

    /** [label] in [game]: the evil team goes by the game's name for it ("Team Galactic"). */
    fun labelIn(game: Game): String = if (this == EVIL_TEAM) game.evilTeam else label

    fun singleIn(game: Game): String = if (this == EVIL_TEAM) game.evilTeam else single

    companion object {
        fun fromId(id: String): BossGroup? = entries.firstOrNull { it.id == id }
    }
}

data class BossPokemon(
    val speciesId: String,
    val level: Int,
    val moveIds: List<String> = emptyList(),
    val ability: String? = null,
    val heldItem: String? = null,
    val nature: String? = null,
    /** `male`, `female` or null when genderless. */
    val gender: String? = null,
    /** 0–31, the same for every stat. */
    val iv: Int? = null,
    /** The Tera Type it Terastallizes into (Scarlet and Violet), or null. */
    val teraType: PokemonType? = null,
)

/** A player character from `game.json` `players`: who the player is, which picks the rival. */
data class PlayerCharacter(val id: String, val name: String)

/** `game.json` `rival_paths`: what the choice is called ("Rival's Eevee") and its options. */
data class RivalPaths(val name: String, val description: String, val options: List<RivalPath>)

/** One way the rival's team can go (Yellow: `jolteon`, `flareon`, `vaporeon`). */
data class RivalPath(val id: String, val name: String, val description: String)

/** How the game picks among a boss's alternate teams (`bosses.json` `alternate_teams.rule`). */
enum class TeamRule(val id: String) {
    /** The game draws one at fight time, so you can't know which until you are in the room. */
    RANDOM("random"),
    /** The weekday decides, which you can know in advance. */
    DAY_OF_WEEK("day_of_week"),
    /** You pick: your choice earlier in the game, or which of several fights you take. */
    PLAYER_CHOICE("player_choice"),
    /** Something else, which the note says. */
    OTHER("other"),
    ;

    /** Whether you can know the team before the fight: only then does a picked team set the level cap. */
    val knownInAdvance: Boolean get() = this == DAY_OF_WEEK || this == PLAYER_CHOICE

    companion object {
        fun fromId(id: String?): TeamRule = entries.firstOrNull { it.id == id } ?: OTHER
    }
}

/** `alternate_teams`: a boss with several teams for the same player (starter, character, rival path), and how one is chosen. */
data class AlternateTeams(val rule: TeamRule, val note: String? = null) {
    /** How one of [count] teams is chosen, in a sentence: the data's note where it has one. */
    fun describe(count: Int): String = note ?: when (rule) {
        TeamRule.RANDOM -> "The game draws one of $count teams at random, so you can't tell which until the fight."
        TeamRule.DAY_OF_WEEK -> "The team depends on the day of the week."
        TeamRule.PLAYER_CHOICE -> "You choose which of $count teams you face."
        TeamRule.OTHER -> "This boss has $count teams."
    }
}

/** One party of a boss. Rivals and the Champion have one per player starter, and per [player] where the game has them. */
data class BossVariant(
    /** The player's starter species this party answers; null for bosses with one party. */
    val playerStarter: String?,
    /** The [PlayerCharacter] id this party answers (Brendan's rival is May); null when it doesn't depend on the player. */
    val player: String? = null,
    /** The [RivalPath] id this party answers (Yellow's rival evolves Eevee by how the early battles went); null elsewhere. */
    val rivalPath: String? = null,
    val party: List<BossPokemon>,
    /** The `trainers.json` id behind this party. */
    val trainerId: String? = null,
    /** Bag items the trainer uses (Full Restores etc.). */
    val items: List<String> = emptyList(),
    val doubleBattle: Boolean = false,
    /** What to call this party among its alternates ("Team 2", "Monday"); null: "Team <n>". */
    val label: String? = null,
)

data class Boss(
    val id: String,
    val name: String,
    val group: BossGroup,
    val locationId: String,
    /** Timeline position, on the same scale as [Location.order]. */
    val order: Int,
    val variants: List<BossVariant>,
    /** Badge id for gym leaders. */
    val badge: String? = null,
    val optional: Boolean = false,
    val postgame: Boolean = false,
    val rematch: Boolean = false,
    /** A level cap the game itself enforces (Run & Bun, a hack's hard mode); null to use the party's highest level. */
    val enforcedLevelCap: Int? = null,
    /** Its id in a nuzlocke.app save, where the data gives one (Hoenn: `r1`, `mt1`, `c1`). */
    val nzsav: String? = null,
    /** What the data says about the fight itself (a multi battle, who fights beside you), boss and trainer notes together. */
    val notes: List<String> = emptyList(),
    /** Set when [variants] holds several teams for the same player: how the game picks one. */
    val alternates: AlternateTeams? = null,
    /** The fight's own gate, beyond its place's: the bosses or badges it waits for (Clavell after Team Star's five leaders). */
    val requires: List<Requirement> = emptyList(),
    /**
     * Fought on the way to the player's n-th gym, whichever gym that is (Nemona at the 3rd, 5th
     * and 7th): `StoryOrder` places it just before that gym, and the player can't move it.
     */
    val beforeGym: Int? = null,
) {
    /**
     * Every team that can face this player, in data order: the variants that share the selector
     * (starter, player character, rival path) of the one that fits. A run with no player or path
     * picked gets the first one's. More than one when the boss has [alternates].
     */
    fun teamsFor(playerStarter: String?, player: String? = null, rivalPath: String? = null): List<BossVariant> {
        val forStarter = variants.filter { playerStarter != null && it.playerStarter == playerStarter }
            .ifEmpty { variants.filter { it.playerStarter == null } }
            .ifEmpty { variants }
        val forPlayer = forStarter.filter { player != null && it.player == player }.ifEmpty { forStarter }
        val fits = forPlayer.firstOrNull { rivalPath != null && it.rivalPath == rivalPath } ?: forPlayer.first()
        return variants.filter { it.playerStarter == fits.playerStarter && it.player == fits.player && it.rivalPath == fits.rivalPath }
    }

    /** What to call team [index] among [teams]: its label, else "Team 2". */
    fun teamLabel(teams: List<BossVariant>, index: Int): String = teams[index].label ?: "Team ${index + 1}"

    /** The teams [run] can face. */
    fun teamsFor(run: Run): List<BossVariant> = teamsFor(run.starter, run.player, run.rivalPath)

    /** The index into [teamsFor] that [run] has picked (clamped), or null when it has not picked one. */
    fun pickedTeam(run: Run): Int? = run.teamPicks[id]?.let { it.coerceIn(0, teamsFor(run).lastIndex) }

    /**
     * The party this run faces: the variant for its starter and, where the game has player
     * characters, its [player], and where it has rival paths, its [rivalPath]. A run with no
     * player or path picked gets the first one's.
     */
    fun teamFor(playerStarter: String?, player: String? = null, rivalPath: String? = null, pick: Int? = null): BossVariant {
        val teams = teamsFor(playerStarter, player, rivalPath)
        return teams[(pick ?: 0).coerceIn(0, teams.lastIndex)]
    }

    /** The party [run] faces: [teamFor] its starter, player and rival path, and the alternate it picked for this boss. */
    fun teamFor(run: Run): BossVariant = teamFor(run.starter, run.player, run.rivalPath, run.teamPicks[id])

    /**
     * The cap this boss sets: the game's enforced cap when it has one, else the party's highest
     * level. Across alternates it is the highest of them, since you can't tell which you will
     * meet; only a rule that is known in advance ([TeamRule.knownInAdvance]) lets a [pick] narrow it.
     */
    fun levelCap(playerStarter: String?, player: String? = null, rivalPath: String? = null, pick: Int? = null): Int {
        enforcedLevelCap?.let { return it }
        val teams = teamsFor(playerStarter, player, rivalPath)
        val narrowed = if (alternates?.rule?.knownInAdvance == true && pick != null) listOf(teams[pick.coerceIn(0, teams.lastIndex)]) else teams
        return narrowed.maxOf { t -> t.party.maxOf { it.level } }
    }

    /** The cap this boss sets for [run]. */
    fun levelCap(run: Run): Int = levelCap(run.starter, run.player, run.rivalPath, run.teamPicks[id])
}

data class Badge(val id: String, val num: Int, val name: String, val bossId: String)

data class FieldMove(val id: String, val name: String, val requires: List<Requirement>)

data class StoryFlag(
    val id: String,
    val name: String,
    /** Tokens this flag implies, e.g. `badge:volcano`. */
    val implies: List<String> = emptyList(),
    val unobtainable: Boolean = false,
    val description: String? = null,
)

enum class ItemMethod { ITEM_BALL, HIDDEN, GIFT, MART, GAME_CORNER, PICKUP }

/** Where an item can be found: the contract's item_locations. */
data class ItemLocation(
    val itemId: String,
    /** Null only for [ItemMethod.PICKUP], which happens anywhere. */
    val locationId: String?,
    val method: ItemMethod,
    val requires: List<Requirement> = emptyList(),
    val hint: String? = null,
    val areaId: String? = null,
    /** Null for marts. */
    val quantity: Int? = null,
    /** Mart price in ¥, or Game Corner price in coins. */
    val price: Int? = null,
    /** For [ItemMethod.PICKUP]: the item's share of Pickup finds, in percent. */
    val chancePercent: Double? = null,
    val notes: String? = null,
)

/** An item in the catalogue: the contract's items.json. */
data class Item(
    val id: String,
    val name: String,
    /** `items`, `key_items`, `poke_balls`, `tm_case` or `berry_pouch`. */
    val pocket: String,
    /** In ¥; 0 means it cannot be sold. */
    val price: Int = 0,
    val keyItem: Boolean = false,
    val description: String? = null,
    /** For TMs and HMs: the move taught. */
    val machineMove: String? = null,
    /** For key items: what it gates, in words. */
    val unlocks: String? = null,
)

/** A move tutor: the contract's tutors.json. */
data class Tutor(
    val moveId: String,
    val locationId: String,
    val areaId: String? = null,
    val requires: List<Requirement> = emptyList(),
    /** True for the 15 FRLG tutors that teach once per save. */
    val oneTime: Boolean = true,
    /** Present only on the Cape Brink tutor. */
    val species: List<String> = emptyList(),
    val notes: String? = null,
)

/** How a competitive set spends its attacking EVs: the contract's `role` in sets.json. */
enum class SetRole { PHYSICAL, SPECIAL, MIXED, DEFENSIVE }

/**
 * One of Smogon's ADV (Gen 3) sets: the contract's shared sets.json. Competitive advice,
 * not in-game advice, so the logic treats it as a strong signal rather than the answer.
 */
data class CompetitiveSet(
    /** Smogon format id: `ou`, `uu`, `ubers`, `lc`… */
    val format: String,
    val name: String,
    val role: SetRole,
    /** One list per move slot; more than one id is a choice. `hidden_power_<type>` is Hidden Power of that type. */
    val moves: List<List<String>>,
    val items: List<String> = emptyList(),
    val abilities: List<String> = emptyList(),
    /** Nature ids, lowercase (`timid`). */
    val natures: List<String> = emptyList(),
    /** EV spreads by stat id; usually one. */
    val evs: List<Map<String, Int>> = emptyList(),
)

/** Everything static about one game, indexed for lookup. */
class GameData(
    val game: Game,
    species: List<Species>,
    moves: List<Move>,
    /** Species id → learnset, with TM/HM machines already resolved to moves. */
    val learnsets: Map<String, List<LearnsetEntry>>,
    locations: List<Location>,
    val specials: List<SpecialEncounter>,
    bosses: List<Boss>,
    val badges: List<Badge> = emptyList(),
    val fieldMoves: List<FieldMove> = emptyList(),
    val storyFlags: List<StoryFlag> = emptyList(),
    /** Item id → display name; at least the items gates and TMs mention. */
    val itemNames: Map<String, String> = emptyMap(),
    val abilityNames: Map<String, String> = emptyMap(),
    /** Area id → display name, for every map of every location (not only those with wild tables). */
    val areaNames: Map<String, String> = emptyMap(),
    /** Machine item id (`tm39`) → move id. */
    val machines: Map<String, String> = emptyMap(),
    val itemLocations: List<ItemLocation> = emptyList(),
    /** Species ids the player can pick, in the game's order. */
    val starters: List<String>,
    val items: List<Item> = emptyList(),
    val tutors: List<Tutor> = emptyList(),
    /** `typeChart[attacker][defender]`: multipliers for this game's types; missing pairs are 1×. */
    val typeChart: Map<PokemonType, Map<PokemonType, Double>> = emptyMap(),
    val abilityDescriptions: Map<String, String> = emptyMap(),
    /** Every trainer a map script can battle (no parties): the location screen lists them. */
    val trainers: List<TrainerInfo> = emptyList(),
    /** Species id → Smogon ADV sets for it (shared sets.json); absent when Smogon has none. */
    val competitiveSets: Map<String, List<CompetitiveSet>> = emptyMap(),
    /** Region id → display name, from `locations.json` `regions[]` (`sevii_1_3` → "Sevii Islands 1–3"). */
    val regionNames: Map<String, String> = emptyMap(),
) {
    val species: List<Species> = species.sortedBy { it.dex }

    /** The types this game has, in the enum's order: those its chart names. */
    val types: List<PokemonType> by lazy {
        val named = typeChart.keys + typeChart.values.flatMap { it.keys }
        if (named.isEmpty()) PokemonType.entries.filter { it != PokemonType.FAIRY } else PokemonType.entries.filter { it in named }
    }
    val moves: List<Move> = moves.sortedBy { it.name }
    val locations: List<Location> = locations.sortedBy { it.order }
    val bosses: List<Boss> = bosses.sortedBy { it.order }

    private val speciesById = species.associateBy { it.id }
    private val movesById = moves.associateBy { it.id }
    private val locationsById = locations.associateBy { it.id }
    private val bossesById = bosses.associateBy { it.id }

    /**
     * The same data under another [game] (its mechanics) or [typeChart]: for previews and tests,
     * such as rendering a Gen 3 run with Gen 2 rules.
     */
    fun withGame(game: Game = this.game, typeChart: Map<PokemonType, Map<PokemonType, Double>> = this.typeChart): GameData = GameData(
        game, species, moves, learnsets, locations, specials, bosses, badges, fieldMoves, storyFlags, itemNames, abilityNames,
        areaNames, machines, itemLocations, starters, items, tutors, typeChart, abilityDescriptions, trainers, competitiveSets,
        regionNames,
    )

    /** The same data under other [mechanics]. */
    fun withMechanics(mechanics: Mechanics): GameData = withGame(game.copy(mechanics = mechanics))

    fun species(id: String): Species? = speciesById[id]
    fun move(id: String): Move? = movesById[id]
    fun location(id: String): Location? = locationsById[id]
    fun boss(id: String): Boss? = bossesById[id]

    private val itemsById by lazy { items.associateBy { it.id } }

    fun item(id: String): Item? = itemsById[id]

    /** Damage multiplier of an [attack] type against a Pokémon of [defender] types (dual types multiply). */
    fun effectiveness(attack: PokemonType, defender: List<PokemonType>): Double =
        defender.fold(1.0) { acc, d -> acc * (typeChart[attack]?.get(d) ?: 1.0) }

    fun familyOf(speciesId: String): String = speciesById[speciesId]?.family ?: speciesId

    fun abilityName(id: String): String = abilityNames[id] ?: prettify(id)

    /** A location's name even when [locations] does not hold it (a data slice), else a prettified id. */
    fun locationName(id: String): String = location(id)?.name ?: prettify(id)

    fun itemName(id: String): String = itemNames[id] ?: prettify(id)

    fun badgeName(id: String): String = badges.firstOrNull { it.id == id }?.name ?: "${prettify(id)} Badge"

    /** Where a boss is fought and what it awards, without repeating its name: "Pewter City, Boulder Badge". */
    fun bossSubtitle(boss: Boss): String {
        val where = location(boss.locationId)?.name
        val parts = listOfNotNull(where?.takeUnless { boss.name.contains(it) }, boss.badge?.let(::badgeName))
        return parts.ifEmpty { listOf(boss.group.singleIn(game)) }.joinToString(", ")
    }

    /** A gate token in words: "Old Rod", "Surf", "Boulder Badge", "National Pokédex". */
    fun requirementLabel(req: Requirement): String = when (req.kind) {
        "item" -> itemName(req.value)
        "badge" -> badgeName(req.value)
        "boss" -> bosses.firstOrNull { it.id == req.value }?.let { "Beat ${it.name}" } ?: prettify(req.value)
        "field_move" -> fieldMoves.firstOrNull { it.id == req.value }?.name ?: prettify(req.value)
        "flag" -> storyFlags.firstOrNull { it.id == req.value }?.name ?: prettify(req.value)
        else -> prettify(req.token)
    }

    /** Machines (TMs/HMs) with where to find them. */
    val tmLocations: List<ItemLocation> by lazy { itemLocations.filter { it.itemId in machines } }

    companion object {
        fun prettify(id: String): String = id.split('_').joinToString(" ") { w -> w.replaceFirstChar { it.uppercase() } }
    }
}
