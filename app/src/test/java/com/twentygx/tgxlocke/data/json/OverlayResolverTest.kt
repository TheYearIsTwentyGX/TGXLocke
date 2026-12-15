package com.twentygx.tgxlocke.data.json

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.FileNotFoundException
import java.io.InputStream

/** The patch semantics of docs/multi-gen.md, on small in-memory documents. */
class OverlayResolverTest {
    private fun obj(s: String) = Json.parseToJsonElement(s).jsonObject

    private fun patch(file: String?, patch: String, logical: String) =
        OverlayResolver.applyPatch(file?.let(::obj), obj(patch), logical, "test").jsonObject

    @Test
    fun `merge patch merges objects, replaces arrays and deletes on null`() {
        val out = OverlayResolver.mergePatch(
            obj("""{"a":{"x":1,"y":2},"list":[1,2],"gone":true,"keep":"k"}"""),
            obj("""{"a":{"y":3,"z":4},"list":[9],"gone":null}"""),
        ).jsonObject
        assertEquals(obj("""{"a":{"x":1,"y":3,"z":4},"list":[9],"keep":"k"}"""), out)
    }

    @Test
    fun `upsert merges into a record by key, creates new ones and keeps the order`() {
        val out = patch(
            """{"species":[{"id":"a","types":["normal"],"base_stats":{"hp":1,"atk":2}},{"id":"b","types":["fire"]}]}""",
            """{"upsert":{"a":{"types":["fairy"],"base_stats":{"atk":5}},"c":{"types":["water"]}}}""",
            "species",
        )
        val records = out["species"]!!.jsonArray.map { it.jsonObject }
        assertEquals(listOf("a", "b", "c"), records.map { it["id"]!!.jsonPrimitive.content })
        assertEquals(obj("""{"id":"a","types":["fairy"],"base_stats":{"hp":1,"atk":5}}"""), records[0])
        assertEquals("c", records[2]["id"]!!.jsonPrimitive.content)
    }

    @Test
    fun `remove, null upserts and append`() {
        val out = patch(
            """{"item_locations":[{"item":"potion"}],"species":[]}""",
            """{"append":[{"item":"tm01"}]}""",
            "item_locations",
        )
        assertEquals(2, out["item_locations"]!!.jsonArray.size)
        val trimmed = patch("""{"moves":[{"id":"a"},{"id":"b"},{"id":"c"}]}""", """{"remove":["a"],"upsert":{"b":null}}""", "moves")
        assertEquals(listOf("c"), trimmed["moves"]!!.jsonArray.map { it.jsonObject["id"]!!.jsonPrimitive.content })
    }

    @Test
    fun `encounter tables are keyed by area, and by area#variant for variants`() {
        val out = patch(
            """{"encounters":[{"area":"r1","variant":"default","methods":[]},{"area":"r1","variant":"rain","methods":[]}]}""",
            """{"upsert":{"r1#rain":{"methods":[{"method":"surf"}]}}}""",
            "encounters",
        )
        val tables = out["encounters"]!!.jsonArray.map { it.jsonObject }
        assertTrue(tables[0]["methods"]!!.jsonArray.isEmpty())
        assertEquals("surf", tables[1]["methods"]!!.jsonArray[0].jsonObject["method"]!!.jsonPrimitive.content)
    }

    @Test
    fun `map files patch by key, and replace swaps the whole file`() {
        val out = patch("""{"learnsets":{"a":{"level_up":[[1,"tackle"]],"egg":["x"]}}}""", """{"upsert":{"a":{"egg":[]},"b":{"level_up":[]}}}""", "learnsets")
        assertEquals(obj("""{"a":{"level_up":[[1,"tackle"]],"egg":[]},"b":{"level_up":[]}}"""), out["learnsets"])
        val replaced = patch("""{"moves":[{"id":"a"}]}""", """{"replace":{"moves":[{"id":"z"}]}}""", "moves")
        assertEquals(obj("""{"moves":[{"id":"z"}]}"""), replaced)
    }

    @Test
    fun `a chain resolves game json layer by layer, and patches are not inherited`() {
        val files = mapOf(
            "games/base/game.json" to """{"id":"base","name":"Base","generation":3,"region":"r","shared_data":"shared/x","mechanics":{"natures":true},"files":{"species":"species.json"}}""",
            "games/hack/game.json" to """{"id":"hack","name":"Hack","hack":{"base":"base","version":"1"},"mechanics":{"category_split":"per_move"},"patches":{"species":"p.json"}}""",
            "games/hard/game.json" to """{"id":"hard","name":"Hard","hack":{"base":"hack"}}""",
        )
        val r = OverlayResolver(MapSource(files), Json).resolve("hard")
        assertEquals(listOf("base", "hack", "hard"), r.layers.map { it.id })
        assertEquals("Hard", r.gameJson["name"]!!.jsonPrimitive.content)
        assertEquals("hack", (r.gameJson["hack"] as JsonObject)["base"]!!.jsonPrimitive.content)
        assertEquals("1", (r.gameJson["hack"] as JsonObject)["version"]!!.jsonPrimitive.content)
        assertEquals(obj("""{"natures":true,"category_split":"per_move"}"""), r.gameJson["mechanics"])
        assertNull(r.gameJson["patches"])
        assertEquals("games/base/species.json", OverlayResolver(MapSource(files), Json).basePath(r, "species"))
        assertEquals("shared/x/moves.json", OverlayResolver(MapSource(files), Json).basePath(r, "moves"))
        assertFalse(OverlayResolver(MapSource(files), Json).resolve("base").isHack)
    }

    @Test(expected = GameDataException::class)
    fun `a base chain that loops is refused`() {
        val files = mapOf(
            "games/a/game.json" to """{"id":"a","hack":{"base":"b"}}""",
            "games/b/game.json" to """{"id":"b","hack":{"base":"a"}}""",
        )
        OverlayResolver(MapSource(files), Json).resolve("a")
    }

    private class MapSource(private val files: Map<String, String>) : GameDataSource {
        override fun open(path: String): InputStream = files[path]?.byteInputStream() ?: throw FileNotFoundException(path)

        override fun list(dir: String): List<String> = files.keys.filter { it.startsWith("$dir/") }.map { it.removePrefix("$dir/").substringBefore('/') }.distinct()
    }
}
