package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Run

/**
 * What a catch costs the rest of the run under the dupes clause.
 *
 * Open slots and the evolution families still new to the run form a bipartite graph:
 * a slot can take any family among its candidates, and each family can be claimed
 * once. The maximum matching is the most encounters the run can still get. A catch
 * is costly when taking that family in that slot lowers the maximum, for example when
 * it takes the last new family another slot could offer, or starts a chain that does.
 *
 * Every open slot counts as reachable later, gates included: the player can come
 * back with Surf or a rod. Postgame places (Sevii Islands 4–7, Cerulean Cave) count
 * once the Champion is beaten; before that a run is not planning on them. Only the
 * dupes clause matters here, so with it off nothing is ever costly.
 */
data class LockoutAnalysis(
    /** Open slots that still have at least one new family. */
    val openSlots: Int,
    /** The most encounters the run can still get: the maximum matching. */
    val maxEncounters: Int,
    /** By slot key, only for slots with something to say. */
    val slots: Map<String, SlotLockout>,
    /** Open slots whose every candidate is already a dupe: nothing new is left there. */
    val exhausted: Set<String> = emptySet(),
) {
    fun slot(key: String): SlotLockout? = slots[key]

    /**
     * Each place a catch could empty, with the places (in route order) where that catch is
     * possible: the inverse of [CatchCost.emptied].
     */
    val threatenedBy: Map<String, List<String>> by lazy {
        val out = LinkedHashMap<String, MutableList<String>>()
        for ((key, s) in slots) for (cost in s.costly.values) for (e in cost.emptied) {
            val list = out.getOrPut(e) { mutableListOf() }
            if (key !in list) list += key
        }
        out
    }

    private val routeIndex: Map<String, Int> by lazy { slots.keys.withIndex().associate { (i, k) -> k to i } }

    /** The places before [key] on the line that could empty it: the ones a player meets first. */
    fun threatsBefore(key: String): List<String> {
        val at = routeIndex[key] ?: return emptyList()
        return threatenedBy[key].orEmpty().filter { (routeIndex[it] ?: Int.MAX_VALUE) < at }
    }

    /**
     * A place so many places before it can empty that its warning is said once, there, and those
     * rows get a short marker. Places after it only matter out of order, so they don't count.
     */
    fun crowded(key: String): Boolean = threatsBefore(key).size >= EncounterLockout.COLLAPSE_AT

    /** The cost of catching [speciesId] in [slotKey], or null when it is safe. */
    fun cost(slotKey: String, speciesId: String, data: GameData): CatchCost? =
        slots[slotKey]?.costly?.get(data.familyOf(speciesId))

    companion object {
        val None = LockoutAnalysis(0, 0, emptyMap())
    }
}

data class SlotLockout(
    val key: String,
    /** Family id to what catching it here costs; only costly families are present. */
    val costly: Map<String, CatchCost>,
    /** The one new family this slot has left, when it is down to one. */
    val lastFamily: String?,
    /** New families this slot still offers. */
    val families: Set<String>,
)

data class CatchCost(
    /** How many encounters the run can no longer get. */
    val lost: Int,
    /** Other open slots left with no new family at all, as slot keys in route order. */
    val emptied: List<String>,
) {
    /** Thins a pool that several places share, without emptying any one of them. */
    val poolOnly: Boolean get() = emptied.isEmpty()
}

/** What a route row says about the cost of catching there. */
data class RouteWarning(
    val text: String,
    /** True for the quieter warning: an encounter is lost, but no named place is emptied. */
    val poolOnly: Boolean,
    /**
     * The short marker shown instead of [text] when every place this row could empty is
     * [LockoutAnalysis.crowded] (its own line says it once); [text] stays the full sentence,
     * shown when the marker is tapped. Null: show [text].
     */
    val short: String? = null,
)

object EncounterLockout {
    /** A place this many places before it can empty gets one line of its own, and those rows a short marker. */
    const val COLLAPSE_AT = 3

    /** An open slot: on the route, has candidates, and has nothing logged with a status yet. */
    fun isOpen(slot: PlannedSlot, run: Run): Boolean =
        slot.candidates.isNotEmpty() && run.encounter(slot.key)?.status == null

