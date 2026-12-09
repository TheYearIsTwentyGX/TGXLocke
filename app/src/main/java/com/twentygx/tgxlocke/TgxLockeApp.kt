package com.twentygx.tgxlocke

import android.app.Application
import com.twentygx.tgxlocke.di.AppContainer

class TgxLockeApp : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}
