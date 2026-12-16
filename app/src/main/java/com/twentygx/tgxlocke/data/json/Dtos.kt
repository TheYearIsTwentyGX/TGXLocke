package com.twentygx.tgxlocke.data.json

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

// Wire shapes of the JSON under data/ (docs/data-schema.md, schema v1). Only the fields
// the app maps are declared; the decoder ignores the rest. GameDataMapper turns these
// into domain/model.

@Serializable
internal class GameFileDto(
    val id: String,
    val name: String,
    val generation: Int,
    val region: String,
    val status: String = "complete",
    val counterpart: String? = null,
    @SerialName("shared_data") val sharedData: String,
    val starters: List<String>,
    val badges: List<BadgeDto>,
    @SerialName("field_moves") val fieldMoves: Map<String, FieldMoveDto>,
    @SerialName("story_flags") val storyFlags: List<StoryFlagDto>,
    @SerialName("encounter_methods") val encounterMethods: List<EncounterMethodDto> = emptyList(),
    val timeline: List<TimelineDto>,
    val files: Map<String, String>,
    // Contract v2, all optional (docs/data-schema.md, docs/multi-gen.md).
    @SerialName("version_group") val versionGroup: String? = null,
    val mechanics: MechanicsDto? = null,
    @SerialName("evil_team") val evilTeam: String? = null,
    val hack: HackDto? = null,
    val players: List<PlayerDto> = emptyList(),
    @SerialName("rival_paths") val rivalPaths: RivalPathsDto? = null,
    @SerialName("rule_hints") val ruleHints: List<String> = emptyList(),
    /** v2: the story can be played in any order, so a run may reorder its line (Scarlet and Violet). */
    @SerialName("free_order") val freeOrder: Boolean = false,
)

/** `game.json` `players[]`: the player characters to pick from, when the game's bosses differ by them. */
@Serializable
internal class PlayerDto(val id: String, val name: String)

/** `game.json` `rival_paths`: the rival's teams follow how early battles went (Yellow's Eevee). */
@Serializable
internal class RivalPathsDto(val name: String, val description: String = "", val options: List<RivalPathDto>)

@Serializable
internal class RivalPathDto(val id: String, val name: String, val description: String = "")

/** `game.json` `mechanics`: overrides of the version group's defaults; every field optional. */
@Serializable
internal class MechanicsDto(
    @SerialName("stat_model") val statModel: String? = null,
    val abilities: Boolean? = null,
    val natures: Boolean? = null,
    val genders: Boolean? = null,
    @SerialName("held_items") val heldItems: Boolean? = null,
    @SerialName("category_split") val categorySplit: String? = null,
    @SerialName("type_chart") val typeChart: String? = null,
    @SerialName("damage_formula") val damageFormula: String? = null,
    @SerialName("crit_multiplier") val critMultiplier: Double? = null,
    @SerialName("max_ev") val maxEv: Int? = null,
    /** Stat id → badge id; replaces the defaults wholesale. */
    @SerialName("badge_boosts") val badgeBoosts: Map<String, String>? = null,
    @SerialName("encounter_conditions") val encounterConditions: List<String>? = null,
    @SerialName("smogon_gen") val smogonGen: String? = null,
    val breeding: BreedingDto? = null,
)

@Serializable internal class BreedingDto(val location: String? = null, val label: String, val requires: List<String> = emptyList())

@Serializable internal class HackDto(val base: String, val version: String? = null, val url: String? = null, val credits: String? = null, val mode: Boolean = false)

@Serializable internal class BadgeDto(val id: String, val num: Int, val name: String, val boss: String)

@Serializable internal class FieldMoveDto(val requires: List<String> = emptyList(), val badge: String? = null, val hm: String? = null)

@Serializable
internal class StoryFlagDto(
    val id: String,
    val name: String,
    val description: String? = null,
    val implies: List<String> = emptyList(),
    val unobtainable: Boolean = false,
)

@Serializable internal class EncounterMethodDto(val id: String, val requires: List<String> = emptyList())

@Serializable internal class TimelineDto(val type: String, val id: String, val order: Int)

// shared/gen3

@Serializable internal class TypesFileDto(val types: List<TypeDto>, val chart: Map<String, Map<String, Double>>)

@Serializable internal class TypeDto(val id: String, val name: String)

@Serializable internal class SetsFileDto(val species: Map<String, List<SetDto>> = emptyMap())

@Serializable
internal class SetDto(
    val format: String,
    val name: String,
    val role: String,
    val moves: List<List<String>>,
    val items: List<String> = emptyList(),
    val abilities: List<String> = emptyList(),
    val natures: List<String> = emptyList(),
    val evs: List<Map<String, Int>> = emptyList(),
)

@Serializable internal class MovesFileDto(val moves: List<MoveDto>)

