package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Area
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterTable
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.domain.model.LocationKind
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SpecialEncounter
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.SubAreaMode
import com.twentygx.tgxlocke.domain.model.WildEncounter

enum class SlotKind { STARTER, MAIN, ROD, SPECIAL, CUSTOM }

/** One way a species can turn up in a slot: a wild table entry or a special encounter. */
data class EncounterOption(
    val speciesId: String,
    val method: EncounterMethod? = null,
    val special: SpecialEncounter? = null,
    val rate: Int? = null,
    val minLevel: Int? = null,
    val maxLevel: Int? = minLevel,
    val requires: List<Requirement> = emptyList(),
    /** A wild option's table conditions (`time:night`); empty for the default table. */
    val conditions: List<String> = emptyList(),
) {
    val label: String get() = table?.label ?: special?.type?.label.orEmpty()

    /** The wild table this option's rate is a share of; null for specials. */
    val table: EncounterTable? get() = method?.let { EncounterTable(it, conditions) }

    companion object {
        fun wild(w: WildEncounter) = EncounterOption(w.speciesId, w.method, null, w.rate, w.minLevel, w.maxLevel, w.requires, w.conditions)
        fun special(s: SpecialEncounter, speciesId: String): EncounterOption {
            val p = s.pool.firstOrNull { it.speciesId == speciesId }
            return EncounterOption(speciesId, null, s, p?.rate, p?.minLevel ?: s.level, p?.maxLevel ?: s.level, s.requires)
        }
    }
}

/**
 * One encounter the run can log: a place's first encounter, a rod's, or a special
 * (gift, static, trade…) when the ruleset makes it its own. [key] keys the run's
 * encounters map.
 */
data class PlannedSlot(
    val key: String,
    val kind: SlotKind,
    /** Shown beside extra slots ("Old Rod", "Gift"); null for a place's main encounter. */
    val label: String?,
    val candidates: List<EncounterOption>,
)

sealed interface RouteEntry {
    val id: String

    data class Place(
        /** Location id, area id (one-per-area mode) or custom place id. */
        override val id: String,
        val name: String,
        val kind: LocationKind,
        /** The game location this place belongs to; null for custom places. */
        val locationId: String?,
        val areaIds: List<String>,
        val isCustom: Boolean,
        val slots: List<PlannedSlot>,
        val requires: List<Requirement>,
        /** True when the location has several encounter areas (Mt. Moon floors). */
        val hasSubAreas: Boolean = false,
    ) : RouteEntry

    data class BossStop(val boss: Boss) : RouteEntry {
        override val id: String get() = "boss:${boss.id}"
    }
}

/**
 * Turns static game data plus a run's rules and edits into the run's route line: the
 * game's timeline (locations and bosses interleaved by `order`), each location split
 * into encounter slots, custom places spliced in, hidden ones dropped.
 */
object RouteBuilder {
    const val STARTER_KEY = "starter"

    fun specialKey(s: SpecialEncounter): String = "special:${s.choiceGroup ?: s.id}"

    fun build(run: Run, data: GameData): List<RouteEntry> {
        val customById = run.customLocations.associateBy { it.id }
        val bossById = data.bosses.associateBy { it.id }
        val specialsByLocation = data.specials
            .filter { it.locationId != null && !it.uncatchable && !it.eventOnly && it.type != SpecialType.ROAMER }
            .groupBy { it.locationId!! }
        val result = mutableListOf<RouteEntry>()

        for (id in orderedIds(run, data)) {
            val custom = customById[id]
            when {
                custom != null -> result += RouteEntry.Place(
                    id = custom.id,
                    name = custom.name,
                    kind = LocationKind.OTHER,
                    locationId = null,
                    areaIds = emptyList(),
                    isCustom = true,
                    slots = listOf(PlannedSlot(custom.id, SlotKind.CUSTOM, null, emptyList())),
                    requires = emptyList(),
                )
                id.startsWith(BOSS_PREFIX) -> bossById[id.removePrefix(BOSS_PREFIX)]?.let { result += RouteEntry.BossStop(it) }
                else -> data.location(id)?.takeIf { it.id !in run.hiddenLocationIds }?.let { loc ->
                    result += places(loc, specialsByLocation[loc.id].orEmpty(), run, data)
                }
            }
        }
        return result
    }

    private const val BOSS_PREFIX = "boss:"

