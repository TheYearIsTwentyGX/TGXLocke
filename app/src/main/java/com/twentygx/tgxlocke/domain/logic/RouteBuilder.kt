package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.EncounterSlot
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.domain.model.LocationKind
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.SubAreaMode

enum class SlotKind { STARTER, MAIN, ROD, GIFT, STATIC, TRADE, CUSTOM }

/**
 * One encounter the run can log: a location's main encounter, or a separate gift,
 * static, trade or rod slot when the ruleset splits those out. [key] is what a run's
 * encounters map is keyed by.
 */
data class PlannedSlot(
    val key: String,
    val kind: SlotKind,
    /** Shown beside extra slots ("Old Rod", "Gift"); null for a place's main encounter. */
    val label: String?,
    val candidates: List<EncounterSlot>,
)

sealed interface RouteEntry {
    val id: String

    data class Place(
        override val id: String,
        val name: String,
        val kind: LocationKind,
        /** Game locations folded into this entry: one, or a whole sub-area group. */
        val locationIds: List<String>,
        val isCustom: Boolean,
        val slots: List<PlannedSlot>,
        val requirements: List<Requirement>,
        /** Set when this entry is part of a sub-area group (merged or not). */
        val subAreaGroupId: String? = null,
    ) : RouteEntry

    data class BossStop(val boss: Boss) : RouteEntry {
        override val id: String get() = "boss:${boss.id}"
    }
}

/**
 * Turns static game data plus a run's rules and edits into the run's route line:
 * locations in progression order with their encounter slots, boss stops after the
 * location they sit in, custom locations inserted, hidden ones dropped.
 */
object RouteBuilder {
    const val STARTER_KEY = "starter"

    fun build(run: Run, data: GameData): List<RouteEntry> {
        val bossesByLocation = data.bosses.groupBy { it.locationId }
            .mapValues { (_, list) -> list.sortedBy { it.order } }
        val customById = run.customLocations.associateBy { it.id }
        val result = mutableListOf<RouteEntry>()
        val emittedGroups = mutableSetOf<String>()

        for (id in orderedIds(run, data)) {
            val custom = customById[id]
            if (custom != null) {
                result += RouteEntry.Place(
                    id = custom.id,
                    name = custom.name,
                    kind = LocationKind.SPECIAL,
                    locationIds = listOf(custom.id),
                    isCustom = true,
                    slots = listOf(PlannedSlot(custom.id, SlotKind.CUSTOM, null, emptyList())),
                    requirements = emptyList(),
                )
                continue
            }
            val location = data.location(id) ?: continue
            if (id !in run.hiddenLocationIds) {
                val group = location.subAreaGroup
                if (group != null && run.subAreaMode(group.id) == SubAreaMode.ONE_ENCOUNTER) {
                    if (emittedGroups.add(group.id)) {
                        val members = data.locations.filter {
                            it.subAreaGroup?.id == group.id && it.id !in run.hiddenLocationIds
                        }
                        place(
                            placeId = "group:${group.id}",
                            name = group.name,
                            members = members,
                            run = run,
                            data = data,
                            groupId = group.id,
                        )?.let { result += it }
                    }
                } else {
                    place(location.id, displayName(location, run), listOf(location), run, data, group?.id)
                        ?.let { result += it }
                }
            }
            bossesByLocation[id]?.forEach { result += RouteEntry.BossStop(it) }
        }
        return result
    }

    fun displayName(location: Location, run: Run): String = run.renamedLocations[location.id] ?: location.name

    /** Game location ids in order, with the run's custom locations spliced in after their anchors. */
    internal fun orderedIds(run: Run, data: GameData): List<String> {
        val ids = data.locations.map { it.id }.toMutableList()
        val pending = run.customLocations.toMutableList()
        var progress = true
        while (pending.isNotEmpty() && progress) {
            progress = false
            val iterator = pending.iterator()
            while (iterator.hasNext()) {
                val custom = iterator.next()
                val anchor = custom.afterLocationId
                val at = if (anchor == null) 0 else ids.indexOf(anchor).let { if (it < 0) -1 else it + 1 }
                if (at >= 0) {
                    ids.add(at, custom.id)
                    iterator.remove()
                    progress = true
                }
            }
        }
        // Anything whose anchor is gone goes to the end rather than vanishing.
        ids += pending.map { it.id }
        return ids
    }

