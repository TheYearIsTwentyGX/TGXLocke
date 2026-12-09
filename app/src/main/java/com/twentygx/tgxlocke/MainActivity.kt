package com.twentygx.tgxlocke

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.CompositionLocalProvider
import com.twentygx.tgxlocke.ui.LocalAppContainer
import com.twentygx.tgxlocke.ui.TgxLockeRoot

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        val container = (application as TgxLockeApp).container
        setContent {
            CompositionLocalProvider(LocalAppContainer provides container) {
                TgxLockeRoot()
            }
        }
    }
}
