package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.hasScrollToIndexAction
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.ui.route.RouteTab
import com.twentygx.tgxlocke.ui.sheets.PickContent
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import com.twentygx.tgxlocke.ui.theme.TgxLockeTheme
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * The lockout warning on the player's own nuzlocke.app save, just before the Route 11
 * catch: the route line around Route 11 and Route 9, and Route 11's picker. Skipped
 * unless Gradle is run with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h891dp-xxhdpi")
class LockoutScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private fun state(): RunState {
        val text = javaClass.getResourceAsStream("/nzsav/first-nuzlocke.nzsav")!!.readBytes().decodeToString()
        val imported = NzsavImport.import(text, data, "first", now = 0).run
        val run = imported.copy(encounters = imported.encounters - "route_11", team = imported.team - "route_11")
        val route = RouteBuilder.build(run, data)
        return RunState(run, data, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, data))
    }

    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }
    private val actions = RunActions({}, {}, {}, {})

    private fun enabled() = assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())

    private fun shoot(name: String, dark: Boolean, scrollTo: String? = null, content: @Composable (RunState) -> Unit) {
        val state = state()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(state) }
            }
        }
        compose.waitForIdle()
        if (scrollTo != null) compose.onAllNodes(hasScrollToIndexAction()).onFirst().performScrollToNode(hasText(scrollTo))
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onRoot().captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    @Composable
    private fun Picker(state: RunState) {
        val c = Locke.colors
        val slot = state.placesByKey.getValue("route_11").slots.first { it.key == "route_11" }
        // The sheet's own window does not render here: draw its content on a sheet-shaped surface.
        Box(Modifier.fillMaxSize().background(c.ground.copy(alpha = 0.6f)), contentAlignment = Alignment.BottomCenter) {
            Column(Modifier.fillMaxWidth().clip(LockeShapes.sheet).background(c.surface).padding(top = 24.dp)) {
                Column(Modifier.padding(horizontal = 20.dp)) {
                    Text("Route 11", style = MaterialTheme.typography.headlineSmall)
                    Text("First encounter", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                }
                PickContent(state, vm, "route_11", slot, null, onLogged = {})
            }
        }
    }

    @Test fun routeLight() { enabled(); shoot("lockout-route", false, scrollTo = "Diglett's Cave") { RouteTab(it, vm, PaddingValues(), actions) } }
    @Test fun routeDark() { enabled(); shoot("lockout-route", true, scrollTo = "Diglett's Cave") { RouteTab(it, vm, PaddingValues(), actions) } }
    /** Further down, where the shared-pool rows are closest together. */
    @Test fun poolLight() { enabled(); shoot("lockout-pool", false, scrollTo = "Cinnabar Island") { RouteTab(it, vm, PaddingValues(), actions) } }
    @Test fun poolDark() { enabled(); shoot("lockout-pool", true, scrollTo = "Cinnabar Island") { RouteTab(it, vm, PaddingValues(), actions) } }
    @Test fun pickerLight() { enabled(); shoot("lockout-picker", false) { Picker(it) } }
    @Test fun pickerDark() { enabled(); shoot("lockout-picker", true) { Picker(it) } }
    @Test fun headerLight() { enabled(); shoot("lockout-header", false) { RouteTab(it, vm, PaddingValues(), actions) } }
}
