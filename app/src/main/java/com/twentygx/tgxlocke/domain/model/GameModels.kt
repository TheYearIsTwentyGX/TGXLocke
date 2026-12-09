package com.twentygx.tgxlocke.domain.model

import kotlinx.serialization.Serializable

/**
 * Static game data. Everything here is keyed by [GameId] so that FireRed (and later
 * games) slot in beside LeafGreen without touching the run model. None of it is
 * user data: it is replaced wholesale when the bundled JSON is wired in.
 */
@JvmInline
@Serializable
value class GameId(val value: String) {
    companion object {
        val LeafGreen = GameId("leafgreen")
    }
}

data class Game(
    val id: GameId,
    val name: String,
    val region: String,
    val generation: Int,
)

enum class PokemonType(val label: String) {
    NORMAL("Normal"), FIRE("Fire"), WATER("Water"), GRASS("Grass"), ELECTRIC("Electric"),
    ICE("Ice"), FIGHTING("Fighting"), POISON("Poison"), GROUND("Ground"), FLYING("Flying"),
    PSYCHIC("Psychic"), BUG("Bug"), ROCK("Rock"), GHOST("Ghost"), DRAGON("Dragon"),
    DARK("Dark"), STEEL("Steel"),
}

enum class GenderRule { MIXED, MALE_ONLY, FEMALE_ONLY, GENDERLESS }

data class Species(
    /** National Dex number. */
    val id: Int,
    val name: String,
    val types: List<PokemonType>,
    /** Dex number of the evolution line's base form: the dupes clause matches on this. */
    val familyId: Int,
    val abilities: List<String>,
    val evolutions: List<Evolution> = emptyList(),
    val gender: GenderRule = GenderRule.MIXED,
)

data class Evolution(
    val toSpeciesId: Int,
    /** Human-readable trigger, e.g. "Level 16", "Fire Stone", "Trade". */
    val method: String,
    /** Blocked in FRLG until the National Dex is obtained (after the Elite Four). */
    val requiresNationalDex: Boolean = false,
)

enum class MoveCategory { PHYSICAL, SPECIAL, STATUS }

data class Move(
    val id: String,
    val name: String,
    val type: PokemonType,
    val category: MoveCategory,
    val power: Int? = null,
    val accuracy: Int? = null,
    val pp: Int,
)

enum class LearnMethod { LEVEL_UP, TM, HM, TUTOR, EGG }

data class LearnsetEntry(
    val moveId: String,
    val method: LearnMethod,
    /** Level for [LearnMethod.LEVEL_UP]; 1 for moves known at hatch. */
    val level: Int? = null,
)

enum class EncounterMethod(val label: String) {
    GRASS("Grass"),
    CAVE("Cave"),
    SURF("Surfing"),
    OLD_ROD("Old Rod"),
    GOOD_ROD("Good Rod"),
    SUPER_ROD("Super Rod"),
    ROCK_SMASH("Rock Smash"),
    GIFT("Gift"),
    STATIC("Static"),
    TRADE("Trade"),
    ;

    val isRod: Boolean get() = this == OLD_ROD || this == GOOD_ROD || this == SUPER_ROD
}

enum class RequirementKind { ITEM, HM, BADGE, STORY, TIME }

/**
 * Something the player must have or have done before a slot is reachable.
 * [id] is stable and is what a run records in its obtained-flags set.
 */
data class Requirement(
    val kind: RequirementKind,
    val id: String,
    val label: String,
)

data class EncounterSlot(
    val speciesId: Int,
    val method: EncounterMethod,
    /** Percent chance for wild methods; null for gifts, statics and trades. */
    val rate: Int? = null,
    val minLevel: Int,
    val maxLevel: Int = minLevel,
    val requirements: List<Requirement> = emptyList(),
    /**
     * Slots sharing a group are one choice (the two Mt. Moon fossils). Null groups
     * gifts and statics per species.
     */
    val choiceGroup: String? = null,
    /** For trades: what the NPC wants. Free text for anything else worth saying. */
    val note: String? = null,
)

