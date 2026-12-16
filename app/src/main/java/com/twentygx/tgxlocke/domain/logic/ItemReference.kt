package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Item
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.Run
import java.util.Locale

/** One TM, TR or HM: its move and every way to get it. */
data class MachineEntry(
    val itemId: String,
    val isHm: Boolean,
    /** 1 for TM01 and HM01; 0 for Sword and Shield's TM00 and TR00. */
    val number: Int,
    val label: String,
    val move: Move?,
    val moveId: String,
    val sources: List<ItemLocation>,
    val price: Int,
) {
    /** False for a machine FRLG never places, such as HM08 (Dive). */
    val obtainable: Boolean get() = sources.isNotEmpty()
}

enum class ItemFilter(val label: String) {
    TMS("TMs"),
    HMS("HMs"),
    ENCOUNTER_KEYS("Encounter keys"),
    KEY_ITEMS("Key items"),
    HIDDEN("Hidden items"),
}

/** One item as it turns up in one place: every way to get it there. */
data class PlacedItem(val itemId: String, val sources: List<ItemLocation>) {
    /** Unique across a tab, since the same item can be listed under several places. */
    fun key(group: ItemGroup) = "$itemId@${group.key}"
}

enum class ItemGroupKind {
    PLACE,

    /** Found by the Pickup ability, anywhere. */
    PICKUP,

    /** In the catalogue with no placement in the data. */
    UNPLACED,
}

/** The entries of one tab that can be had at one location. */
data class ItemGroup(val kind: ItemGroupKind, val locationId: String?, val title: String, val entries: List<PlacedItem>) {
    val key: String get() = locationId ?: kind.name.lowercase()
}

/** Machine item ids (`tm05`, `tr12`, `hm03`): their label prefix and list order, TMs, then TRs, then HMs. */
object Machines {
    fun prefix(itemId: String): String = when {
        itemId.startsWith("hm") -> "HM"
        itemId.startsWith("tr") -> "TR"
        else -> "TM"
    }

    fun rank(itemId: String): Int = listOf("TM", "TR", "HM").indexOf(prefix(itemId))
}

/** The items screen: TMs and HMs with where to find them, key items, hidden items. */
object ItemReference {
    /** The gate token the run stores once the player has an item. */
    fun token(itemId: String) = "item:$itemId"

    fun has(run: Run, itemId: String) = token(itemId) in run.obtained

    fun machines(data: GameData): List<MachineEntry> {
        val placements = data.itemLocations.groupBy { it.itemId }
        return data.machines.map { (item, moveId) ->
            val isHm = item.startsWith("hm")
            val number = item.filter { it.isDigit() }.toIntOrNull() ?: 0
            MachineEntry(
                itemId = item,
                isHm = isHm,
                number = number,
                label = Machines.prefix(item) + "%02d".format(number),
                move = data.move(moveId),
                moveId = moveId,
                sources = placements[item].orEmpty().sortedBy { methodRank(it.method) },
                price = data.item(item)?.price ?: 0,
            )
        }.sortedWith(compareBy({ Machines.rank(it.itemId) }, { it.number }))
    }

    fun machine(data: GameData, itemId: String): MachineEntry? = machines(data).firstOrNull { it.itemId == itemId }

    fun machineForMove(data: GameData, moveId: String): MachineEntry? = machines(data).firstOrNull { it.moveId == moveId }

    /** Item ids whose placements the run has marked as owned among [entries]. */
    fun gotCount(run: Run, entries: List<MachineEntry>) = entries.count { has(run, it.itemId) }

    /** Key items that unlock wild encounters, in the order a run meets them. */
    private val encounterKeyIds = setOf("old_rod", "good_rod", "super_rod", "silph_scope", "poke_flute", "coin_case", "tea", "tri_pass", "rainbow_pass")

    fun keyItems(data: GameData, encountersOnly: Boolean): List<Item> =
        data.items.filter { it.keyItem && (!encountersOnly || it.id in encounterKeyIds) }
            .sortedBy { it.name }

    fun hidden(data: GameData): List<ItemLocation> =
        data.itemLocations.filter { it.method == ItemMethod.HIDDEN }

    fun placementsOf(data: GameData, itemId: String): List<ItemLocation> =
        data.itemLocations.filter { it.itemId == itemId }.sortedBy { methodRank(it.method) }

