package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.model.BaseStats
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Species
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.File

/**
 * The real Gen 3 type chart, species stats and moves from `data/`, laid over the shared
 * [data] fixture's locations and bosses, so battle maths is tested against real numbers
 * whatever the fixture holds. Tests run from `app/`, hence `../data`.
 */
object RealBattleData {
    private val root: File = listOf(File("../data"), File("data")).first { File(it, "shared/gen3/types.json").exists() }

    private fun read(path: String): JsonObject = Json.parseToJsonElement(File(root, path).readText()).jsonObject

    val typeChart: Map<PokemonType, Map<PokemonType, Double>> by lazy {
        read("shared/gen3/types.json").getValue("chart").jsonObject.entries.mapNotNull { (atk, row) ->
            val a = PokemonType.fromId(atk) ?: return@mapNotNull null
            a to row.jsonObject.entries.mapNotNull { (def, v) -> PokemonType.fromId(def)?.let { it to v.jsonPrimitive.content.toDouble() } }.toMap()
        }.toMap()
    }

    private fun types(a: JsonArray) = a.map { PokemonType.fromId(it.jsonPrimitive.content)!! }

    val species: List<Species> by lazy {
        read("games/leafgreen/species.json").getValue("species").jsonArray.map { e ->
            val o = e.jsonObject
            val s = o.getValue("base_stats").jsonObject
            Species(
                id = o.getValue("id").jsonPrimitive.content,
                dex = o.getValue("dex").jsonPrimitive.int,
                name = o.getValue("name").jsonPrimitive.content,
                types = types(o.getValue("types").jsonArray),
                family = o.getValue("family").jsonPrimitive.content,
                abilities = o.getValue("abilities").jsonArray.map { it.jsonPrimitive.content },
                baseStats = BaseStats(s.getValue("hp").jsonPrimitive.int, s.getValue("atk").jsonPrimitive.int, s.getValue("def").jsonPrimitive.int, s.getValue("spa").jsonPrimitive.int, s.getValue("spd").jsonPrimitive.int, s.getValue("spe").jsonPrimitive.int),
            )
        }
    }

    val moves: List<Move> by lazy {
        read("shared/gen3/moves.json").getValue("moves").jsonArray.map { e ->
            val o = e.jsonObject
            Move(
                id = o.getValue("id").jsonPrimitive.content,
                name = o.getValue("name").jsonPrimitive.content,
                type = PokemonType.fromId(o.getValue("type").jsonPrimitive.content) ?: PokemonType.NORMAL,
                category = MoveCategory.valueOf(o.getValue("category").jsonPrimitive.content.uppercase()),
                power = o["power"]?.jsonPrimitive?.intOrNull,
                accuracy = o["accuracy"]?.jsonPrimitive?.intOrNull,
                pp = o.getValue("pp").jsonPrimitive.int,
            )
        }
    }

    /** The shared fixture with the real chart, species and moves. */
    val game: GameData by lazy {
        GameData(
            game = data.game,
            species = species,
            moves = moves,
            learnsets = emptyMap(),
            locations = data.locations,
            specials = data.specials,
            bosses = data.bosses,
            badges = data.badges,
            fieldMoves = data.fieldMoves,
            storyFlags = data.storyFlags,
            starters = data.starters,
            typeChart = typeChart,
        )
    }

    fun species(id: String): Species = game.species(id) ?: error("no species $id")
    fun move(id: String): Move = game.move(id) ?: error("no move $id")
}
