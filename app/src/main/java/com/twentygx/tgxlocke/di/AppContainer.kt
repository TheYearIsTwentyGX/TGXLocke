package com.twentygx.tgxlocke.di

import android.content.Context
import com.twentygx.tgxlocke.data.fake.FakeGameDataRepository
import com.twentygx.tgxlocke.data.store.DataStoreRunRepository
import com.twentygx.tgxlocke.data.store.appStateStore
import com.twentygx.tgxlocke.domain.repo.GameDataRepository
import com.twentygx.tgxlocke.domain.repo.RunRepository

/**
 * Manual DI: one object built in [com.twentygx.tgxlocke.TgxLockeApp] and handed to
 * view models through their factories. Swap [gameData] here when the JSON loader lands.
 */
class AppContainer(context: Context) {
    val gameData: GameDataRepository = FakeGameDataRepository()
    val runs: RunRepository = DataStoreRunRepository(appStateStore(context.applicationContext))
    val clock: () -> Long = System::currentTimeMillis
}
