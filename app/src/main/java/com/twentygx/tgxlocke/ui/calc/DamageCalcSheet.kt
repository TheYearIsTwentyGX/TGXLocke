package com.twentygx.tgxlocke.ui.calc

import com.twentygx.tgxlocke.domain.model.Stat
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.logic.BossPrepLogic
import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.Member
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.logic.TeamAnalysis
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.Natures
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.ui.RunState
import com.twentygx.tgxlocke.ui.components.DexToken
import com.twentygx.tgxlocke.ui.components.FilterPill
import com.twentygx.tgxlocke.ui.components.PillSegments
import com.twentygx.tgxlocke.ui.components.TypeChip
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/** Who can stand on either side of the calculator, and how to find them again by key. */
private class Fighter(val key: String, val species: Species, val label: String, val yours: Boolean, val member: Member?, val boss: BossPokemon?, val moves: List<Move>)

/** What to open the calculator on. Keys are `m:<slot key>` for your Pokémon and `b:<index>` for the boss's. */
data class CalcStart(val attacker: String?, val defender: String?, val moveId: String?)

private fun fighters(s: RunState, boss: Boss?): List<Fighter> {
    val mine = TeamAnalysis.members(s.run, s.data, includeBox = true).map {
        Fighter("m:${it.slotKey}", it.species, it.name, true, it, null, it.moves)
    }
    val theirs = boss?.teamFor(s.run)?.party.orEmpty().mapIndexedNotNull { i, mon ->
        val species = s.data.species(mon.speciesId) ?: return@mapIndexedNotNull null
        Fighter("b:$i", species, "${species.name} (boss)", false, null, mon, mon.moveIds.mapNotNull(s.data::move))
    }
    return mine + theirs
}

private fun Fighter.combatant(fallbackLevel: Int, mechanics: Mechanics): Combatant =
    if (member != null) BossPrepLogic.memberCombatant(member, fallbackLevel, mechanics) else BossPrepLogic.bossCombatant(boss!!, species, mechanics)

