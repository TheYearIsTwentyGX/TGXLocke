package com.twentygx.tgxlocke

import android.app.Application
import com.twentygx.tgxlocke.di.AppContainer
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class TgxLockeApp : Application() {
    private val appScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
        // Parse the bundled game data while the first frame draws, so the run screen
        // finds it cached. load() caches and shares an in-flight parse.
        CoroutineScope(SupervisorJob() + Dispatchers.Default).launch {
            container.gameData.games().firstOrNull()?.let { runCatching { container.gameData.load(it.id) } }
        }
        container.backups.start(appScope)
    }
}