    /**
     * The timeline as ids (locations bare, bosses as `boss:<id>`), with the run's custom
     * places spliced in after their anchors. A custom place whose anchor is gone goes last.
     */
    internal fun orderedIds(run: Run, data: GameData): List<String> {
        val timeline = (data.locations.map { Triple(it.order, 0, it.id) } + data.bosses.map { Triple(it.order, 1, BOSS_PREFIX + it.id) })
            .sortedWith(compareBy({ it.first }, { it.second }))
            .map { it.third }
        val ids = timeline.toMutableList()
        val pending = run.customLocations.toMutableList()
        var progress = true
        while (pending.isNotEmpty() && progress) {
            progress = false
            val iterator = pending.iterator()
            while (iterator.hasNext()) {
                val custom = iterator.next()
                // An anchor may be an area (one-per-area mode); it then anchors on its location.
                val anchor = custom.afterLocationId?.let { a ->
                    if (a in ids) a else data.locations.firstOrNull { l -> l.areas.any { it.id == a } }?.id
                }
                val at = when {
                    custom.afterLocationId == null -> 0
                    anchor == null -> -1
                    else -> ids.indexOf(anchor).let { if (it < 0) -1 else it + 1 }
                }
                if (at >= 0) {
                    ids.add(at, custom.id)
                    iterator.remove()
                    progress = true
                }
            }
        }
        return ids + pending.map { it.id }
    }

    private fun places(loc: Location, specials: List<SpecialEncounter>, run: Run, data: GameData): List<RouteEntry.Place> {
        val areas = loc.areas.filter { it.id !in run.hiddenLocationIds }
        val perArea = loc.hasSubAreas && run.subAreaMode(loc.id) == SubAreaMode.PER_AREA
        if (!perArea) {
            val slots = planSlots(loc.id, areas.flatMap { WildTables.of(it, run.ruleset) }, specials, run.ruleset)
            return listOfNotNull(
                place(loc.id, run.renamedLocations[loc.id] ?: loc.name, loc, areas, slots),
            )
        }
        // One place per floor/area. Specials found outside the wild areas (a house, a
        // Pokémon Center) ride with the location's first area.
        val areaIds = areas.map { it.id }.toSet()
        return areas.mapIndexedNotNull { i, area ->
            val own = specials.filter { it.areaId == area.id || (i == 0 && it.areaId !in areaIds) }
            val slots = planSlots(area.id, WildTables.of(area, run.ruleset), own, run.ruleset)
            place(area.id, run.renamedLocations[area.id] ?: area.name, loc, listOf(area), slots)
        }
    }

    private fun place(id: String, name: String, loc: Location, areas: List<Area>, slots: List<PlannedSlot>): RouteEntry.Place? {
        if (slots.isEmpty()) return null
        return RouteEntry.Place(
            id = id,
            name = name,
            kind = loc.kind,
            locationId = loc.id,
            areaIds = areas.map { it.id },
            isCustom = false,
            slots = slots,
            requires = loc.requires,
            hasSubAreas = loc.hasSubAreas,
        )
    }

    /** Splits one place's wild tables and specials into slots according to the ruleset. */
    fun planSlots(
        placeId: String,
        wild: List<WildEncounter>,
        specials: List<SpecialEncounter>,
        ruleset: Ruleset,
    ): List<PlannedSlot> {
        val slots = mutableListOf<PlannedSlot>()
        val main = mutableListOf<EncounterOption>()
        val rods = linkedMapOf<EncounterMethod, MutableList<EncounterOption>>()
        val separate = linkedMapOf<String, Pair<String, MutableList<EncounterOption>>>()

        for (w in wild) {
            if (w.method.isRod && ruleset.fishingPerRod) rods.getOrPut(w.method) { mutableListOf() } += EncounterOption.wild(w)
            else main += EncounterOption.wild(w)
        }
        for (s in specials) {
            val options = s.speciesOptions.map { EncounterOption.special(s, it) }
            when {
                s.type == SpecialType.STARTER ->
                    slots += PlannedSlot(STARTER_KEY, SlotKind.STARTER, s.type.label, options)
                s.type == SpecialType.TRADE && !ruleset.tradesCount -> Unit
                // The contest is a catch of its own, whatever the gift and static rules say.
                s.type == SpecialType.BUG_CONTEST ||
                    s.type == SpecialType.TRADE ||
                    (s.type.isGiftLike && ruleset.giftsSeparate) ||
                    (s.type == SpecialType.STATIC && ruleset.staticsSeparate) ->
                    separate.getOrPut(specialKey(s)) { s.type.label to mutableListOf() }.second += options
                else -> main += options
            }
        }
        if (main.isNotEmpty()) slots += PlannedSlot(placeId, SlotKind.MAIN, null, main)
        rods.keys.sortedBy { it.sortOrder }.forEach { rod ->
            slots += PlannedSlot("$placeId#${rod.id}", SlotKind.ROD, rod.label, rods.getValue(rod))
        }
        separate.forEach { (key, value) -> slots += PlannedSlot(key, SlotKind.SPECIAL, value.first, value.second) }
        return slots
    }

    /** Every slot key on the route mapped to the place it belongs to. */
    fun placesBySlotKey(entries: List<RouteEntry>): Map<String, RouteEntry.Place> =
        entries.filterIsInstance<RouteEntry.Place>()
            .flatMap { place -> place.slots.map { it.key to place } }
            .toMap()
}