/**
 * Damage calculator over your Pokémon and a boss's, under the game's own rules ([Mechanics]:
 * formula, split, abilities and natures). It estimates: IVs and EVs (DVs and stat exp before
 * Gen 3) are inputs, not read from the game, and items, weather, screens and stat stages are not modelled.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DamageCalcSheet(state: RunState, boss: Boss?, start: CalcStart, onDismiss: () -> Unit) {
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = Locke.colors.surface,
        shape = LockeShapes.sheet,
    ) { DamageCalcPanel(state, boss, start) }
}

/** The calculator itself, without its sheet. */
@Composable
fun DamageCalcPanel(state: RunState, boss: Boss?, start: CalcStart) {
    val c = Locke.colors
    val all = remember(state.run, state.data, boss) { fighters(state, boss) }
    val defaultAttacker = start.attacker ?: all.firstOrNull { it.yours }?.key
    val defaultDefender = start.defender ?: all.firstOrNull { !it.yours }?.key ?: all.lastOrNull()?.key

    var attackerKey by rememberSaveable { mutableStateOf(defaultAttacker) }
    var defenderKey by rememberSaveable { mutableStateOf(defaultDefender) }
    var moveId by rememberSaveable { mutableStateOf(start.moveId) }
    var crit by rememberSaveable { mutableStateOf(false) }
    var burned by rememberSaveable { mutableStateOf(false) }
    var tera by rememberSaveable { mutableStateOf(false) }
    var search by rememberSaveable { mutableStateOf("") }

    val attacker = all.firstOrNull { it.key == attackerKey }
    val defender = all.firstOrNull { it.key == defenderKey }
    val fallback = boss?.levelCap(state.run) ?: 50

    run {
        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).navigationBarsPadding(),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text("Damage calculator", style = MaterialTheme.typography.headlineSmall)
            if (all.size < 2 || attacker == null || defender == null) {
                Text(
                    "Add a Pokémon to your team, or open this from a boss, to compare.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = c.inkMuted,
                    modifier = Modifier.padding(bottom = 24.dp),
                )
                return@Column
            }

            // Both sides' inputs are remembered per Pokémon chosen, so switching resets them to that Pokémon's own.
            val mechanics = state.data.game.mechanics
            val attackerSide = sideState(attacker, fallback, mechanics)
            val defenderSide = sideState(defender, fallback, mechanics)

            val move = moveId?.let(state.data::move)
            // The boss's Pokémon with a Tera Type, on either side: the calculator can Terastallize it.
            val teraFighter = listOf(attacker, defender).firstOrNull { mechanics.terastal && it.boss?.teraType != null }
            fun Combatant.withTera(f: Fighter) = if (tera && f === teraFighter) copy(teraType = f.boss?.teraType) else this
            val outcome = move?.let {
                DamageCalc.calculate(
                    DamageInput(
                        attacker = attackerSide.combatant(attacker, mechanics).withTera(attacker),
                        defender = defenderSide.combatant(defender, mechanics).withTera(defender),
                        move = it,
                        badges = BossPrepLogic.badgesOf(state.run, state.data),
                        critical = crit,
                        burned = burned,
                        powerOverride = attackerSide.power.toIntOrNull()?.takeIf { p -> p > 0 },
                    ),
                    state.data,
                )
            }
            Result(outcome, move, mechanics)

            Picker("Attacker", all, attackerKey) { attackerKey = it.key; moveId = null }
            val moves = attacker.moves.filter { it.category != MoveCategory.STATUS && (it.power ?: 0) > 0 }
            MovePicker(moves, moveId, search, state, onSearch = { search = it }, onPick = { moveId = it })
            if (move != null && (move.power ?: 0) == 1) {
                OutlinedTextField(
                    attackerSide.power,
                    { attackerSide.power = it.filter(Char::isDigit).take(3) },
                    label = { Text("Base power") },
                    supportingText = { Text("${move.name}'s power varies. Enter what it would be.") },
                    singleLine = true,
                    shape = LockeShapes.field,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            SideInputs(attackerSide, attacker, "Attacker's", offense = true, move = move, mechanics = mechanics)

            Picker("Defender", all, defenderKey) { defenderKey = it.key }
            SideInputs(defenderSide, defender, "Defender's", offense = false, move = move, mechanics = mechanics)

            Text("Conditions", style = MaterialTheme.typography.titleMedium, color = c.leaf)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterPill("Critical hit", crit, onClick = { crit = !crit })
                FilterPill("Attacker burned", burned, onClick = { burned = !burned })
            }
            if (teraFighter != null) {
                FilterPill(
                    "${teraFighter.species.name} Terastallized (${teraFighter.boss?.teraType?.label})",
                    tera,
                    onClick = { tera = !tera },
                )
            }
            Text(
                "An estimate: ${mechanics.ivLabel} and ${mechanics.evLabel} are what you set above, your badge boosts are applied, and items, weather, screens and stat changes are not.",
                style = MaterialTheme.typography.bodySmall,
                color = c.inkMuted,
                modifier = Modifier.padding(bottom = 24.dp),
            )
        }
    }
}

/** The editable inputs of one side: level, nature, IV and EV (and a power override for the attacker). */
private class Side(level: String, nature: String?, iv: Int, ev: Int) {
    var level by mutableStateOf(level)
    var nature by mutableStateOf(nature)
    var iv by mutableStateOf(iv)
    var ev by mutableStateOf(ev)
    var power by mutableStateOf("")

    fun combatant(f: Fighter, mechanics: Mechanics): Combatant {
        val base = f.combatant(level.toIntOrNull() ?: 1, mechanics)
        return base.copy(
            level = (level.toIntOrNull() ?: base.level).coerceIn(1, 100),
            spread = Spread(iv, ev),
            nature = Natures.byName(nature).takeIf { mechanics.natures },
        )
    }
}

@Composable
private fun sideState(f: Fighter, fallback: Int, mechanics: Mechanics): Side = remember(f.key) {
    val base = f.combatant(fallback, mechanics)
    Side(base.level.toString(), base.nature?.name, base.spread.iv, base.spread.ev)
}

