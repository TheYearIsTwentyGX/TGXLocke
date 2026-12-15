package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.data.json.FileGameDataSource
import com.twentygx.tgxlocke.data.json.GameDataSource
import com.twentygx.tgxlocke.data.json.JsonGameDataRepository
import com.twentygx.tgxlocke.domain.model.GameId
import kotlinx.coroutines.runBlocking
import java.io.File
import java.io.FileNotFoundException
import java.io.InputStream

/** Reads [layers] in order: the first that has a file wins; folder listings are merged. */
class LayeredGameDataSource(private vararg val layers: GameDataSource) : GameDataSource {
    override fun open(path: String): InputStream {
        for (layer in layers) {
            try {
                return layer.open(path)
            } catch (_: FileNotFoundException) {
            }
        }
        throw FileNotFoundException(path)
    }

    override fun list(dir: String): List<String> = layers.flatMap { it.list(dir) }.distinct().sorted()
}

/** The synthetic ROM hack fixtures (app/src/test/resources/fixtures): `tiny_hack` over LeafGreen, `tiny_hack_hard` over it. */
val hackFixtureDir: File = File(LayeredGameDataSource::class.java.getResource("/fixtures/games/tiny_hack/game.json")!!.toURI())
    .parentFile.parentFile.parentFile

val hackRepository = JsonGameDataRepository(LayeredGameDataSource(FileGameDataSource(hackFixtureDir), FileGameDataSource(dataDir)))

val tinyHack by lazy { runBlocking { hackRepository.load(GameId("tiny_hack")) } }
val tinyHackHard by lazy { runBlocking { hackRepository.load(GameId("tiny_hack_hard")) } }
