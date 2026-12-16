package com.twentygx.tgxlocke.domain.model

import kotlinx.serialization.Serializable

@Serializable
enum class DupesMode(val label: String) {
    /** No dupes clause: every species is fair game. */
    OFF("Off"),
    /** Dupes stay in the picker but are flagged. */
    HIGHLIGHT("Highlight"),
    /** Dupes are left out of the picker. */
    HIDE("Hide"),
}

@Serializable
enum class LevelCapScope(val label: String) {
    OFF("Off"),
    GYMS("Gyms"),
    GYMS_AND_RIVAL("Gyms and rival"),
    EVERYTHING("Every boss"),
    ;

    fun includes(group: BossGroup): Boolean = when (this) {
        OFF -> false
        GYMS -> group == BossGroup.GYM_LEADER || group == BossGroup.ELITE_FOUR || group == BossGroup.CHAMPION
        GYMS_AND_RIVAL -> GYMS.includes(group) || group == BossGroup.RIVAL
        EVERYTHING -> true
    }
}

@Serializable
enum class SubAreaMode(val label: String) {
    /** Every floor or area of a group (Mt. Moon, Safari Zone) shares one encounter. */
    ONE_ENCOUNTER("One encounter"),
    /** Each floor or area is its own encounter. */
    PER_AREA("One per area"),
}

@Serializable
enum class RulesetPreset(val label: String) { NUZLOCKE("Nuzlocke"), HARDCORE("Hardcore Nuzlocke"), CUSTOM("Custom") }

/**
 * The toggles that shape a run. Every field drives behaviour somewhere in
 * `domain.logic`; [customRules] is the one free-text exception, shown on the run.
 */
@Serializable
data class Ruleset(
    val preset: RulesetPreset = RulesetPreset.NUZLOCKE,
    // Encounters
    val dupes: DupesMode = DupesMode.HIGHLIGHT,
    val missedCountAsDupes: Boolean = false,
    val shinyClause: Boolean = true,
    val giftsSeparate: Boolean = false,
    val staticsSeparate: Boolean = false,
    val tradesCount: Boolean = false,
    val fishingPerRod: Boolean = false,
    /** Count Poké Radar and dual-slot (GBA cartridge) tables as encounters. Off: those tables are left out. */
    val radarAndDualSlot: Boolean = false,
    /** Count Pokémon that join by calling for help (SOS) and the Island Scan's daily species. Off: those tables are left out. */
    val sosAndIslandScan: Boolean = false,
    /** Count the Pokémon of the Grand Underground's Hideaways. Off: their tables are left out, and the place with them. */
    val hideaways: Boolean = false,
    /** Count Max Raid Battle dens (Sword and Shield) as a place's encounter. Off: the raid tables are left out. */
    val maxRaidDens: Boolean = false,
    /** Count Tera Raid Battles (Scarlet and Violet) as encounters. Off: the raid tables are left out, and the place with them. */
    val teraRaids: Boolean = false,
    val subAreas: SubAreaMode = SubAreaMode.ONE_ENCOUNTER,
    val encounterSuggestions: Boolean = true,
    val nicknameClause: Boolean = true,
    // Battles
    val permadeath: Boolean = true,
    val levelCaps: LevelCapScope = LevelCapScope.OFF,
    /** Hard caps flag anything over the cap as breaking the rules; soft caps only warn. */
    val hardLevelCaps: Boolean = false,
    val teamSizeCap: Boolean = false,
    val setMode: Boolean = false,
    val noItemsInBattle: Boolean = false,
    val customRules: String = "",
) {
    companion object {
        val Nuzlocke = Ruleset()

        val Hardcore = Ruleset(
            preset = RulesetPreset.HARDCORE,
            dupes = DupesMode.HIDE,
            levelCaps = LevelCapScope.EVERYTHING,
            hardLevelCaps = true,
            setMode = true,
            noItemsInBattle = true,
        )

        fun forPreset(preset: RulesetPreset, current: Ruleset = Nuzlocke): Ruleset = when (preset) {
            RulesetPreset.NUZLOCKE -> Nuzlocke.copy(customRules = current.customRules)
            RulesetPreset.HARDCORE -> Hardcore.copy(customRules = current.customRules)
            RulesetPreset.CUSTOM -> current.copy(preset = RulesetPreset.CUSTOM)
        }
    }

    /**
     * Applies an edit and works out the preset label again: a ruleset that equals a
     * preset (ignoring the free text) is called by that preset's name, anything else is Custom.
     */
    fun edit(transform: Ruleset.() -> Ruleset): Ruleset {
        val edited = transform()
        val bare = edited.copy(customRules = "", preset = RulesetPreset.CUSTOM)
        val preset = when (bare) {
            Nuzlocke.copy(preset = RulesetPreset.CUSTOM) -> RulesetPreset.NUZLOCKE
            Hardcore.copy(preset = RulesetPreset.CUSTOM) -> RulesetPreset.HARDCORE
            else -> RulesetPreset.CUSTOM
        }
        return edited.copy(preset = preset)
    }
}
