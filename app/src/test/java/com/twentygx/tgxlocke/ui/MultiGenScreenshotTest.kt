package com.twentygx.tgxlocke.ui

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.isRoot
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import com.twentygx.tgxlocke.TgxLockeApp
import androidx.compose.foundation.layout.PaddingValues
import com.twentygx.tgxlocke.domain.data
import com.twentygx.tgxlocke.domain.gameDataRepository
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.ui.bosses.BossesTab
import com.twentygx.tgxlocke.ui.reference.LocationContent
import com.twentygx.tgxlocke.ui.reference.SpeciesContent
import com.twentygx.tgxlocke.ui.route.RouteTab
import kotlinx.coroutines.runBlocking
import com.twentygx.tgxlocke.domain.logic.EncounterEdits
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.ThemeMode
import com.twentygx.tgxlocke.domain.model.VersionGroups
import com.twentygx.tgxlocke.domain.newRun
import com.twentygx.tgxlocke.domain.ok
import com.twentygx.tgxlocke.domain.tinyHack
import com.twentygx.tgxlocke.ui.analysis.TeamAnalysisContent
import com.twentygx.tgxlocke.ui.calc.CalcStart
import com.twentygx.tgxlocke.ui.calc.DamageCalcPanel
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.party.PokemonContent
import com.twentygx.tgxlocke.ui.sheets.EncounterSheet
import com.twentygx.tgxlocke.ui.settings.RulesetEditor
import com.twentygx.tgxlocke.ui.theme.Locke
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
 * The screens under other generations' rules (docs/multi-gen.md). `gen2-*` renders LeafGreen's data
 * under Crystal's mechanics: no natures or abilities, DVs and stat exp. `hack-*` renders the synthetic
 * ROM hack (fixtures/games/tiny_hack): Fairy in the chart and the per-move split. `platinum-*` renders
 * Platinum (data/games/platinum): time-of-day tables, honey trees, the radar and dual-slot toggle, Barry by starter, Gen 4 evolutions.
 * `emerald-imperium-*` renders a real ROM hack (data/games/emerald_imperium); `renegade-platinum-*` renders
 * one built from documentation (data/games/renegade_platinum): its own tables, Fairy, Lucas or Dawn. `radical-red-*`
 * renders a FireRed hack (data/games/radical_red): 27 starters, day and night tables, raids, Gen 9 species. `run-and-bun-*`
 * renders an Emerald hack built from its docs and calculator (data/games/run_and_bun): exact boss sets, caps, Gen 8 rules. `unbound-*`
 * renders a FireRed hack built from its engine source (data/games/unbound, a preview): day, night and swarm tables, Expert bosses. `emerald-kaizo-*`
 * renders an Emerald hack built from a recompilation (data/games/emerald_kaizo): its added fights as mini-bosses, a table that notes the
 * hack's encounter sheet. `redux-*` renders a Black 2 hack built from documentation (data/games/blaze_black_2_redux, a preview):
 * Hugh by starter, the optional fights as mini-bosses, seasonal tables, Fairy. Skipped unless
 * Gradle runs with -Pscreenshots.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h1500dp-xhdpi")
class MultiGenScreenshotTest {
    @get:Rule val compose = createComposeRule()

    private val now = 1_796_817_600_000L
    private val platinum by lazy { runBlocking { gameDataRepository.load(GameId("platinum")) } }
    private val imperium by lazy { runBlocking { gameDataRepository.load(GameId("emerald_imperium")) } }
    private val renegade by lazy { runBlocking { gameDataRepository.load(GameId("renegade_platinum")) } }
    private val radRed by lazy { runBlocking { gameDataRepository.load(GameId("radical_red")) } }
    private val runBun by lazy { runBlocking { gameDataRepository.load(GameId("run_and_bun")) } }
    private val kaizo by lazy { runBlocking { gameDataRepository.load(GameId("emerald_kaizo")) } }
    private val unbound by lazy { runBlocking { gameDataRepository.load(GameId("unbound")) } }
    private val redux by lazy { runBlocking { gameDataRepository.load(GameId("blaze_black_2_redux")) } }
    private val crystal by lazy { data.withMechanics(VersionGroups.byId("crystal")!!.mechanics) }
    private val vm by lazy { RunViewModel("screenshot", ApplicationProvider.getApplicationContext<TgxLockeApp>().container) }