@Composable
private fun Result(outcome: DamageOutcome?, move: Move?, mechanics: Mechanics) {
    val c = Locke.colors
    Column(
        Modifier.fillMaxWidth().clip(LockeShapes.slot).background(c.surfaceRaised).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        when (outcome) {
            null -> Text("Pick a move to see the damage.", style = MaterialTheme.typography.bodyLarge, color = c.inkMuted)
            is DamageOutcome.Blocked -> Text(outcome.why.text, style = MaterialTheme.typography.bodyLarge, color = c.inkMuted)
            is DamageOutcome.Calculated -> {
                Row(verticalAlignment = Alignment.Bottom) {
                    Text("${outcome.min}–${outcome.max}", style = MaterialTheme.typography.displayMedium)
                    Text("damage", style = MaterialTheme.typography.labelLarge, color = c.inkMuted, modifier = Modifier.padding(start = 10.dp, bottom = 8.dp))
                }
                Text(
                    "${DamageCalc.formatPercent(outcome.minPercent)} to ${DamageCalc.formatPercent(outcome.maxPercent)} of ${outcome.defenderHp} HP",
                    style = MaterialTheme.typography.titleMedium,
                )
                Text(DamageCalc.koSummary(outcome), style = MaterialTheme.typography.titleMedium, color = if (outcome.hitsToKo == 1) c.berry else c.leaf)
                val facts = buildList {
                    add(if (outcome.physical) "Physical" else "Special")
                    add("${outcome.power} power")
                    if (outcome.stabMultiplier == 2.0) add("Tera STAB ×2") else if (outcome.stab) add("STAB ×1.5")
                    add(
                        when (outcome.effectiveness) {
                            0.0 -> "No effect"
                            0.25 -> "Resisted ×¼"
                            0.5 -> "Resisted ×½"
                            2.0 -> "Super effective ×2"
                            4.0 -> "Super effective ×4"
                            else -> "Neutral"
                        },
                    )
                    if (outcome.critical) add("Critical")
                    if (outcome.burned) add("Burned")
                    addAll(outcome.badgeNotes)
                }
                Text(facts.joinToString(", "), style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
                Text(
                    "Attack ${outcome.attackStat} against ${outcome.defenseStat} ${mechanics.statLabel(if (outcome.physical) Stat.DEF else Stat.SPD)}. " +
                        splitLine(move, outcome.physical, mechanics),
                    style = MaterialTheme.typography.bodySmall,
                    color = c.inkMuted,
                )
            }
        }
    }
}

@Composable
private fun Picker(title: String, all: List<Fighter>, selected: String?, onPick: (Fighter) -> Unit) {
    val c = Locke.colors
    Text(title, style = MaterialTheme.typography.titleMedium, color = c.leaf)
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        all.forEach { f ->
            val on = f.key == selected
            Row(
                Modifier
                    .clip(LockeShapes.chip)
                    .background(if (on) c.lineStrong else c.surfaceRaised)
                    .clickable { onPick(f) }
                    .padding(start = 6.dp, end = 12.dp, top = 6.dp, bottom = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                DexToken(f.species, size = 26.dp)
                Text(f.label, style = MaterialTheme.typography.labelLarge, color = if (on) c.ground else c.ink, maxLines = 1)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun MovePicker(moves: List<Move>, selected: String?, search: String, state: RunState, onSearch: (String) -> Unit, onPick: (String) -> Unit) {
    val c = Locke.colors
    Text("Move", style = MaterialTheme.typography.titleMedium, color = c.leaf)
    if (moves.isNotEmpty()) {
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            moves.forEach { m -> FilterPill("${m.name} · ${m.power}", selected == m.id, onClick = { onPick(m.id) }) }
        }
    } else {
        Text("No damaging moves logged for this Pokémon. Search for one.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
    }
    OutlinedTextField(
        search,
        onSearch,
        label = { Text("Any other move") },
        singleLine = true,
        shape = LockeShapes.field,
        modifier = Modifier.fillMaxWidth(),
    )
    if (search.isNotBlank()) {
        val hits = state.data.moves.filter { it.category != MoveCategory.STATUS && it.name.contains(search.trim(), ignoreCase = true) }.take(8)
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            hits.forEach { m -> FilterPill("${m.name} · ${m.power ?: "—"}", selected == m.id, onClick = { onPick(m.id); onSearch("") }) }
        }
        if (hits.isEmpty()) Text("No damaging move by that name.", style = MaterialTheme.typography.bodySmall, color = c.inkMuted)
    }
}

/** Why the move hit the side it did: by its type up to Gen 3, its own category from Gen 4. */
private fun splitLine(move: Move?, physical: Boolean, mechanics: Mechanics): String {
    val side = if (physical) "physical" else "special"
    val name = move?.name.orEmpty()
    return when (mechanics.categorySplit) {
        CategorySplit.BY_TYPE -> "$name is ${move?.type?.label.orEmpty()}, so it is $side in Gen ${mechanics.generation}."
        CategorySplit.PER_MOVE -> "$name is a $side move."
    }
}

/** IV (or DV) presets: none, middling, perfect. */
private fun ivChoices(m: Mechanics) = if (m.statModel.usesDvs) listOf(0, 8, 15) else listOf(0, 15, 31)

/** EV (or stat exp) presets: none, some training, full training (252 is all that counts at Lv 100). */
private fun evChoices(m: Mechanics) = if (m.statModel.usesDvs) listOf(0, 25600, 65535) else listOf(0, 100, 252)

@Composable
private fun SideInputs(side: Side, f: Fighter, owner: String, offense: Boolean, move: Move?, mechanics: Mechanics) {
    val c = Locke.colors
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedTextField(
                side.level,
                { side.level = it.filter(Char::isDigit).take(3) },
                label = { Text("Level") },
                singleLine = true,
                shape = LockeShapes.field,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                modifier = Modifier.width(96.dp),
            )
            if (mechanics.natures) NatureButton(side, Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) { f.species.types.forEach { TypeChip(it) } }
        val statName = when {
            move == null -> "stat"
            offense -> mechanics.statShort(if (mechanics.isPhysical(move)) Stat.ATK else Stat.SPA)
            else -> mechanics.statShort(if (mechanics.isPhysical(move)) Stat.DEF else Stat.SPD)
        }
        Text("$owner ${mechanics.ivLabel}", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
        PillSegments(ivChoices(mechanics), side.iv, { "$it" }, { side.iv = it }, Modifier.fillMaxWidth())
        Text("$owner $statName ${mechanics.evLabel}" + if (!offense) " and HP" else "", style = MaterialTheme.typography.labelLarge, color = c.inkMuted)
        PillSegments(evChoices(mechanics), side.ev, { "$it" }, { side.ev = it }, Modifier.fillMaxWidth())
    }
}

@Composable
private fun NatureButton(side: Side, modifier: Modifier = Modifier) {
    val c = Locke.colors
    var open by remember { mutableStateOf(false) }
    Box(modifier) {
        Column(
            Modifier
                .fillMaxWidth()
                .heightIn(min = 56.dp)
                .clip(LockeShapes.field)
                .border(1.dp, c.line, LockeShapes.field)
                .clickable { open = true }
                .padding(horizontal = 12.dp, vertical = 6.dp),
            verticalArrangement = Arrangement.Center,
        ) {
            Text("Nature", style = MaterialTheme.typography.labelSmall, color = c.inkMuted)
            Text(Natures.byName(side.nature)?.let { natureText(it) } ?: "Neutral", style = MaterialTheme.typography.bodyMedium)
        }
        DropdownMenu(open, { open = false }) {
            DropdownMenuItem(text = { Text("Neutral") }, onClick = { side.nature = null; open = false })
            Natures.all.forEach { n ->
                DropdownMenuItem(text = { Text(natureText(n)) }, onClick = { side.nature = n.name; open = false })
            }
        }
    }
}

private fun natureText(n: com.twentygx.tgxlocke.domain.model.Nature) =
    if (n.neutral) n.name else "${n.name} (${n.effect})"