    fun analyse(run: Run, data: GameData, route: List<RouteEntry> = RouteBuilder.build(run, data)): LockoutAnalysis {
        val postgame = data.bosses.any { it.group == BossGroup.CHAMPION && it.id in run.victories }
        val open = route.asSequence()
            .filterIsInstance<RouteEntry.Place>()
            .filter { postgame || it.locationId?.let(data::location)?.postgame != true }
            .flatMap { it.slots }
            .filter { isOpen(it, run) }
            .distinctBy { it.key }
            .toList()
        if (run.ruleset.dupes == DupesMode.OFF) {
            return LockoutAnalysis(open.size, open.size, emptyMap())
        }
        val claimed = DupesClause.claimedFamilies(run, data)

        // Index slots and families.
        val familyIndex = HashMap<String, Int>()
        val families = ArrayList<String>()
        val slotFamilies = ArrayList<IntArray>()
        val slots = ArrayList<PlannedSlot>()
        for (slot in open) {
            val fams = LinkedHashSet<Int>()
            for (c in slot.candidates) {
                val f = data.familyOf(c.speciesId)
                if (f in claimed) continue
                fams += familyIndex.getOrPut(f) { families.add(f); families.size - 1 }
            }
            slots += slot
            slotFamilies += fams.toIntArray()
        }
        val graph = Bipartite(slotFamilies, families.size)
        val base = graph.maxMatching()
        val max = base.size

        // Slots down to one family, by that family: the ones a catch would empty.
        val onlyFamily = HashMap<Int, MutableList<Int>>()
        slotFamilies.forEachIndexed { s, fams -> if (fams.size == 1) onlyFamily.getOrPut(fams[0]) { mutableListOf() } += s }

        val result = LinkedHashMap<String, SlotLockout>() // route order: [LockoutAnalysis.threatenedBy] keeps it
        for (s in slots.indices) {
            val fams = slotFamilies[s]
            if (fams.isEmpty()) continue
            val costly = HashMap<String, CatchCost>()
            for (f in fams) {
                val after = 1 + graph.maxWithout(base, s, f)
                if (after < max) {
                    val emptied = onlyFamily[f].orEmpty().filter { it != s }.map { slots[it].key }
                    costly[families[f]] = CatchCost(max - after, emptied)
                }
            }
            val last = if (fams.size == 1) families[fams[0]] else null
            if (costly.isNotEmpty() || last != null) {
                result[slots[s].key] = SlotLockout(slots[s].key, costly, last, fams.mapTo(LinkedHashSet()) { families[it] })
            }
        }
        val exhausted = slots.indices.filter { slotFamilies[it].isEmpty() }.mapTo(HashSet()) { slots[it].key }
        return LockoutAnalysis(slotFamilies.count { it.isNotEmpty() }, max, result, exhausted)
    }

    /**
     * The route row's warning, in words. A catch that empties a named place gets the
     * full one: "Catching Sandshrew here leaves Route 9 with no new encounters. Do
     * Route 9 first." A row whose only costs thin a shared pool (water Pokémon that
     * many water places need, say) gets a short one, [RouteWarning.poolOnly]. When a
     * row has both, the named place wins.
     */
    fun warning(
        slot: PlannedSlot,
        analysis: LockoutAnalysis,
        data: GameData,
        slotName: (String) -> String,
    ): RouteWarning? {
        val costly = analysis.slot(slot.key)?.costly.orEmpty()
        if (costly.isEmpty()) return null
        val candidates = slot.candidates.map { it.speciesId }.distinct()
        val emptying = costly.filterValues { !it.poolOnly }
        if (emptying.isEmpty()) {
            // One name per family, the base form when it is here: the line stays short.
            val names = candidates.filter { data.familyOf(it) in costly }
                .groupBy(data::familyOf)
                .mapNotNull { (family, ids) -> data.species(ids.firstOrNull { it == family } ?: ids.first())?.name }
            return RouteWarning("Costs a later encounter: ${orList(shorten(names, "more"))}", poolOnly = true)
        }
        val species = candidates.filter { data.familyOf(it) in emptying }.mapNotNull { data.species(it)?.name }
        val names = emptying.values.flatMap { it.emptied }.map(slotName).distinct()
        // Places emptied by one family all want that family: only one of them can have it.
        val advice = if (names.size == 1) "Do ${names[0]} first." else "Do one of them first."
        val emptiedKeys = emptying.values.flatMap { it.emptied }.distinct()
        val short = if (emptiedKeys.all(analysis::crowded)) "${orList(species)}: empties ${andList(shorten(names))}" else null
        return RouteWarning(
            "Catching ${orList(species)} here leaves ${andList(shorten(names))} with no new encounters. $advice",
            poolOnly = false,
            short = short,
        )
    }

