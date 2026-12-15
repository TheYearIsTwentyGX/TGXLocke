package com.twentygx.tgxlocke.domain.model

/** One line of `data/registry.json`: a game the app knows about, whether or not it has data. */
data class RegistryGame(
    val id: String,
    /** Short name: `FireRed`. */
    val name: String,
    val generation: Int,
    val region: String,
    val accent: GameAccent,
    val nzsav: String? = null,
)

/** The games of one generation, in picker order. */
data class GenerationGroup(val generation: Int, val games: List<Game>) {
    /** Playable games first, then the registry's order. */
    val ordered: List<Game> get() = games.sortedBy { !it.supported }

    /** `Generation III`. */
    val title: String get() = "Generation ${GameCatalog.roman(generation)}"

    /** `Kanto`, or `Kanto and Hoenn` when the generation spans regions. */
    val regions: String
        get() = ordered.map { it.region.replaceFirstChar(Char::uppercase) }.distinct().let {
            if (it.size <= 1) it.firstOrNull().orEmpty() else it.dropLast(1).joinToString(", ") + " and " + it.last()
        }

    val hasSupported: Boolean get() = games.any { it.supported }
}

/**
 * Which games exist and how far each goes. Pure: the registry (every game the app has heard
 * of) is joined with the games that are bundled (`game.json`). A bundled game the registry
 * lacks still gets an entry, so a new game appears the moment its data does; a registry game
 * with no data is [GameStatus.COMING_SOON].
 */
object GameCatalog {
    fun build(registry: List<RegistryGame>, bundled: List<Game>): List<Game> {
        val have = bundled.associateBy { it.id.value }
        val listed = registry.map { r ->
            have[r.id]?.copy(accent = r.accent, nzsav = r.nzsav)
                ?: Game(GameId(r.id), r.name, r.region, r.generation, GameStatus.COMING_SOON, accent = r.accent, nzsav = r.nzsav)
        }
        val known = registry.map { it.id }.toSet()
        val extra = bundled.filter { it.id.value !in known }.sortedBy { it.id.value }
        // Stable by generation, so the registry's order holds within one.
        val all = (listed + extra).sortedBy { it.generation }
        // The paired version's short name, for "Only in Pokémon …".
        val names = all.associate { it.id.value to it.name }
        return all.map { g -> g.copy(counterpartName = g.counterpart?.let { names[it.value] ?: GameData.prettify(it.value) }) }
    }

    /** Generations in ascending order, but those with a playable game first. */
    fun groups(games: List<Game>): List<GenerationGroup> =
        games.groupBy { it.generation }.map { (g, list) -> GenerationGroup(g, list) }
            .sortedWith(compareBy({ !it.hasSupported }, { it.generation }))

    fun roman(n: Int): String = listOf(1000 to "M", 900 to "CM", 500 to "D", 400 to "CD", 100 to "C", 90 to "XC", 50 to "L", 40 to "XL", 10 to "X", 9 to "IX", 5 to "V", 4 to "IV", 1 to "I")
        .fold(n to "") { (left, out), (v, sym) -> var l = left; var o = out; while (l >= v) { l -= v; o += sym }; l to o }.second
}
