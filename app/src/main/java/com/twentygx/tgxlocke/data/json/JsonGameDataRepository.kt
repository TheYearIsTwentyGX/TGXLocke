package com.twentygx.tgxlocke.data.json

import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameAccent
import com.twentygx.tgxlocke.domain.model.GameStatus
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

    /** Bundled games, read from each `games/<id>/game.json` (small) once. */
    private val bundled: List<Game> by lazy {
        source.list("games").mapNotNull { id ->
            runCatching { decode<GameFileDto>("games/$id/game.json") }.getOrNull()?.let {
                Game(GameId(it.id), shortName(it.name), it.region, it.generation, GameStatus.fromId(it.status), it.counterpart?.let(::GameId))
            }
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
        val dir = "games/${id.value}"
        val game = try {
            decode<GameFileDto>("$dir/game.json")
        } catch (e: FileNotFoundException) {
            throw IllegalArgumentException("No data for game ${id.value}", e)
        }
        val shared = game.sharedData
        fun file(key: String) = "$dir/${game.files[key] ?: "$key.json"}"
        fun <T> load(path: String, strategy: DeserializationStrategy<T>): Deferred<T> = async { decode(path, strategy) }

        val types = load("$shared/types.json", serializer<TypesFileDto>())
        val moves = load("$shared/moves.json", serializer<MovesFileDto>())
        val machines = load("$shared/machines.json", serializer<MachinesFileDto>())
        val abilities = load("$shared/abilities.json", serializer<AbilitiesFileDto>())
        val species = load(file("species"), serializer<SpeciesFileDto>())
        val learnsets = load(file("learnsets"), serializer<LearnsetsFileDto>())
        val tutors = load(file("tutors"), serializer<TutorsFileDto>())
        val locations = load(file("locations"), serializer<LocationsFileDto>())
        val encounters = load(file("encounters"), serializer<EncountersFileDto>())
        val specials = load(file("special_encounters"), serializer<SpecialsFileDto>())
        val items = load(file("items"), serializer<ItemsFileDto>())
        val itemLocations = load(file("item_locations"), serializer<ItemLocationsFileDto>())
        val trainers = load(file("trainers"), serializer<TrainersFileDto>())
        val bosses = load(file("bosses"), serializer<BossesFileDto>())
        val sets = load("$shared/sets.json", serializer<SetsFileDto>())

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