    private fun stateOf(d: GameData): RunState {
        var run = newRun(starter = "bulbasaur")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sprout", level = 14, moves = listOf("vine_whip", "tackle")) }.ok()
        run = EncounterEdits.log(run, "route_1", "rattata", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Nibbles", level = 13, nature = "jolly", moves = listOf("bite", "quick_attack", "tail_whip")) }.ok()
        run = EncounterEdits.log(run, "route_3", "clefairy", EncounterStatus.CAPTURED, 4, 9).ok()
        run = EncounterEdits.update(run, "route_3", 5) { it.copy(nickname = "Moon", level = 12, moves = listOf("pound", "growl")) }.ok()
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    /** A Platinum run a few routes in: Turtwig, a Starly and a Shinx, Barry beaten once. */
    private fun platinumState(): RunState {
        val d = platinum
        var run = newRun(Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), starter = "turtwig", game = d)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sprig", level = 11, nature = "adamant", moves = listOf("tackle", "withdraw", "absorb")) }.ok()
        run = EncounterEdits.log(run, "route_201", "starly", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_201", 3) { it.copy(nickname = "Pip", level = 10, nature = "jolly") }.ok()
        run = RunEdits.beatBoss(run, "rival_route_201", 4)
        run = EncounterEdits.log(run, "route_202", "shinx", EncounterStatus.CAPTURED, 5, 4).ok()
        run = EncounterEdits.update(run, "route_202", 6) { it.copy(nickname = "Volt", level = 9) }.ok()
        run = EncounterEdits.log(run, "route_203", "abra", EncounterStatus.MISSED, 7).ok()
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }

    private fun shoot(
        name: String,
        dark: Boolean,
        d: GameData,
        capture: SemanticsMatcher = isRoot(),
        state: () -> RunState = { stateOf(d) },
        content: @Composable (RunState) -> Unit,
    ) {
        assumeTrue(System.getProperty("tgx.screenshots").orEmpty().isNotEmpty())
        val state = state()
        compose.setContent {
            TgxLockeTheme(if (dark) ThemeMode.DARK else ThemeMode.LIGHT) {
                Box(Modifier.fillMaxSize().background(Locke.colors.ground)) { content(state) }
            }
        }
        compose.waitForIdle()
        val dir = File(System.getProperty("tgx.screenshotDir") ?: "build/screenshots").apply { mkdirs() }
        File(dir, "$name-${if (dark) "dark" else "light"}.png").outputStream().use {
            compose.onNode(capture).captureToImage().asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it)
        }
    }

    private fun gen2Pokemon(dark: Boolean) = shoot("gen2-pokemon", dark, crystal) { PokemonContent(it, "route_1", onBack = {}, onEdit = {}, onLevel = {}, now = now) }
    private fun gen2Calc(dark: Boolean) = shoot("gen2-calc", dark, crystal) { DamageCalcPanel(it, crystal.boss("brock"), CalcStart("m:route_1", "b:1", "bite")) }
    private fun gen2Sheet(dark: Boolean) = shoot("gen2-sheet", dark, crystal, capture = isDialog()) { EncounterSheet(it, vm, "route_1", {}, {}) }
    private fun hackAnalysis(dark: Boolean) = shoot("hack-analysis", dark, tinyHack) {
        TeamAnalysisContent(it, false, {}, scopeSwitch = { PillSegments(listOf("Team", "Team and box"), "Team", { s -> s }, {}, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) })
    }
    private fun hackCalc(dark: Boolean) = shoot("hack-calc", dark, tinyHack) { DamageCalcPanel(it, tinyHack.boss("brock"), CalcStart("m:route_1", "b:1", "bite")) }

    private val actions = RunActions({}, {}, {}, {})
    private val noop: (String, Boolean) -> Unit = { _, _ -> }
    private fun pt(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("platinum-$name", dark, platinum, state = ::platinumState, content = content)
    private fun ptRoute(dark: Boolean) = pt("route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun ptBosses(dark: Boolean) = pt("bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun ptLocation(dark: Boolean) = pt("location-route-201", dark) { LocationContent(it, "route_201", {}, noop) }
    private fun ptMarsh(dark: Boolean) = pt("location-honey-trees", dark) { LocationContent(it, "floaroma_meadow", {}, noop) }
    private fun ptRuleset(dark: Boolean) = pt("ruleset", dark) {
        RulesetEditor(it.run.ruleset.copy(radarAndDualSlot = true), {}, offerRadarAndDualSlot = it.data.game.mechanics.hasOptInConditions)
    }
    private fun ptEevee(dark: Boolean) = pt("species-eevee", dark) { SpeciesContent(it, "eevee", null, {}, noop) }

    /** A fresh Emerald Imperium run, Turtwig chosen: the hack's own Luxray (Electric/Dark), graded without Smogon. */
    private fun imperiumState(): RunState {
        val run = newRun(Ruleset.Nuzlocke, starter = "turtwig", game = imperium)
        val route = RouteBuilder.build(run, imperium)
        return RunState(run, imperium, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, imperium))
    }
    private fun imperiumLuxray(dark: Boolean) =
        shoot("emerald-imperium-species-luxray", dark, imperium, state = ::imperiumState) { SpeciesContent(it, "luxray", null, {}, noop) }

    /** A Renegade Platinum run as Dawn with Piplup: a Starly and a Shinx, Barry and Lucas beaten. */
    private fun renegadeState(): RunState {
        val d = renegade
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "piplup", d, 1, "dawn")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Pip", level = 9, nature = "modest", moves = listOf("pound", "bubble", "growl")) }.ok()
        run = EncounterEdits.log(run, "route_201", "starly", EncounterStatus.CAPTURED, 2, 4).ok()
        run = EncounterEdits.update(run, "route_201", 3) { it.copy(nickname = "Gale", level = 8, nature = "jolly") }.ok()
        run = RunEdits.beatBoss(run, "rival_route_201", 4)
        run = EncounterEdits.log(run, "route_202", "shinx", EncounterStatus.CAPTURED, 5, 5).ok()
        run = EncounterEdits.update(run, "route_202", 6) { it.copy(nickname = "Spark", level = 9) }.ok()
        run = RunEdits.beatBoss(run, "lucas_dawn_route_202", 7)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }
    private fun rp(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("renegade-platinum-$name", dark, renegade, state = ::renegadeState, content = content)
    private fun rpRoute(dark: Boolean) = rp("route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun rpBosses(dark: Boolean) = rp("bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun rpLocation(dark: Boolean) = rp("location-route-201", dark) { LocationContent(it, "route_201", {}, noop) }
    private fun rpClefairy(dark: Boolean) = rp("species-clefairy", dark) { SpeciesContent(it, "clefairy", null, {}, noop) }

    /** A Radical Red run with Charmander: the rival beaten in Oak's lab, a Bidoof on Route 1. */
    private fun radRedState(): RunState {
        val d = radRed
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "charmander", d, 1)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Ember", level = 7, nature = "naive", moves = listOf("scratch", "ember", "growl")) }.ok()
        run = RunEdits.beatBoss(run, "rival_oaks_lab", 2)
        run = EncounterEdits.log(run, "route_1", "bidoof", EncounterStatus.CAPTURED, 3, 4).ok()
        run = EncounterEdits.update(run, "route_1", 4) { it.copy(nickname = "Buck", level = 5, nature = "adamant") }.ok()
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }
    private fun rr(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("radical-red-$name", dark, radRed, state = ::radRedState, content = content)
    private fun rrRoute(dark: Boolean) = rr("route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun rrLocation(dark: Boolean) = rr("location-route-1", dark) { LocationContent(it, "route_1", {}, noop) }
    private fun rrPancham(dark: Boolean) = rr("species-pancham", dark) { SpeciesContent(it, "pancham", null, {}, noop) }

    /** A Run & Bun run as May with Turtwig: the rival beaten on Route 103, a Lillipup on Route 101. */
    private fun runBunState(): RunState {
        val d = runBun
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "turtwig", d, 1, "may")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Sprout", level = 8, nature = "adamant", moves = listOf("tackle", "withdraw", "absorb")) }.ok()
        run = EncounterEdits.log(run, "route_101", "lillipup", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_101", 3) { it.copy(nickname = "Biscuit", level = 7, nature = "jolly") }.ok()
        run = RunEdits.beatBoss(run, "rival_route_103", 4)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }
    private fun rb(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("run-and-bun-$name", dark, runBun, state = ::runBunState, content = content)
    private fun rbRoute(dark: Boolean) = rb("route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun rbBosses(dark: Boolean) = rb("bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun rbLocation(dark: Boolean) = rb("location-route-101", dark) { LocationContent(it, "route_101", {}, noop) }
    private fun rbHaunter(dark: Boolean) = rb("species-haunter", dark) { SpeciesContent(it, "haunter", null, {}, noop) }

    /** An Emerald Kaizo run as Brendan with Mudkip: the rival beaten on Route 103, a Zigzagoon on Route 101. */
    private fun kaizoState(): RunState {
        val d = kaizo
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "mudkip", d, 1, "brendan")
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Mudd", level = 7, nature = "relaxed", moves = listOf("tackle", "growl", "mud_slap")) }.ok()
        val r101 = d.location("route_101")!!.areas.first().wild.first().speciesId
        run = EncounterEdits.log(run, "route_101", r101, EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_101", 3) { it.copy(nickname = "Dash", level = 6, nature = "jolly") }.ok()
        run = RunEdits.beatBoss(run, "rival_route_103", 4)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }
    private fun ek(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("emerald-kaizo-$name", dark, kaizo, state = ::kaizoState, content = content)
    private fun ekBosses(dark: Boolean) = ek("bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun ekLocation(dark: Boolean) = ek("location-route-122", dark) { LocationContent(it, "route_122", {}, noop) }

    @Test fun kaizoBossesLight() = ekBosses(false)
    @Test fun kaizoBossesDark() = ekBosses(true)
    @Test fun kaizoLocationLight() = ekLocation(false)
    @Test fun kaizoLocationDark() = ekLocation(true)

    /** An Unbound (Expert) run with Gible: the rival beaten on Frozen Heights, a Vanillite on Route 1. */
    private fun unboundState(): RunState {
        val d = unbound
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "gible", d, 1)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Shark", level = 12, nature = "jolly", moves = listOf("tackle", "sand_attack", "dragon_breath")) }.ok()
        run = EncounterEdits.log(run, "route_1", "vanillite", EncounterStatus.CAPTURED, 2, 3).ok()
        run = EncounterEdits.update(run, "route_1", 3) { it.copy(nickname = "Scoop", level = 10, nature = "modest") }.ok()
        run = RunEdits.beatBoss(run, "rival_frozen_heights", 4)
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }
    private fun ub(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("unbound-$name", dark, unbound, state = ::unboundState, content = content)
    private fun ubRoute(dark: Boolean) = ub("route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun ubBosses(dark: Boolean) = ub("bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun ubLocation(dark: Boolean) = ub("location-route-2", dark) { LocationContent(it, "route_2", {}, noop) }
    private fun ubGarchomp(dark: Boolean) = ub("species-garchomp", dark) { SpeciesContent(it, "garchomp", null, {}, noop) }

    /** A Blaze Black 2 Redux run with Tepig: Hugh beaten in Aspertia City, a Patrat on Route 19. */
    private fun reduxState(): RunState {
        val d = redux
        var run = RunEdits.create("run-1", "Test", d.game.id, Ruleset.Nuzlocke.copy(levelCaps = LevelCapScope.EVERYTHING), "tepig", d, 1)
        run = EncounterEdits.update(run, RouteBuilder.STARTER_KEY, 1) { it.copy(nickname = "Ember", level = 7, nature = "adamant", moves = listOf("tackle", "tail_whip", "ember")) }.ok()
        run = RunEdits.beatBoss(run, "hugh_aspertia", 2)
        run = EncounterEdits.log(run, "route_19", "patrat", EncounterStatus.CAPTURED, 3, 4).ok()
        run = EncounterEdits.update(run, "route_19", 4) { it.copy(nickname = "Scout", level = 5, nature = "jolly") }.ok()
        val route = RouteBuilder.build(run, d)
        return RunState(run, d, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, d))
    }
    private fun bb(name: String, dark: Boolean, content: @Composable (RunState) -> Unit) =
        shoot("redux-$name", dark, redux, state = ::reduxState, content = content)
    private fun bbRoute(dark: Boolean) = bb("route", dark) { RouteTab(it, vm, PaddingValues(), actions) }
    private fun bbBosses(dark: Boolean) = bb("bosses", dark) { BossesTab(it, PaddingValues(), actions) }
    private fun bbLocation(dark: Boolean) = bb("location-route-20", dark) { LocationContent(it, "route_20", {}, noop) }
    private fun bbClefairy(dark: Boolean) = bb("species-clefairy", dark) { SpeciesContent(it, "clefairy", null, {}, noop) }

    @Test fun reduxRouteLight() = bbRoute(false)
    @Test fun reduxRouteDark() = bbRoute(true)
    @Test fun reduxBossesLight() = bbBosses(false)
    @Test fun reduxBossesDark() = bbBosses(true)
    @Test fun reduxLocationLight() = bbLocation(false)
    @Test fun reduxLocationDark() = bbLocation(true)
    @Test fun reduxClefairyLight() = bbClefairy(false)
    @Test fun reduxClefairyDark() = bbClefairy(true)
    @Test fun unboundRouteLight() = ubRoute(false)
    @Test fun unboundRouteDark() = ubRoute(true)
    @Test fun unboundBossesLight() = ubBosses(false)
    @Test fun unboundBossesDark() = ubBosses(true)
    @Test fun unboundLocationLight() = ubLocation(false)
    @Test fun unboundLocationDark() = ubLocation(true)
    @Test fun unboundGarchompLight() = ubGarchomp(false)
    @Test fun unboundGarchompDark() = ubGarchomp(true)
    @Test fun runBunRouteLight() = rbRoute(false)
    @Test fun runBunRouteDark() = rbRoute(true)
    @Test fun runBunBossesLight() = rbBosses(false)
    @Test fun runBunBossesDark() = rbBosses(true)
    @Test fun runBunLocationLight() = rbLocation(false)
    @Test fun runBunLocationDark() = rbLocation(true)
    @Test fun runBunHaunterLight() = rbHaunter(false)
    @Test fun runBunHaunterDark() = rbHaunter(true)
    @Test fun radRedRouteLight() = rrRoute(false)
    @Test fun radRedRouteDark() = rrRoute(true)
    @Test fun radRedLocationLight() = rrLocation(false)
    @Test fun radRedLocationDark() = rrLocation(true)
    @Test fun radRedPanchamLight() = rrPancham(false)
    @Test fun radRedPanchamDark() = rrPancham(true)
    @Test fun renegadeRouteLight() = rpRoute(false)
    @Test fun renegadeRouteDark() = rpRoute(true)
    @Test fun renegadeBossesLight() = rpBosses(false)
    @Test fun renegadeBossesDark() = rpBosses(true)
    @Test fun renegadeLocationLight() = rpLocation(false)
    @Test fun renegadeLocationDark() = rpLocation(true)
    @Test fun renegadeClefairyLight() = rpClefairy(false)
    @Test fun renegadeClefairyDark() = rpClefairy(true)
    @Test fun platinumRouteLight() = ptRoute(false)
    @Test fun platinumRouteDark() = ptRoute(true)
    @Test fun platinumBossesLight() = ptBosses(false)
    @Test fun platinumBossesDark() = ptBosses(true)
    @Test fun platinumLocationLight() = ptLocation(false)
    @Test fun platinumLocationDark() = ptLocation(true)
    @Test fun platinumMarshLight() = ptMarsh(false)
    @Test fun platinumMarshDark() = ptMarsh(true)
    @Test fun platinumRulesetLight() = ptRuleset(false)
    @Test fun platinumRulesetDark() = ptRuleset(true)
    @Test fun platinumEeveeLight() = ptEevee(false)
    @Test fun platinumEeveeDark() = ptEevee(true)
    @Test fun imperiumLuxrayLight() = imperiumLuxray(false)
    @Test fun imperiumLuxrayDark() = imperiumLuxray(true)
    @Test fun gen2PokemonLight() = gen2Pokemon(false)
    @Test fun gen2PokemonDark() = gen2Pokemon(true)
    @Test fun gen2CalcLight() = gen2Calc(false)
    @Test fun gen2CalcDark() = gen2Calc(true)
    @Test fun gen2SheetLight() = gen2Sheet(false)
    @Test fun gen2SheetDark() = gen2Sheet(true)
    @Test fun hackAnalysisLight() = hackAnalysis(false)
    @Test fun hackAnalysisDark() = hackAnalysis(true)
    @Test fun hackCalcLight() = hackCalc(false)
    @Test fun hackCalcDark() = hackCalc(true)
}