    private fun place(
        placeId: String,
        name: String,
        members: List<Location>,
        run: Run,
        data: GameData,
        groupId: String?,
    ): RouteEntry.Place? {
        if (members.isEmpty()) return null
        val hasStarter = members.any { it.id == data.starterLocationId }
        val slots = planSlots(placeId, members.flatMap { it.encounters }, run.ruleset, hasStarter, data)
        if (slots.isEmpty()) return null
        return RouteEntry.Place(
            id = placeId,
            name = name,
            kind = members.first().kind,
            locationIds = members.map { it.id },
            isCustom = false,
            slots = slots,
            requirements = members.flatMap { it.requirements }.distinctBy { it.id },
            subAreaGroupId = groupId,
        )
    }

    /** Splits one place's encounter table into slots according to the ruleset. */
    fun planSlots(
        placeId: String,
        encounters: List<EncounterSlot>,
        ruleset: Ruleset,
        hasStarter: Boolean,
        data: GameData,
    ): List<PlannedSlot> {
        val main = mutableListOf<EncounterSlot>()
        val rods = linkedMapOf<EncounterMethod, MutableList<EncounterSlot>>()
        val gifts = linkedMapOf<String, MutableList<EncounterSlot>>()
        val statics = linkedMapOf<String, MutableList<EncounterSlot>>()
        val trades = linkedMapOf<String, MutableList<EncounterSlot>>()

        for (slot in encounters) {
            val group = slot.choiceGroup ?: slot.speciesId.toString()
            when {
                slot.method == EncounterMethod.GIFT ->
                    if (ruleset.giftsSeparate) gifts.getOrPut(group) { mutableListOf() } += slot else main += slot
                slot.method == EncounterMethod.STATIC ->
                    if (ruleset.staticsSeparate) statics.getOrPut(group) { mutableListOf() } += slot else main += slot
                slot.method == EncounterMethod.TRADE ->
                    if (ruleset.tradesCount) trades.getOrPut(group) { mutableListOf() } += slot
                slot.method.isRod && ruleset.fishingPerRod ->
                    rods.getOrPut(slot.method) { mutableListOf() } += slot
                else -> main += slot
            }
        }

        val slots = mutableListOf<PlannedSlot>()
        if (hasStarter) {
            slots += PlannedSlot(
                key = STARTER_KEY,
                kind = SlotKind.STARTER,
                label = "Starter",
                candidates = data.starters.map { EncounterSlot(it.speciesId, EncounterMethod.GIFT, minLevel = 5) },
            )
        }
        if (main.isNotEmpty()) slots += PlannedSlot(placeId, SlotKind.MAIN, null, main)
        listOf(EncounterMethod.OLD_ROD, EncounterMethod.GOOD_ROD, EncounterMethod.SUPER_ROD).forEach { rod ->
            rods[rod]?.let { slots += PlannedSlot("$placeId#${rod.name.lowercase()}", SlotKind.ROD, rod.label, it) }
        }
        gifts.forEach { (group, list) -> slots += PlannedSlot("$placeId#gift-$group", SlotKind.GIFT, "Gift", list) }
        statics.forEach { (group, list) -> slots += PlannedSlot("$placeId#static-$group", SlotKind.STATIC, "Static", list) }
        trades.forEach { (group, list) -> slots += PlannedSlot("$placeId#trade-$group", SlotKind.TRADE, "Trade", list) }
        return slots
    }

    /** Every slot key on the route mapped to the place it belongs to. */
    fun placesBySlotKey(entries: List<RouteEntry>): Map<String, RouteEntry.Place> =
        entries.filterIsInstance<RouteEntry.Place>()
            .flatMap { place -> place.slots.map { it.key to place } }
            .toMap()
}
