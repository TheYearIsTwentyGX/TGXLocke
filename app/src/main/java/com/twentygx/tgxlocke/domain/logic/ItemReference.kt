package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Item
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.Run

/** One TM or HM: its move and every way to get it. */
data class MachineEntry(
    val itemId: String,
    val isHm: Boolean,
    /** 1 for TM01 and HM01. */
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
                label = (if (isHm) "HM" else "TM") + "%02d".format(number),
                move = data.move(moveId),
                moveId = moveId,
                sources = placements[item].orEmpty().sortedBy { methodRank(it.method) },
                price = data.item(item)?.price ?: 0,
            )
        }.sortedWith(compareBy({ it.isHm }, { it.number }))
    }

    fun machine(data: GameData, itemId: String): MachineEntry? = machines(data).firstOrNull { it.itemId == itemId }

    fun machineForMove(data: GameData, moveId: String): MachineEntry? = machines(data).firstOrNull { it.moveId == moveId }

    /** Item ids whose placements the run has marked as owned among [entries]. */
    fun gotCount(run: Run, entries: List<MachineEntry>) = entries.count { has(run, it.itemId) }

    /** Key items that unlock wild encounters, in the order a run meets them. */
    private val encounterKeyIds = setOf("old_rod", "good_rod", "super_rod", "silph_scope", "poke_flute", "coin_case", "tea", "tri_pass", "rainbow_pass", "bicycle", "mach_bike", "acro_bike")

    fun keyItems(data: GameData, encountersOnly: Boolean): List<Item> =
        data.items.filter { it.keyItem && (!encountersOnly || it.id in encounterKeyIds) }
            .sortedBy { it.name }

    fun hidden(data: GameData): List<ItemLocation> =
        data.itemLocations.filter { it.method == ItemMethod.HIDDEN }

    fun placementsOf(data: GameData, itemId: String): List<ItemLocation> =
        data.itemLocations.filter { it.itemId == itemId }.sortedBy { methodRank(it.method) }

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
