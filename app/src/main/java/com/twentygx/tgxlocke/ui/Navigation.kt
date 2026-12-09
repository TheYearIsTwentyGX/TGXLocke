package com.twentygx.tgxlocke.ui

import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.toRoute
import com.twentygx.tgxlocke.ui.analysis.TeamAnalysisScreen
import com.twentygx.tgxlocke.ui.bosses.BossDetailScreen
import com.twentygx.tgxlocke.ui.journal.JournalScreen
import com.twentygx.tgxlocke.ui.party.PokemonScreen
import com.twentygx.tgxlocke.ui.reference.LocalReferenceNav
import com.twentygx.tgxlocke.ui.reference.LocationScreen
import com.twentygx.tgxlocke.ui.reference.ReferenceNav
import com.twentygx.tgxlocke.ui.reference.SpeciesScreen
import com.twentygx.tgxlocke.ui.runs.NewRunScreen
import com.twentygx.tgxlocke.ui.runs.RunsScreen
import com.twentygx.tgxlocke.ui.settings.AppSettingsScreen
import com.twentygx.tgxlocke.ui.settings.BackupsScreen
import com.twentygx.tgxlocke.ui.settings.RunSettingsScreen
import com.twentygx.tgxlocke.ui.theme.LocalReducedMotion
import com.twentygx.tgxlocke.ui.theme.LockeMotion
import kotlinx.serialization.Serializable

@Serializable data object RunsRoute
@Serializable data object NewRunRoute
@Serializable data class RunRoute(val runId: String)
@Serializable data class BossRoute(val runId: String, val bossId: String)
@Serializable data class RunSettingsRoute(val runId: String)
@Serializable data class SpeciesRoute(val runId: String, val speciesId: String, val slotKey: String? = null)
@Serializable data class PokemonRoute(val runId: String, val slotKey: String)
@Serializable data class LocationRoute(val runId: String, val locationId: String)
@Serializable data object AppSettingsRoute
@Serializable data class AnalysisRoute(val runId: String)
@Serializable data class JournalRoute(val runId: String, val attempts: Boolean = false)
@Serializable data object BackupsRoute

