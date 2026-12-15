package com.twentygx.tgxlocke.data.json

import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameAccent
import com.twentygx.tgxlocke.domain.model.GameCatalog
import com.twentygx.tgxlocke.domain.model.RegistryGame
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.repo.GameDataRepository
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.DeserializationStrategy
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.decodeFromStream
import kotlinx.serialization.serializer
import java.io.FileNotFoundException

/**
 * Game data decoded from the bundled JSON (docs/data-schema.md). A game's files are
 * decoded in parallel on [dispatcher] on first [load] and cached for the process; a
 * concurrent second caller waits for the first parse rather than starting another.
 */
class JsonGameDataRepository(
    private val source: GameDataSource,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Default,
) : GameDataRepository {
    private val mutex = Mutex()
    private val cache = mutableMapOf<GameId, GameData>()

    /** `data/registry.json`, read once; a build without it still lists whatever is bundled. */
    private val registry: List<RegistryGame> by lazy {
        runCatching { decode<RegistryFileDto>("registry.json") }.getOrNull()?.games.orEmpty().map {
            RegistryGame(it.id, it.name, it.generation, it.region, GameAccent.fromId(it.accent), it.nzsav)
        }
    }

    private val overlay = OverlayResolver(source, json)

    /** Bundled games, read from each `games/<id>/game.json` (small) once; hacks resolved through their base. */
    private val bundled: List<Game> by lazy {
        source.list("games").mapNotNull { id ->
            runCatching { json.decodeFromJsonElement(serializer<GameFileDto>(), overlay.resolve(id).gameJson) }.getOrNull()
                ?.let { runCatching { GameDataMapper.game(it) }.getOrNull() }
        }
    }

    private val all: List<Game> by lazy { GameCatalog.build(registry, bundled) }

    /** Names for the games, for the paired version's name in a loaded game. */
    private val names: Map<String, String> by lazy { all.associate { it.id.value to it.name } }

    override fun games(): List<Game> = all

    override suspend fun load(id: GameId): GameData = mutex.withLock {
        cache[id] ?: withContext(dispatcher) { parse(id) }.also { cache[id] = it }
    }

    private suspend fun parse(id: GameId): GameData = coroutineScope {
        val resolved = try {
            overlay.resolve(id.value)
        } catch (e: FileNotFoundException) {
            throw IllegalArgumentException("No data for game ${id.value}", e)
        }
        val game = json.decodeFromJsonElement(serializer<GameFileDto>(), resolved.gameJson)

        /**
         * One logical file. A mainline game streams it straight from disk; a hack reads it
         * through [OverlayResolver] with its patches applied. [default] stands in for an
         * optional file the game does not have (abilities before Gen 3).
         */
        fun <T> load(logical: String, strategy: DeserializationStrategy<T>, default: (() -> T)? = null): Deferred<T> = async {
            try {
                if (!resolved.isHack) decode(overlay.basePath(resolved, logical), strategy)
                else overlay.file(resolved, logical)?.let { json.decodeFromJsonElement(strategy, it) }
                    ?: throw FileNotFoundException(overlay.basePath(resolved, logical))
            } catch (e: FileNotFoundException) {
                default?.invoke() ?: throw e
            }
        }

        val types = load("types", serializer<TypesFileDto>())
        val moves = load("moves", serializer<MovesFileDto>())
        val machines = load("machines", serializer<MachinesFileDto>()) { MachinesFileDto(emptyList()) }
        val abilities = load("abilities", serializer<AbilitiesFileDto>()) { AbilitiesFileDto(emptyList()) }
        val species = load("species", serializer<SpeciesFileDto>())
        val learnsets = load("learnsets", serializer<LearnsetsFileDto>())
        val tutors = load("tutors", serializer<TutorsFileDto>()) { TutorsFileDto(emptyList()) }
        val locations = load("locations", serializer<LocationsFileDto>())
        val encounters = load("encounters", serializer<EncountersFileDto>())
        val specials = load("special_encounters", serializer<SpecialsFileDto>())
        val items = load("items", serializer<ItemsFileDto>()) { ItemsFileDto(emptyList()) }
        val itemLocations = load("item_locations", serializer<ItemLocationsFileDto>()) { ItemLocationsFileDto(emptyList()) }
        val trainers = load("trainers", serializer<TrainersFileDto>())
        val bosses = load("bosses", serializer<BossesFileDto>())
        val sets = load("sets", serializer<SetsFileDto>()) { SetsFileDto() }

        GameDataMapper.map(
            GameFiles(
                game, types.await(), moves.await(), machines.await(), abilities.await(), species.await(),
                learnsets.await(), tutors.await(), locations.await(), encounters.await(), specials.await(),
                items.await(), itemLocations.await(), trainers.await(), bosses.await(), sets.await(),
            ),
            names,
        )
    }

    private inline fun <reified T> decode(path: String): T = decode(path, serializer<T>())

    @OptIn(ExperimentalSerializationApi::class)
    private fun <T> decode(path: String, strategy: DeserializationStrategy<T>): T =
        source.open(path).buffered().use { json.decodeFromStream(strategy, it) }

    companion object {
        private val json = Json { ignoreUnknownKeys = true }
    }
}
