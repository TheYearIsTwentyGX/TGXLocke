package com.twentygx.tgxlocke.di

import android.content.Context
import com.twentygx.tgxlocke.data.json.AssetGameDataSource
import com.twentygx.tgxlocke.data.json.JsonGameDataRepository
import com.twentygx.tgxlocke.data.store.DataStoreRunRepository
import com.twentygx.tgxlocke.data.store.appStateStore
import com.twentygx.tgxlocke.domain.repo.GameDataRepository
import com.twentygx.tgxlocke.domain.repo.RunRepository

/**
 * Manual DI: one object built in [com.twentygx.tgxlocke.TgxLockeApp] and handed to
 * view models through their factories. [gameData] reads the JSON bundled as assets
 * (the `bundleGameData` Gradle task).
 */
class AppContainer(context: Context) {
    val gameData: GameDataRepository = JsonGameDataRepository(AssetGameDataSource(context.applicationContext.assets))
    val runs: RunRepository = DataStoreRunRepository(appStateStore(context.applicationContext))
    val clock: () -> Long = System::currentTimeMillis
}
