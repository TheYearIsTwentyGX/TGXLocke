package com.twentygx.tgxlocke.data.json

import com.twentygx.tgxlocke.domain.model.VersionGroups
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.FileNotFoundException

/**
 * Reads a game's files the way docs/multi-gen.md describes ROM hacks: a game whose
 * `game.json` has `hack.base` is its base game's data with patch files on top.
 *
 * - **game.json** is itself an RFC 7386 merge patch over the base's resolved `game.json`, so
 *   a hack names only what it changes (name, status, mechanics, starters…). `patches` is per
 *   layer and is not inherited.
 * - **Other files** are read from the root (non-hack) game's folder and shared folder, then each
 *   layer's patch for that logical file is applied, base first. Chains (a difficulty variant of
 *   a hack) work; cycles are refused.
 *
 * A patch file is `{"kind":"patch","target":…, "replace", "merge", "remove", "upsert", "append"}`,
 * applied in that order: [applyPatch]. Records are matched by their key ([RECORD_KEYS]).
 *
 * Everything here works on [JsonElement] trees before DTO decoding, so one code path covers
 * every file kind, and the DTOs never know a hack was involved.
 */
internal class OverlayResolver(private val source: GameDataSource, private val json: Json) {
    /** One layer of a game: its folder's own `game.json` and patch file names. */
    class Layer(val id: String, val gameJson: JsonObject) {
        val base: String? get() = (gameJson["hack"] as? JsonObject)?.get("base")?.jsonPrimitive?.contentOrNull
        val patches: Map<String, String>
            get() = (gameJson["patches"] as? JsonObject)?.mapValues { it.value.jsonPrimitive.content }.orEmpty()
    }

    /** A game resolved through its base chain: [layers] run root first. */
    class Resolved(val layers: List<Layer>, val gameJson: JsonObject) {
        val root: Layer get() = layers.first()
        val isHack: Boolean get() = layers.size > 1
    }

    fun resolve(id: String): Resolved {
        val chain = ArrayDeque<Layer>()
        var next: String? = id
        while (next != null) {
            if (chain.any { it.id == next }) throw GameDataException("Hack base chain loops: ${(chain.map { it.id } + next).joinToString(" → ")}")
            val layer = Layer(next, readObject("games/$next/game.json"))
            chain.addFirst(layer)
            next = layer.base
        }
        var resolved = chain.first().gameJson
        // The root's version group is the hack's too, unless the hack says otherwise.
        if (resolved["version_group"] == null) {
            VersionGroups.forGame(chain.first().id)?.let { resolved = JsonObject(resolved + ("version_group" to JsonPrimitive(it.id))) }
        }
        for (layer in chain.drop(1)) resolved = mergePatch(resolved, JsonObject(layer.gameJson - "patches")) as JsonObject
        return Resolved(chain, resolved)
    }

    /** The path of a logical file in the root game: shared files under `shared_data`, the rest under `games/<root>/`. */
    fun basePath(r: Resolved, logical: String): String {
        val shared = r.gameJson["shared_data"]?.jsonPrimitive?.content
        if (logical in SHARED_FILES) return "$shared/$logical.json"
        val files = r.root.gameJson["files"] as? JsonObject
        val name = files?.get(logical)?.jsonPrimitive?.contentOrNull ?: "$logical.json"
        return "games/${r.root.id}/$name"
    }

    /**
     * A logical file with every layer's patch applied, or null when the root has no such file
     * and no layer replaces it (optional shared files such as `abilities` before Gen 3).
     */
    fun file(r: Resolved, logical: String): JsonElement? {
        var element: JsonElement? = try {
            source.open(basePath(r, logical)).use { json.parseToJsonElement(it.readBytes().decodeToString()) }
        } catch (e: FileNotFoundException) {
            null
        }
        for (layer in r.layers.drop(1)) {
            val patchFile = layer.patches[logical] ?: continue
            val patch = readObject("games/${layer.id}/$patchFile")
            element = applyPatch(element, patch, logical, "${layer.id}/$patchFile")
        }
        return element
    }

    private fun readObject(path: String): JsonObject =
        source.open(path).use { json.parseToJsonElement(it.readBytes().decodeToString()) }.jsonObject

