package com.twentygx.tgxlocke.di

import android.content.Context
import com.twentygx.tgxlocke.data.json.AssetGameDataSource
import com.twentygx.tgxlocke.data.json.JsonGameDataRepository
import com.twentygx.tgxlocke.data.store.BackupManager
import com.twentygx.tgxlocke.data.store.DataStoreRunRepository
import com.twentygx.tgxlocke.data.store.appStateStore
import com.twentygx.tgxlocke.domain.logic.UndoHistory
import com.twentygx.tgxlocke.domain.repo.GameDataRepository
import com.twentygx.tgxlocke.domain.repo.RunRepository
import java.io.File

/**
 * Manual DI: one object built in [com.twentygx.tgxlocke.TgxLockeApp] and handed to
 * view models through their factories. [gameData] reads the JSON bundled as assets
 * (the `bundleGameData` Gradle task).
 */
class AppContainer(context: Context) {
    val gameData: GameDataRepository = JsonGameDataRepository(AssetGameDataSource(context.applicationContext.assets))
    private val store = appStateStore(context.applicationContext)
    val runs: RunRepository = DataStoreRunRepository(store)
    val clock: () -> Long = System::currentTimeMillis

    /** Rolling local snapshots of every run; see [BackupManager]. Started by the app, not here. */
    val backups = BackupManager(store, File(context.applicationContext.filesDir, "backups"), clock)

    /** Undo for the last few edits of each run, shared by every screen of a run. */
    val undo = UndoHistory()
}
