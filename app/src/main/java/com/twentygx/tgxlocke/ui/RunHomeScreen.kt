package com.twentygx.tgxlocke.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material.icons.filled.Face
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.twentygx.tgxlocke.ui.bosses.BossesTab
import com.twentygx.tgxlocke.ui.components.UndoSnackbarEffect
import com.twentygx.tgxlocke.ui.party.PartyTab
import com.twentygx.tgxlocke.ui.reference.DexIcon
import com.twentygx.tgxlocke.ui.reference.DexTab
import com.twentygx.tgxlocke.ui.route.RouteTab
import com.twentygx.tgxlocke.ui.sheets.DeathSheet
import com.twentygx.tgxlocke.ui.sheets.EncounterSheet
import com.twentygx.tgxlocke.ui.theme.Locke

enum class RunTab(val label: String, val icon: ImageVector) {
    ROUTE("Route", Icons.AutoMirrored.Filled.List),
    PARTY("Party", Icons.Filled.Face),
    BOSSES("Bosses", Icons.Filled.Star),
    DEX("Dex", DexIcon),
}

/** What a run's tabs need to open sheets and screens. */
class RunActions(
    val openSlot: (String) -> Unit,
    val openBoss: (String) -> Unit,
    val switchRun: () -> Unit,
    val runSettings: () -> Unit,
    val openAnalysis: () -> Unit = {},
    val openJournal: () -> Unit = {},
    /** A run Pokémon's read-only details, from the party, box and graveyard. */
    val openPokemon: (String) -> Unit = {},
)

@Composable
fun RunHomeScreen(
    vm: RunViewModel,
    onSwitchRun: () -> Unit,
    onOpenBoss: (String) -> Unit,
    onRunSettings: () -> Unit,
    onAnalysis: () -> Unit = {},
    onJournal: () -> Unit = {},
    onPokemon: (slotKey: String) -> Unit = {},
) {
    val state by vm.state.collectAsStateWithLifecycle()
    val c = Locke.colors
    var tab by rememberSaveable { mutableStateOf(RunTab.ROUTE) }
    var sheetKey by rememberSaveable { mutableStateOf<String?>(null) }
    var deathKey by rememberSaveable { mutableStateOf<String?>(null) }
    val snackbar = remember { SnackbarHostState() }
    LaunchedEffect(vm) { vm.messages.collect { snackbar.showSnackbar(it) } }
    UndoSnackbarEffect(vm, snackbar)

    val s = state
    if (s == null) {
        Box(Modifier.fillMaxSize().background(c.ground))
        return
    }
    val actions = RunActions(
        openSlot = { sheetKey = it },
        openBoss = onOpenBoss,
        switchRun = onSwitchRun,
        runSettings = onRunSettings,
        openAnalysis = onAnalysis,
        openJournal = onJournal,
        openPokemon = onPokemon,
    )

    Scaffold(
        containerColor = c.ground,
        snackbarHost = { SnackbarHost(snackbar) },
        bottomBar = {
            NavigationBar(containerColor = c.surface, tonalElevation = androidx.compose.ui.unit.Dp(0f)) {
                RunTab.entries.forEach { t ->
                    NavigationBarItem(
                        selected = tab == t,
                        onClick = { tab = t },
                        icon = { Icon(t.icon, contentDescription = null) },
                        label = { Text(t.label) },
                        colors = NavigationBarItemDefaults.colors(
                            selectedIconColor = c.ground,
                            indicatorColor = c.lineStrong,
                            selectedTextColor = c.ink,
                            unselectedIconColor = c.inkMuted,
                            unselectedTextColor = c.inkMuted,
                        ),
                    )
                }
            }
        },
    ) { padding: PaddingValues ->
        when (tab) {
            RunTab.ROUTE -> RouteTab(s, vm, padding, actions)
            RunTab.PARTY -> PartyTab(s, vm, padding, actions)
            RunTab.BOSSES -> BossesTab(s, padding, actions, onEdit = { block -> vm.edit(block = block) })
            RunTab.DEX -> DexTab(s, vm, padding)
        }
    }

    sheetKey?.let { key ->
        EncounterSheet(
            state = s,
            vm = vm,
            slotKey = key,
            onDismiss = { sheetKey = null },
            onMarkDead = {
                sheetKey = null
                deathKey = key
            },
        )
    }
    deathKey?.let { key ->
        DeathSheet(state = s, vm = vm, slotKey = key, onDismiss = { deathKey = null })
    }
}