    /**
     * One tab's entries under the places they can be had, places in story order. An item
     * with several sources is listed under each place; Pickup comes after every place, and
     * items the data never places come last.
     */
    fun byLocation(data: GameData, filter: ItemFilter): List<ItemGroup> {
        // The tab's item ids, in the order they are listed inside a group.
        val placements: List<ItemLocation> = if (filter == ItemFilter.HIDDEN) hidden(data) else data.itemLocations
        val ids: List<String> = when (filter) {
            ItemFilter.TMS, ItemFilter.HMS -> machines(data).filter { it.obtainable && it.isHm == (filter == ItemFilter.HMS) }.map { it.itemId }
            ItemFilter.ENCOUNTER_KEYS -> keyItems(data, encountersOnly = true).map { it.id }
            ItemFilter.KEY_ITEMS -> keyItems(data, encountersOnly = false).map { it.id }
            ItemFilter.HIDDEN -> placements.map { it.itemId }.distinct().sortedBy { data.itemName(it) }
        }
        val rank = ids.withIndex().associate { (i, id) -> id to i }
        val byPlace = placements.filter { it.itemId in rank }.groupBy { it.locationId }

        fun entries(list: List<ItemLocation>) = list.groupBy { it.itemId }
            .map { (id, sources) -> PlacedItem(id, sources.sortedBy { methodRank(it.method) }) }
            .sortedBy { rank.getValue(it.itemId) }

        val places = byPlace.keys.filterNotNull()
            .sortedBy { data.location(it)?.order ?: Int.MAX_VALUE }
            .map { ItemGroup(ItemGroupKind.PLACE, it, data.locationName(it), entries(byPlace.getValue(it))) }
        val pickup = byPlace[null]?.let { ItemGroup(ItemGroupKind.PICKUP, null, "Anywhere: Pickup", entries(it)) }
        val placed = byPlace.values.flatten().map { it.itemId }.toSet()
        val unplaced = ids.filter { it !in placed }.takeIf { it.isNotEmpty() }
            ?.let { list -> ItemGroup(ItemGroupKind.UNPLACED, null, "No known place", list.map { PlacedItem(it, emptyList()) }) }
        return places + listOfNotNull(pickup, unplaced)
    }

    fun gotIn(run: Run, group: ItemGroup) = group.entries.count { has(run, it.itemId) }

    /** Drops the places where the run already has everything. */
    fun unfinished(run: Run, groups: List<ItemGroup>) = groups.filter { gotIn(run, it) < it.entries.size }

    /**
     * The part of a location a source is in, without repeating the location's name:
     * "B2F" for Mt. Moon, "Gym" for a city's gym. Null when it is just the location.
     */
    fun areaLabel(data: GameData, source: ItemLocation): String? {
        val area = source.areaId?.let { data.areaNames[it] } ?: return null
        val place = source.locationId?.let(data::locationName) ?: return area
        // "Underground Path (Routes 5–6)" is plain "Underground Path" on its maps, and Sevii
        // maps carry their island in front ("Four Island Icefall Cave 1F").
        val name = place.substringBefore(" (")
        val rest = if (name in area) area.substringAfter(name) else area
        return rest.trim().removeSurrounding("(", ")").ifBlank { null }
    }

    /** Who hands a gift over, from hints such as "Received TM39 from Brock". */
    private fun giver(source: ItemLocation) =
        source.hint?.takeIf { source.method == ItemMethod.GIFT && " from " in it }?.substringAfterLast(" from ")

    private fun onlySaysReceived(hint: String) = hint.startsWith("Received ") || hint.startsWith("Obtained ")

    /** One source inside its location's group: "Department Store 2F, mart ¥2,000". */
    fun sourceLine(data: GameData, source: ItemLocation): String {
        val price = source.price
        val how = when (source.method) {
            ItemMethod.ITEM_BALL -> "item ball"
            ItemMethod.HIDDEN -> "hidden"
            ItemMethod.GIFT -> giver(source)?.let { "gift from $it" } ?: ("gift" + (source.hint?.takeUnless(::onlySaysReceived)?.let { ". $it" } ?: ""))
            ItemMethod.MART -> "mart" + (price?.let { " ¥%,d".format(Locale.US, it) } ?: "")
            // The prize room's name would only repeat the method.
            ItemMethod.GAME_CORNER -> return "Game Corner" + (price?.let { ", %,d coins".format(Locale.US, it) } ?: "")
            ItemMethod.PICKUP -> "found by a Pokémon with Pickup after battles"
        }
        return listOfNotNull(areaLabel(data, source), how).joinToString(", ").replaceFirstChar { it.uppercase() }
    }

    /** Short where-to-get for a list row: "Mt. Moon, item ball" with how many more ways there are. */
    fun summary(data: GameData, entry: MachineEntry): String {
        val first = entry.sources.firstOrNull() ?: return "No known source"
        val extra = entry.sources.size - 1
        val head = first.locationId?.let { data.locationName(it) } ?: "Pickup"
        val how = if (first.method == ItemMethod.PICKUP) "" else ", ${methodLabel(first.method).lowercase()}"
        return head + how + if (extra > 0) " (+$extra more)" else ""
    }

    fun methodLabel(m: ItemMethod): String = when (m) {
        ItemMethod.ITEM_BALL -> "Item ball"
        ItemMethod.HIDDEN -> "Hidden item"
        ItemMethod.GIFT -> "Gift"
        ItemMethod.MART -> "Mart"
        ItemMethod.GAME_CORNER -> "Game Corner"
        ItemMethod.PICKUP -> "Pickup"
    }

    /** Gifts and free pickups first; buying and gambling last. */
    private fun methodRank(m: ItemMethod) = when (m) {
        ItemMethod.ITEM_BALL -> 0
        ItemMethod.GIFT -> 1
        ItemMethod.HIDDEN -> 2
        ItemMethod.MART -> 3
        ItemMethod.GAME_CORNER -> 4
        ItemMethod.PICKUP -> 5
    }
}
