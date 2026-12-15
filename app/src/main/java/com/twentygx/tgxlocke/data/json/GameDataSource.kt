package com.twentygx.tgxlocke.data.json

import android.content.res.AssetManager
import java.io.File
import java.io.FileNotFoundException
import java.io.InputStream

/**
 * Read access to the bundled `data/` tree (docs/data-schema.md). Paths are relative to
 * `data/`, as the contract writes them: `games/leafgreen/game.json`,
 * `shared/gen3/moves.json`, `shared/gen3/sprites/icon/bulbasaur-<sha8>.png`.
 */
interface GameDataSource {
    /** Opens a file; throws [FileNotFoundException] when it is not bundled. */
    fun open(path: String): InputStream

    /** Names directly under [dir], or empty when there is no such folder. */
    fun list(dir: String): List<String>
}

/** The APK's copy: the `bundleGameData` Gradle task puts `data/` at the assets root. */
class AssetGameDataSource(private val assets: AssetManager) : GameDataSource {
    override fun open(path: String): InputStream = assets.open(path)

    override fun list(dir: String): List<String> = assets.list(dir)?.toList().orEmpty()
}

/** The repo's `data/` folder on disk: what unit tests read. */
class FileGameDataSource(private val root: File) : GameDataSource {
    override fun open(path: String): InputStream = File(root, path).inputStream()

    override fun list(dir: String): List<String> = File(root, dir).list()?.sorted().orEmpty()
}