    companion object {
        /** Files under the game's `shared_data` folder rather than its own. */
        val SHARED_FILES = setOf("types", "moves", "machines", "abilities", "natures", "sets")

        /**
         * Where each logical file keeps its records, and the key a patch's `upsert`/`remove`
         * names them by. Map-shaped files (`learnsets`, `sets`) are keyed by their map keys.
         */
        val RECORD_KEYS: Map<String, Pair<String, (JsonObject) -> String?>> = mapOf(
            "species" to ("species" to field("id")),
            "moves" to ("moves" to field("id")),
            "abilities" to ("abilities" to field("id")),
            "natures" to ("natures" to field("id")),
            "types" to ("types" to field("id")),
            "items" to ("items" to field("id")),
            "locations" to ("locations" to field("id")),
            "trainers" to ("trainers" to field("id")),
            "bosses" to ("bosses" to field("id")),
            "special_encounters" to ("special_encounters" to field("id")),
            "machines" to ("machines" to field("item")),
            "tutors" to ("tutors" to { o -> "${o.str("move")}@${o.str("location")}" }),
            "encounters" to ("encounters" to { o ->
                val variant = o.str("variant")
                if (variant == null || variant == "default") o.str("area") else "${o.str("area")}#$variant"
            }),
            "item_locations" to ("item_locations" to { _ -> null }),
        )

        /** Files keyed by one field, which a new upserted record gets from its key when it leaves it out. */
        private val SIMPLE_KEY_FIELDS = mapOf(
            "species" to "id", "moves" to "id", "abilities" to "id", "natures" to "id", "types" to "id", "items" to "id",
            "locations" to "id", "trainers" to "id", "bosses" to "id", "special_encounters" to "id", "machines" to "item",
        )

        /** Map-shaped files: logical name → the top-level map its keys live in. */
        val MAP_FILES = mapOf("learnsets" to "learnsets", "sets" to "species")

        private fun field(name: String): (JsonObject) -> String? = { it.str(name) }

        private fun JsonObject.str(name: String): String? = (this[name] as? JsonPrimitive)?.contentOrNull

        /** RFC 7386: objects merge key by key, `null` deletes, anything else replaces (arrays wholesale). */
        fun mergePatch(target: JsonElement?, patch: JsonElement): JsonElement {
            if (patch !is JsonObject) return patch
            val base = (target as? JsonObject)?.toMutableMap() ?: mutableMapOf()
            for ((k, v) in patch) {
                if (v is JsonNull) base.remove(k) else base[k] = mergePatch(base[k], v)
            }
            return JsonObject(base)
        }

        /** Applies one patch file to [file] (null when the base has none). See docs/multi-gen.md. */
        fun applyPatch(file: JsonElement?, patch: JsonObject, logical: String, where: String): JsonElement {
            var doc: JsonObject = (patch["replace"]?.takeUnless { it is JsonNull } ?: file ?: JsonObject(emptyMap())) as? JsonObject
                ?: throw GameDataException("$where: $logical is not an object")
            patch["merge"]?.let { doc = mergePatch(doc, it) as JsonObject }
            val remove = (patch["remove"] as? JsonArray)?.map { it.jsonPrimitive.content }.orEmpty()
            val upsert = patch["upsert"] as? JsonObject
            val append = patch["append"] as? JsonArray
            if (remove.isEmpty() && upsert == null && append == null) return doc

            MAP_FILES[logical]?.let { key ->
                if (append != null) throw GameDataException("$where: append needs a list file, and $logical is a map")
                val map = (doc[key] as? JsonObject)?.toMutableMap() ?: mutableMapOf()
                remove.forEach { map.remove(it) }
                upsert?.forEach { (k, v) -> if (v is JsonNull) map.remove(k) else map[k] = mergePatch(map[k], v) }
                return JsonObject(doc + (key to JsonObject(map)))
            }
            val (arrayKey, keyOf) = RECORD_KEYS[logical] ?: throw GameDataException("$where: cannot patch records of $logical")
            val records = (doc[arrayKey] as? JsonArray)?.map { it.jsonObject }?.toMutableList() ?: mutableListOf()
            if (remove.isNotEmpty()) records.removeAll { keyOf(it) in remove }
            upsert?.forEach { (k, v) ->
                val i = records.indexOfFirst { keyOf(it) == k }
                when {
                    v is JsonNull -> if (i >= 0) records.removeAt(i)
                    i >= 0 -> records[i] = mergePatch(records[i], v).jsonObject
                    else -> {
                        var created = mergePatch(JsonObject(emptyMap()), v).jsonObject
                        val simple = SIMPLE_KEY_FIELDS[logical]
                        if (created[simple ?: ""] == null && simple != null) created = JsonObject(created + (simple to JsonPrimitive(k)))
                        if (keyOf(created) != k) throw GameDataException("$where: new record '$k' has the key '${keyOf(created)}'")
                        records += created
                    }
                }
            }
            append?.forEach { records += it.jsonObject }
            return JsonObject(doc + (arrayKey to JsonArray(records)))
        }
    }
}