    /**
     * The one line a [LockoutAnalysis.crowded] place carries for every place that could empty it:
     * "Only Magikarp or Gyarados is new here. Magikarp's family is at 21 places before it: catch it at any of them and nothing
     * here is new. Do this place first."
     * Null for a place that isn't crowded.
     */
    fun crowdedNote(slot: PlannedSlot, analysis: LockoutAnalysis, data: GameData): String? {
        if (!analysis.crowded(slot.key)) return null
        val family = analysis.slot(slot.key)?.lastFamily ?: return null
        val here = slot.candidates.map { it.speciesId }.distinct().filter { data.familyOf(it) == family }.mapNotNull { data.species(it)?.name }
        val base = data.species(family)?.name ?: here.firstOrNull() ?: return null
        val n = analysis.threatsBefore(slot.key).size
        return "Only ${orList(here)} is new here. $base's family is at $n places before it: catch it at any of them and nothing here is new. Do this place first."
    }

    /** "Only Sandshrew is new here", for a slot down to its last family. */
    fun lastFamilyNote(slot: PlannedSlot, analysis: LockoutAnalysis, data: GameData): String? {
        if (slot.key in analysis.exhausted) return "Nothing new left here"
        val family = analysis.slot(slot.key)?.lastFamily ?: return null
        val names = slot.candidates.map { it.speciesId }.distinct()
            .filter { data.familyOf(it) == family }
            .mapNotNull { data.species(it)?.name }
        return "Only ${orList(names)} is new here"
    }

    /** The picker's line for one costly species. */
    fun speciesWarning(cost: CatchCost, slotName: (String) -> String): String {
        val names = cost.emptied.map(slotName).distinct()
        return if (names.isEmpty()) "Places further on need it"
        else "Leaves ${andList(shorten(names))} with no new encounters"
    }

    /** A slot's name in a sentence: the place, plus the rod or special it is for. */
    fun slotName(key: String, placesByKey: Map<String, RouteEntry.Place>): String {
        val place = placesByKey[key] ?: return "another place"
        val label = place.slots.firstOrNull { it.key == key }?.label
        return if (label == null || key == place.id) place.name else "${place.name} (${label})"
    }

    /** At most three names, then "4 more places". */
    private fun shorten(names: List<String>, rest: String = "more places"): List<String> =
        if (names.size <= 3) names else names.take(2) + "${names.size - 2} $rest"

    private fun orList(items: List<String>): String = joinWords(items, "or")
    private fun andList(items: List<String>): String = joinWords(items, "and")

    private fun joinWords(items: List<String>, word: String): String = when (items.size) {
        0 -> "this"
        1 -> items[0]
        2 -> "${items[0]} $word ${items[1]}"
        else -> items.dropLast(1).joinToString(", ") + " $word ${items.last()}"
    }
}

/** Slots on the left, families on the right; [adj] lists each slot's families. */
internal class Bipartite(private val adj: List<IntArray>, private val rightSize: Int) {
    private val leftSize = adj.size

    class Matching(val left: IntArray, val right: IntArray, val size: Int)

    fun maxMatching(): Matching {
        val left = IntArray(leftSize) { -1 }
        val right = IntArray(rightSize) { -1 }
        val size = augmentAll(left, right, 0, blockedLeft = -1, blockedRight = -1)
        return Matching(left, right, size)
    }

    /**
     * The maximum matching once slot [s] and family [f] are taken out. Starts from
     * [base] with their matched edges removed: at most two are lost, so at most two
     * augmenting paths restore the maximum.
     */
    fun maxWithout(base: Matching, s: Int, f: Int): Int {
        if (base.left[s] == f) return base.size - 1
        val left = base.left.copyOf()
        val right = base.right.copyOf()
        var size = base.size
        val fs = left[s]
        if (fs >= 0) { right[fs] = -1; left[s] = -1; size-- }
        val sf = right[f]
        if (sf >= 0) { left[sf] = -1; right[f] = -1; size-- }
        return augmentAll(left, right, size, s, f)
    }

    private val seen = IntArray(rightSize)
    private var stamp = 0

    private fun augmentAll(left: IntArray, right: IntArray, start: Int, blockedLeft: Int, blockedRight: Int): Int {
        var size = start
        while (true) {
            stamp++
            var found = false
            for (u in 0 until leftSize) {
                if (u == blockedLeft || left[u] >= 0) continue
                if (augment(u, left, right, blockedRight)) {
                    size++
                    found = true
                    if (blockedLeft >= 0) break // Few paths are needed: restart cheaply.
                }
            }
            if (!found) return size
        }
    }

    private fun augment(u: Int, left: IntArray, right: IntArray, blockedRight: Int): Boolean {
        for (v in adj[u]) {
            if (v == blockedRight || seen[v] == stamp) continue
            seen[v] = stamp
            val w = right[v]
            if (w < 0 || augment(w, left, right, blockedRight)) {
                left[u] = v
                right[v] = u
                return true
            }
        }
        return false
    }
}