@Serializable
internal class MoveDto(
    val id: String,
    val name: String,
    val type: String,
    val category: String,
    val power: Int = 0,
    val accuracy: Int = 0,
    val pp: Int,
    val priority: Int = 0,
    val effect: String? = null,
    @SerialName("effect_chance") val effectChance: Int = 0,
    val description: String? = null,
)

@Serializable internal class MachinesFileDto(val machines: List<MachineDto>)

@Serializable internal class MachineDto(val item: String, val move: String)

@Serializable internal class AbilitiesFileDto(val abilities: List<AbilityDto>)

@Serializable internal class AbilityDto(val id: String, val name: String, val description: String? = null)

// games/<id>

@Serializable internal class SpeciesFileDto(val species: List<SpeciesDto>)

@Serializable
internal class SpeciesDto(
    val id: String,
    val dex: Int,
    val name: String,
    val types: List<String>,
    @SerialName("base_stats") val baseStats: StatsDto? = null,
    val abilities: List<String> = emptyList(),
    @SerialName("hidden_ability") val hiddenAbility: String? = null,
    @SerialName("growth_rate") val growthRate: String? = null,
    @SerialName("catch_rate") val catchRate: Int? = null,
    @SerialName("ev_yield") val evYield: Map<String, Int> = emptyMap(),
    @SerialName("female_percent") val femalePercent: Double? = null,
    @SerialName("egg_groups") val eggGroups: List<String> = emptyList(),
    val evolutions: List<EvolutionDto> = emptyList(),
    @SerialName("evolves_from") val evolvesFrom: String? = null,
    val family: String,
    @SerialName("version_exclusive") val versionExclusive: String? = null,
    val obtainable: Boolean = true,
    @SerialName("pokemondb_url") val pokemondbUrl: String? = null,
    val sprites: SpritesDto? = null,
)

@Serializable internal class StatsDto(val hp: Int, val atk: Int, val def: Int, val spa: Int, val spd: Int, val spe: Int)

@Serializable internal class SpritesDto(val front: String? = null, val icon: String? = null)

@Serializable
internal class EvolutionDto(
    val to: String,
    val method: String,
    val level: Int? = null,
    val item: String? = null,
    val condition: String? = null,
    @SerialName("requires_national_dex") val requiresNationalDex: Boolean = false,
    val possible: Boolean = true,
)

@Serializable internal class LearnsetsFileDto(val learnsets: Map<String, LearnsetDto>)

@Serializable
internal class LearnsetDto(
    /** `[[level, move], …]`: a pair of a number and a string, so read as raw elements. */
    @SerialName("level_up") val levelUp: List<List<kotlinx.serialization.json.JsonPrimitive>> = emptyList(),
    val machines: List<String> = emptyList(),
    val tutor: List<String> = emptyList(),
    val egg: List<String> = emptyList(),
    @SerialName("special_tutor") val specialTutor: List<String> = emptyList(),
)

@Serializable internal class TutorsFileDto(val tutors: List<TutorDto>)

@Serializable
internal class TutorDto(
    val move: String,
    val location: String,
    val area: String? = null,
    val requires: List<String> = emptyList(),
    @SerialName("one_time") val oneTime: Boolean = true,
    val species: List<String> = emptyList(),
    val notes: String? = null,
)

@Serializable internal class LocationsFileDto(val locations: List<LocationDto>, val regions: List<RegionDto> = emptyList())

@Serializable internal class RegionDto(val id: String, val name: String)

@Serializable
internal class LocationDto(
    val id: String,
    val name: String,
    val region: String,
    val kind: String,
    val requires: List<String> = emptyList(),
    val postgame: Boolean = false,
    val order: Int,
    @SerialName("encounter_areas") val encounterAreas: List<String> = emptyList(),
    val areas: List<AreaDto> = emptyList(),
)

@Serializable internal class AreaDto(val id: String, val name: String, val requires: List<String> = emptyList())

@Serializable internal class EncountersFileDto(val encounters: List<EncounterTableDto>)

@Serializable
internal class EncounterTableDto(
    val area: String,
    val location: String,
    val variant: String = "default",
    val requires: List<String> = emptyList(),
    val methods: List<EncounterMethodTableDto>,
    /** Notes on the whole table of this area (the HGSS Safari Zone's block caveat). */
    val notes: String? = null,
    /** True where the table is approximated or unverified (docs/data-schema.md, "Data quality"). */
    val approximate: Boolean = false,
)

@Serializable
internal class EncounterMethodTableDto(
    val method: String,
    val requires: List<String> = emptyList(),
    /** v2: the table's conditions (`time:night`, `swarm`); absent for the default table. */
    val conditions: List<String> = emptyList(),
    val species: List<EncounterSpeciesDto>,
    val notes: String? = null,
    val approximate: Boolean = false,
)

