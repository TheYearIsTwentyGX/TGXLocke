package com.twentygx.tgxlocke.domain.model

/**
 * One mainline version group: games that share their mechanics, moves and learnsets.
 * [id] is PokeAPI's version-group name with underscores (`firered_leafgreen`), so the
 * pipeline's PokeAPI lookups and `game.json`'s `version_group` use the same ids.
 */
data class VersionGroup(
    val id: String,
    val generation: Int,
    /** Game ids in this group, as `data/games/<id>` would name them. */
    val games: List<String>,
    val mechanics: Mechanics,
)

/** The mainline version groups and their default mechanics: the registry's static half. */
object VersionGroups {
    private val gen1Badges = mapOf(Stat.ATK to "boulder", Stat.DEF to "thunder", Stat.SPE to "soul", Stat.SPA to "volcano", Stat.SPD to "volcano")
    private val gen2Badges = mapOf(Stat.ATK to "zephyr", Stat.SPE to "plain", Stat.DEF to "mineral", Stat.SPA to "glacier", Stat.SPD to "glacier")
    private val hoennBadges = mapOf(Stat.ATK to "stone", Stat.SPE to "dynamo", Stat.DEF to "balance", Stat.SPA to "mind", Stat.SPD to "mind")
    private val frlgBadges = mapOf(Stat.ATK to "boulder", Stat.SPE to "thunder", Stat.DEF to "soul", Stat.SPA to "volcano", Stat.SPD to "volcano")

    private fun group(id: String, generation: Int, vararg games: String, tweak: Mechanics.() -> Mechanics = { this }) =
        VersionGroup(id, generation, games.toList(), Mechanics.forGeneration(generation).tweak())

    val all: List<VersionGroup> = listOf(
        group("red_blue", 1, "red", "blue") { copy(badgeBoosts = gen1Badges) },
        group("yellow", 1, "yellow") { copy(badgeBoosts = gen1Badges) },
        group("gold_silver", 2, "gold", "silver") { copy(badgeBoosts = gen2Badges, encounterConditions = setOf("time", "swarm")) },
        group("crystal", 2, "crystal") { copy(badgeBoosts = gen2Badges, encounterConditions = setOf("time", "swarm")) },
        group("ruby_sapphire", 3, "ruby", "sapphire") {
            copy(badgeBoosts = hoennBadges, breeding = Breeding("route_117", "the Route 117 Day-Care"))
        },
        group("emerald", 3, "emerald") {
            copy(badgeBoosts = hoennBadges, breeding = Breeding("route_117", "the Route 117 Day-Care"))
        },
        group("firered_leafgreen", 3, "firered", "leafgreen") {
            copy(
                badgeBoosts = frlgBadges,
                // Breeding opens with the Four Island Day-Care, on the far Sevii Islands.
                breeding = Breeding("four_island", "the Four Island Day-Care", listOf(Requirement.flag("sevii_4_7"))),
            )
        },
        group("diamond_pearl", 4, "diamond", "pearl") { dppt() },
        group("platinum", 4, "platinum") { dppt() },
        group("heartgold_soulsilver", 4, "heartgold", "soulsilver") {
            copy(encounterConditions = setOf("time", "swarm", "radio"), breeding = Breeding("route_34", "the Route 34 Day-Care"))
        },
        group("black_white", 5, "black", "white") { copy(encounterConditions = setOf("season", "phenomenon")) },
        group("black_2_white_2", 5, "black_2", "white_2") { copy(encounterConditions = setOf("season", "phenomenon")) },
        group("x_y", 6, "x", "y") { copy(encounterConditions = setOf("horde"), breeding = Breeding("route_7", "the Route 7 Day Care")) },
        group("omega_ruby_alpha_sapphire", 6, "omega_ruby", "alpha_sapphire") {
            copy(encounterConditions = setOf("horde", "dexnav"), breeding = Breeding("route_117", "the Route 117 Day Care"))
        },
        group("sun_moon", 7, "sun", "moon") {
            copy(encounterConditions = setOf("time", "sos", "weather"), breeding = Breeding("paniola_ranch", "the Paniola Ranch Pokémon Nursery"))
        },
        group("ultra_sun_ultra_moon", 7, "ultra_sun", "ultra_moon") {
            copy(encounterConditions = setOf("time", "sos", "weather"), breeding = Breeding("paniola_ranch", "the Paniola Ranch Pokémon Nursery"))
        },
        group("lets_go", 7, "lets_go_pikachu", "lets_go_eevee") { copy(abilities = false, heldItems = false, encounterConditions = setOf("overworld")) },
        group("sword_shield", 8, "sword", "shield") {
            copy(encounterConditions = setOf("weather", "stars"), breeding = Breeding("route_5", "the Route 5 Pokémon Nursery"))
        },
        group("brilliant_diamond_shining_pearl", 8, "brilliant_diamond", "shining_pearl") {
            copy(encounterConditions = setOf("time", "swarm", "radar"), breeding = Breeding("solaceon_town", "the Solaceon Town Pokémon Nursery"))
        },
        group("legends_arceus", 8, "legends_arceus") { copy(abilities = false, heldItems = false, encounterConditions = setOf("time", "weather", "overworld")) },
        group("scarlet_violet", 9, "scarlet", "violet") {
            // Breeding is at a picnic, anywhere: no place to reach first.
            copy(encounterConditions = setOf("biome", "time", "stars"), terastal = true, breeding = Breeding(null, "a picnic"))
        },
        group("legends_za", 9, "legends_za") { copy(encounterConditions = setOf("time", "overworld")) },
    )

    private fun Mechanics.dppt() = copy(
        encounterConditions = setOf("time", "swarm", "radar", "dual_slot"),
        breeding = Breeding("solaceon_town", "the Solaceon Town Day-Care"),
    )

    private val byId = all.associateBy { it.id }
    private val byGame = all.flatMap { g -> g.games.map { it to g } }.toMap()

    fun byId(id: String?): VersionGroup? = id?.let(byId::get)

    /** The group a mainline game id belongs to: the fallback for `game.json` files without `version_group`. */
    fun forGame(gameId: String): VersionGroup? = byGame[gameId]

    /** Default mechanics for a game: its version group's, else the generation's. */
    fun mechanicsFor(versionGroup: String?, generation: Int): Mechanics =
        byId(versionGroup)?.mechanics ?: Mechanics.forGeneration(generation)
}