@Composable
fun AppNavHost(app: AppViewModel) {
    val runs by app.runs.collectAsStateWithLifecycle()
    val active by app.activeRunId.collectAsStateWithLifecycle()
    val runsReady = runs as? Loadable.Ready ?: return
    val activeReady = active as? Loadable.Ready ?: return

    val start: Any = remember {
        val id = activeReady.value
        if (id != null && runsReady.value.any { it.id == id }) RunRoute(id) else RunsRoute
    }
    val nav = rememberNavController()
    val reduced = LocalReducedMotion.current
    val container = LocalAppContainer.current

    NavHost(
        navController = nav,
        startDestination = start,
        enterTransition = { if (reduced) fadeIn() else slideInHorizontally(LockeMotion.medium()) { it / 6 } + fadeIn(LockeMotion.medium()) },
        exitTransition = { fadeOut(LockeMotion.quick()) },
        popEnterTransition = { fadeIn(LockeMotion.medium()) },
        popExitTransition = { if (reduced) fadeOut() else slideOutHorizontally(LockeMotion.medium()) { it / 6 } + fadeOut(LockeMotion.quick()) },
    ) {
        composable<RunsRoute> {
            RunsScreen(
                app = app,
                onOpenRun = { id -> app.setActive(id); nav.openRun(id) },
                onNewRun = { nav.navigate(NewRunRoute) },
                onSettings = { nav.navigate(AppSettingsRoute) },
            )
        }
        composable<NewRunRoute> {
            NewRunScreen(
                app = app,
                onBack = { nav.popBackStack() },
                onCreated = { id -> nav.openRun(id) },
            )
        }
        composable<RunRoute> { entry ->
            val route = entry.toRoute<RunRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            CompositionLocalProvider(LocalReferenceNav provides nav.referenceNav(route.runId)) {
                RunHomeScreen(
                    vm = vm,
                    onSwitchRun = { nav.navigate(RunsRoute) { popUpTo(0) { inclusive = true } } },
                    onOpenBoss = { bossId -> nav.navigate(BossRoute(route.runId, bossId)) },
                    onRunSettings = { nav.navigate(RunSettingsRoute(route.runId)) },
                    onAnalysis = { nav.navigate(AnalysisRoute(route.runId)) },
                    onJournal = { nav.navigate(JournalRoute(route.runId)) },
                    onPokemon = { key -> nav.navigate(PokemonRoute(route.runId, key)) },
                )
            }
        }
        composable<PokemonRoute> { entry ->
            val route = entry.toRoute<PokemonRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            CompositionLocalProvider(LocalReferenceNav provides nav.referenceNav(route.runId)) {
                PokemonScreen(vm = vm, slotKey = route.slotKey, onBack = { nav.popBackStack() })
            }
        }
        composable<SpeciesRoute> { entry ->
            val route = entry.toRoute<SpeciesRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            CompositionLocalProvider(LocalReferenceNav provides nav.referenceNav(route.runId)) {
                SpeciesScreen(vm = vm, speciesId = route.speciesId, slotKey = route.slotKey, onBack = { nav.popBackStack() })
            }
        }
        composable<LocationRoute> { entry ->
            val route = entry.toRoute<LocationRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            CompositionLocalProvider(LocalReferenceNav provides nav.referenceNav(route.runId)) {
                LocationScreen(vm = vm, locationId = route.locationId, onBack = { nav.popBackStack() })
            }
        }
        composable<BossRoute> { entry ->
            val route = entry.toRoute<BossRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            CompositionLocalProvider(LocalReferenceNav provides nav.referenceNav(route.runId)) {
                BossDetailScreen(vm = vm, bossId = route.bossId, onBack = { nav.popBackStack() })
            }
        }
        composable<RunSettingsRoute> { entry ->
            val route = entry.toRoute<RunSettingsRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            RunSettingsScreen(
                vm = vm,
                onBack = { nav.popBackStack() },
                onJournal = { attempts -> nav.navigate(JournalRoute(route.runId, attempts)) },
                onDeleted = {
                    app.delete(route.runId)
                    nav.navigate(RunsRoute) { popUpTo(0) { inclusive = true } }
                },
            )
        }
        composable<AppSettingsRoute> {
            AppSettingsScreen(app = app, onBack = { nav.popBackStack() }, onImported = { id -> nav.openRun(id) }, onBackups = { nav.navigate(BackupsRoute) })
        }
        composable<AnalysisRoute> { entry ->
            val route = entry.toRoute<AnalysisRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            TeamAnalysisScreen(vm = vm, onBack = { nav.popBackStack() })
        }
        composable<JournalRoute> { entry ->
            val route = entry.toRoute<JournalRoute>()
            val vm: RunViewModel = viewModel(key = "run-${route.runId}") { RunViewModel(route.runId, container) }
            JournalScreen(vm = vm, startOnAttempts = route.attempts, onBack = { nav.popBackStack() })
        }
        composable<BackupsRoute> {
            // Restoring changes which runs exist, so go back to the run list rather than to a screen of a run that may be gone.
            BackupsScreen(container.backups, onBack = { nav.popBackStack() }, onRestored = { nav.navigate(RunsRoute) { popUpTo(0) { inclusive = true } } })
        }
    }
}

/** A run is a home screen: opening one clears the stack, and its header leads back to the run list. */
private fun NavHostController.openRun(id: String) {
    navigate(RunRoute(id)) { popUpTo(0) { inclusive = true } }
}

/** Links from any screen of a run to the Pokémon and place screens of the same run. */
private fun NavHostController.referenceNav(runId: String) = ReferenceNav(
    openSpecies = { id, slotKey -> navigate(SpeciesRoute(runId, id, slotKey)) },
    openLocation = { id -> navigate(LocationRoute(runId, id)) },
    openBoss = { id -> navigate(BossRoute(runId, id)) },
)