@Serializable
internal class EncounterSpeciesDto(
    val species: String,
    val rate: Int,
    @SerialName("min_level") val minLevel: Int,
    @SerialName("max_level") val maxLevel: Int,
)

@Serializable internal class SpecialsFileDto(@SerialName("special_encounters") val specials: List<SpecialDto>)

@Serializable
internal class SpecialDto(
    val id: String,
    val type: String,
    val name: String,
    val location: String? = null,
    val area: String? = null,
    val species: String? = null,
    @SerialName("species_options") val speciesOptions: List<String> = emptyList(),
    val level: Int? = null,
    @SerialName("choice_group") val choiceGroup: String? = null,
    val requires: List<String> = emptyList(),
    val notes: String? = null,
    @SerialName("requested_species") val requestedSpecies: String? = null,
    val uncatchable: Boolean = false,
    @SerialName("event_only") val eventOnly: Boolean = false,
    val pool: List<SpecialPoolDto> = emptyList(),
)

@Serializable
internal class SpecialPoolDto(
    val species: String,
    val rate: Int,
    @SerialName("min_level") val minLevel: Int,
    @SerialName("max_level") val maxLevel: Int,
)

@Serializable internal class ItemsFileDto(val items: List<ItemDto>)

@Serializable
internal class ItemDto(
    val id: String,
    val name: String,
    val price: Int = 0,
    val pocket: String,
    @SerialName("key_item") val keyItem: Boolean = false,
    val description: String? = null,
    val machine: ItemMachineDto? = null,
    val unlocks: String? = null,
)

@Serializable internal class ItemMachineDto(val move: String)

@Serializable internal class ItemLocationsFileDto(@SerialName("item_locations") val itemLocations: List<ItemLocationDto>)

@Serializable
internal class ItemLocationDto(
    val item: String,
    val quantity: Int? = null,
    val method: String,
    val location: String? = null,
    val area: String? = null,
    val requires: List<String> = emptyList(),
    val hint: String? = null,
    val price: Int? = null,
    val coins: Int? = null,
    @SerialName("chance_percent") val chancePercent: Double? = null,
    val notes: String? = null,
)

@Serializable internal class TrainersFileDto(val trainers: List<TrainerDto>)

@Serializable
internal class TrainerDto(
    val id: String,
    val name: String = "",
    @SerialName("class_name") val className: String = "",
    val location: String? = null,
    @SerialName("is_boss") val isBoss: Boolean = false,
    @SerialName("max_level") val maxLevel: Int = 0,
    @SerialName("double_battle") val doubleBattle: Boolean = false,
    val items: List<String> = emptyList(),
    val party: List<TrainerMonDto>,
    val notes: String? = null,
)

@Serializable
internal class TrainerMonDto(
    val species: String,
    val level: Int,
    val moves: List<String> = emptyList(),
    val iv: Int? = null,
    val ability: String? = null,
    val nature: String? = null,
    val gender: String? = null,
    @SerialName("held_item") val heldItem: String? = null,
    @SerialName("tera_type") val teraType: String? = null,
)

@Serializable internal class BossesFileDto(val bosses: List<BossDto>)

@Serializable
internal class BossDto(
    val id: String,
    val name: String,
    val kind: String,
    val location: String,
    val order: Int,
    val badge: String? = null,
    val optional: Boolean = false,
    val postgame: Boolean = false,
    val rematch: Boolean = false,
    val variants: List<BossVariantDto>,
    /** v2: a cap the game enforces (hacks, difficulty modes), instead of the party's highest level. */
    @SerialName("enforced_level_cap") val enforcedLevelCap: Int? = null,
    val nzsav: String? = null,
    val notes: String? = null,
    /** v2: several variants share one selector (starter, player, rival path); this says how the game picks one. */
    @SerialName("alternate_teams") val alternateTeams: AlternateTeamsDto? = null,
    /** v2: the fight's own gate, beyond its location's. */
    val requires: List<String> = emptyList(),
    /** v2: fought on the way to the player's n-th gym, whichever it is. */
    @SerialName("before_gym") val beforeGym: Int? = null,
)

@Serializable
internal class AlternateTeamsDto(val rule: String, val note: String? = null)

@Serializable
internal class BossVariantDto(
    @SerialName("player_starter") val playerStarter: String? = null,
    val player: String? = null,
    @SerialName("rival_path") val rivalPath: String? = null,
    val trainer: String,
    val label: String? = null,
)

/** `data/registry.json`: the games the app knows about (docs/data-schema.md, "registry.json"). */
@Serializable
internal class RegistryFileDto(val games: List<RegistryGameDto> = emptyList())

@Serializable
internal class RegistryGameDto(
    val id: String,
    val name: String,
    val generation: Int,
    val region: String,
    val accent: String? = null,
    val nzsav: String? = null,
)
