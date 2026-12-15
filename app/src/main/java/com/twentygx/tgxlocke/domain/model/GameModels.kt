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
    /** The villain team's name for labels: "Team Rocket", "Team Galactic". */
    val evilTeam: String = "Team Rocket",
    /** The paired version (`leafgreen` for FireRed), and its short name, for "Only in Pokémon …" notes. */
    val counterpart: GameId? = null,
    val counterpartName: String? = null,
    /** The picker card's tint, from the registry. */
    val accent: GameAccent = GameAccent.SLATE,
    /** The game's key in a nuzlocke.app save (`fr`), from the registry. */
    val nzsav: String? = null,
) {
    val isPreview: Boolean get() = status == GameStatus.PREVIEW
    val isHack: Boolean get() = hack != null

    /** A run can be started in it. */
    val supported: Boolean get() = status == GameStatus.COMPLETE

    /** `Pokémon FireRed`. */
    val fullName: String get() = "Pokémon $name"

    /** The short name of [gameId]: the paired version's when it is that, else a tidied id. */
    fun nameOf(gameId: String): String =
        if (gameId == counterpart?.value && counterpartName != null) counterpartName else GameData.prettify(gameId)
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
)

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

/** Wild methods; [id] is the contract's `method` value. */
enum class EncounterMethod(val id: String, val label: String) {
    LAND("land", "Grass or cave"),
    SURF("surf", "Surfing"),
    ROCK_SMASH("rock_smash", "Rock Smash"),
    OLD_ROD("old_rod", "Old Rod"),
    GOOD_ROD("good_rod", "Good Rod"),
    SUPER_ROD("super_rod", "Super Rod"),
    ;

    val isRod: Boolean get() = this == OLD_ROD || this == GOOD_ROD || this == SUPER_ROD

    companion object {
        fun fromId(id: String): EncounterMethod? = entries.firstOrNull { it.id == id }
    }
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
    }
}

/** One species in one wild method of one area: the contract's aggregated `species[]` entry. */
data class WildEncounter(
    val speciesId: String,
    val method: EncounterMethod,
    /** Percent; the rates of one method in one area sum to 100. */
    val rate: Int,
    val minLevel: Int,
    val maxLevel: Int = minLevel,
    /** The method's gate plus any table gate (Silph Scope in Pokémon Tower). */
    val requires: List<Requirement> = emptyList(),
)

/** A decomp map inside a location; only areas with wild tables are kept here. */
data class Area(
    val id: String,
    val name: String,
    val wild: List<WildEncounter> = emptyList(),
    val requires: List<Requirement> = emptyList(),
)

enum class LocationKind { TOWN, CITY, ROUTE, SEA, CAVE, FOREST, BUILDING, SAFARI, EVENT, OTHER }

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
)

enum class BossGroup(val id: String, val label: String, val single: String) {
    GYM_LEADER("gym_leader", "Gym leaders", "Gym leader"),
    RIVAL("rival", "Rival", "Rival"),
    EVIL_TEAM("evil_team", "Team Rocket", "Team Rocket"),
    ELITE_FOUR("elite_four", "Elite Four", "Elite Four"),
    CHAMPION("champion", "Champion", "Champion"),
    ;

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
)

/** One party of a boss. Rivals and the Champion have one per player starter. */
data class BossVariant(
    /** The player's starter species this party answers; null for bosses with one party. */
    val playerStarter: String?,
    val party: List<BossPokemon>,
    /** The `trainers.json` id behind this party. */
    val trainerId: String? = null,
    /** Bag items the trainer uses (Full Restores etc.). */
    val items: List<String> = emptyList(),
    val doubleBattle: Boolean = false,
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
) {
    fun teamFor(playerStarter: String?): BossVariant =
        variants.firstOrNull { playerStarter != null && it.playerStarter == playerStarter }
            ?: variants.firstOrNull { it.playerStarter == null }
            ?: variants.first()

    fun levelCap(playerStarter: String?): Int = teamFor(playerStarter).party.maxOf { it.level }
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
        return parts.ifEmpty { listOf(boss.group.single) }.joinToString(", ")
    }

    /** A gate token in words: "Old Rod", "Surf", "Boulder Badge", "National Pokédex". */
    fun requirementLabel(req: Requirement): String = when (req.kind) {
        "item" -> itemName(req.value)
        "badge" -> badgeName(req.value)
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
