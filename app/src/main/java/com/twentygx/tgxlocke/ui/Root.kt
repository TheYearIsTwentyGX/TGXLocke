package com.twentygx.tgxlocke.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.twentygx.tgxlocke.di.AppContainer
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.TgxLockeTheme

val LocalAppContainer = staticCompositionLocalOf<AppContainer> { error("No AppContainer provided") }

@Composable
fun TgxLockeRoot() {
    val container = LocalAppContainer.current
    val app: AppViewModel = viewModel { AppViewModel(container) }
    val settings by app.settings.collectAsStateWithLifecycle()
    TgxLockeTheme(settings.theme) {
        Box(Modifier.fillMaxSize().background(Locke.colors.ground)) {
            AppNavHost(app)
        }
    }
}