enum class LocationKind { ROUTE, TOWN, CAVE, BUILDING, WATER, FOREST, SPECIAL }

/** A family of floors or areas the player may treat as one encounter or several. */
data class SubAreaGroup(val id: String, val name: String)

data class Location(
    val id: String,
    val name: String,
    /** Position in game progression; lower comes first. */
    val order: Int,
    val kind: LocationKind,
    val encounters: List<EncounterSlot> = emptyList(),
    val subAreaGroup: SubAreaGroup? = null,
    val requirements: List<Requirement> = emptyList(),
)

enum class StarterType(val label: String) { GRASS("Grass"), FIRE("Fire"), WATER("Water") }

data class Starter(val speciesId: Int, val type: StarterType)

enum class BossGroup(val label: String) {
    GYM_LEADER("Gym leaders"),
    RIVAL("Rival"),
    EVIL_TEAM("Team Rocket"),
    ELITE_FOUR("Elite Four"),
    CHAMPION("Champion"),
    OTHER("Other"),
}

data class BossPokemon(
    val speciesId: Int,
    val level: Int,
    val moveIds: List<String> = emptyList(),
    val ability: String? = null,
    val heldItem: String? = null,
)

/** A boss's party; rival teams depend on the player's starter, so [starter] picks one. */
data class BossTeam(
    val starter: StarterType? = null,
    val pokemon: List<BossPokemon>,
)

data class Boss(
    val id: String,
    val name: String,
    /** "Pewter City Gym", "Route 22". */
    val title: String,
    val group: BossGroup,
    /** The boss's stop sits on the route line right after this location. */
    val locationId: String,
    val teams: List<BossTeam>,
    val badge: String? = null,
    val reward: String? = null,
    /** Breaks ties between bosses at one location. */
    val order: Int = 0,
) {
    fun teamFor(starter: StarterType?): BossTeam =
        teams.firstOrNull { it.starter == starter && starter != null }
            ?: teams.firstOrNull { it.starter == null }
            ?: teams.first()

    fun levelCap(starter: StarterType?): Int = teamFor(starter).pokemon.maxOf { it.level }
}

data class TmLocation(
    /** "TM39", "HM01". */
    val machine: String,
    val moveId: String,
    val locationId: String,
    /** How it is obtained: "Reward for beating Brock", "Item ball". */
    val how: String,
    val requirements: List<Requirement> = emptyList(),
)

/** Everything static about one game, indexed for lookup. */
class GameData(
    val game: Game,
    species: List<Species>,
    moves: List<Move>,
    val learnsets: Map<Int, List<LearnsetEntry>>,
    locations: List<Location>,
    val bosses: List<Boss>,
    val tmLocations: List<TmLocation>,
    val starters: List<Starter>,
    val starterLocationId: String,
) {
    val species: List<Species> = species.sortedBy { it.id }
    val moves: List<Move> = moves.sortedBy { it.name }
    val locations: List<Location> = locations.sortedBy { it.order }

    private val speciesById = species.associateBy { it.id }
    private val movesById = moves.associateBy { it.id }
    private val locationsById = locations.associateBy { it.id }
    private val bossesById = bosses.associateBy { it.id }

    fun species(id: Int): Species? = speciesById[id]
    fun move(id: String): Move? = movesById[id]
    fun location(id: String): Location? = locationsById[id]
    fun boss(id: String): Boss? = bossesById[id]

    fun familyOf(speciesId: Int): Int = speciesById[speciesId]?.familyId ?: speciesId

    fun starterType(speciesId: Int): StarterType? =
        starters.firstOrNull { it.speciesId == speciesId }?.type
            ?: starters.firstOrNull { familyOf(it.speciesId) == familyOf(speciesId) }?.type

    /** Requirement objects referenced anywhere in this game's data, deduplicated by id. */
    val requirements: List<Requirement> by lazy {
        (this.locations.flatMap { loc -> loc.requirements + loc.encounters.flatMap { it.requirements } } +
            tmLocations.flatMap { it.requirements })
            .distinctBy { it.id }
    }
}
