package com.twentygx.tgxlocke.ui.settings

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.RulesetPreset
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import com.twentygx.tgxlocke.ui.components.ChoiceRow
import com.twentygx.tgxlocke.ui.components.GroupHeading
import com.twentygx.tgxlocke.ui.components.ToggleRow
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LockeShapes

/**
 * Every rule a run can have. Choosing a preset resets the toggles to it; changing any
 * toggle relabels the ruleset (it stays "Nuzlocke" only while it matches Nuzlocke).
 */
@Composable
fun RulesetEditor(ruleset: Ruleset, onChange: (Ruleset) -> Unit, modifier: Modifier = Modifier, offerRadarAndDualSlot: Boolean = false, offerSosAndIslandScan: Boolean = false,
    offerHideaways: Boolean = false, offerMaxRaidDens: Boolean = false, offerTeraRaids: Boolean = false) {
    fun edit(t: Ruleset.() -> Ruleset) = onChange(ruleset.edit(t))
    Column(modifier) {
        ChoiceRow(
            title = "Preset",
            options = RulesetPreset.entries,
            selected = ruleset.preset,
            label = { if (it == RulesetPreset.HARDCORE) "Hardcore" else it.label },
            onSelect = { onChange(Ruleset.forPreset(it, ruleset)) },
            detail = "Hardcore adds level caps on every boss, Set mode and no items in battle.",
        )

        GroupHeading("Encounters")
        ChoiceRow(
            "Dupes clause", DupesMode.entries, ruleset.dupes, { it.label }, { edit { copy(dupes = it) } },
            detail = "Species already in an evolution line you have are flagged or left out of the picker.",
        )
        ToggleRow("Missed encounters count as dupes", ruleset.missedCountAsDupes, { edit { copy(missedCountAsDupes = it) } })
        ToggleRow("Shiny clause", ruleset.shinyClause, { edit { copy(shinyClause = it) } }, detail = "Shinies may always be caught and never count as dupes.")
        ToggleRow("Gift Pokémon are separate encounters", ruleset.giftsSeparate, { edit { copy(giftsSeparate = it) } }, detail = "Off: a gift takes the place's one encounter.")
        ToggleRow("Static encounters are separate", ruleset.staticsSeparate, { edit { copy(staticsSeparate = it) } }, detail = "Snorlax, the legendary birds and similar.")
        ToggleRow("In-game trades count", ruleset.tradesCount, { edit { copy(tradesCount = it) } }, detail = "On: each trade gets its own slot.")
        ToggleRow("One encounter per fishing rod", ruleset.fishingPerRod, { edit { copy(fishingPerRod = it) } })
        if (offerRadarAndDualSlot) {
            ToggleRow(
                "Poké Radar and dual-slot encounters", ruleset.radarAndDualSlot, { edit { copy(radarAndDualSlot = it) } },
                detail = "On: species from the Poké Radar and from a Game Boy Advance game in the DS count as a place's encounter.",
            )
        }
        if (offerSosAndIslandScan) {
            ToggleRow(
                "SOS and Island Scan encounters", ruleset.sosAndIslandScan, { edit { copy(sosAndIslandScan = it) } },
                detail = "On: allies called in battle and the Island Scan's species of the day count as a place's encounter.",
            )
        }
        if (offerHideaways) {
            ToggleRow(
                "Grand Underground Hideaways", ruleset.hideaways, { edit { copy(hideaways = it) } },
                detail = "On: the Hideaways' Pokémon count, as the Grand Underground's encounter or one per Hideaway with one per area.",
            )
        }
        if (offerMaxRaidDens) {
            ToggleRow(
                "Max Raid dens", ruleset.maxRaidDens, { edit { copy(maxRaidDens = it) } },
                detail = "On: a Wild Area zone's raid dens count toward its encounter. Off: raids are left out.",
            )
        }
        if (offerTeraRaids) {
            ToggleRow(
                "Tera Raid Battles", ruleset.teraRaids, { edit { copy(teraRaids = it) } },
                detail = "On: Tera Raids count as an encounter, or one per star rating with one per area. Off: raids are left out.",
            )
        }
        ChoiceRow(
            "Floors and areas", SubAreaMode.entries, ruleset.subAreas, { it.label }, { edit { copy(subAreas = it) } },
            detail = "Mt. Moon floors, Safari Zone areas and the like. Override per place in Run settings.",
        )
        ToggleRow("Encounter suggestions", ruleset.encounterSuggestions, { edit { copy(encounterSuggestions = it) } }, detail = "Off for randomizers: you search for every species.")
        ToggleRow("Nickname clause", ruleset.nicknameClause, { edit { copy(nicknameClause = it) } })

        GroupHeading("Battles")
        ToggleRow("Permadeath", ruleset.permadeath, { edit { copy(permadeath = it) } }, detail = "A dead Pokémon can't be changed back.")
        ChoiceRow("Level caps", LevelCapScope.entries, ruleset.levelCaps, { it.label }, { edit { copy(levelCaps = it) } })
        ToggleRow("Hard level caps", ruleset.hardLevelCaps, { edit { copy(hardLevelCaps = it) } }, detail = "Anything over the cap is marked as breaking the rules, not just warned.")
        ToggleRow("Team size cap", ruleset.teamSizeCap, { edit { copy(teamSizeCap = it) } }, detail = "Bring no more Pokémon than the boss has.")
        ToggleRow("Set mode", ruleset.setMode, { edit { copy(setMode = it) } })
        ToggleRow("No items in battle", ruleset.noItemsInBattle, { edit { copy(noItemsInBattle = it) } })

        GroupHeading("House rules")
        OutlinedTextField(
            value = ruleset.customRules,
            onValueChange = { onChange(ruleset.copy(customRules = it.take(500))) },
            placeholder = { Text("Anything else you play by. Shown at the top of the run.") },
            shape = LockeShapes.field,
            minLines = 3,
            textStyle = MaterialTheme.typography.bodyMedium,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 8.dp),
        )
        Text(
            "Rules apply as you go: changing them later never deletes what you have logged.",
            style = MaterialTheme.typography.bodySmall,
            color = Locke.colors.inkMuted,
            modifier = Modifier.padding(horizontal = 20.dp, vertical = 4.dp),
        )
    }
}
