package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.Requirement
import java.util.WeakHashMap

/**
 * When in a run something becomes reachable, as a position on the timeline that locations
 * and bosses share (`Location.order`, `Boss.order`). A place is reachable from its own position
 * once its gates are met:
 * - a badge, once its boss is beaten
 * - an item, from its earliest placement (whose own gates count too)
 * - a field move, once its HM and badge are both had
 * - a story flag, from what it implies (the Hall of Fame and the National Dex: the Champion)
 *
 * Null means normal play can't reach it (event-only flags, items with no placement).
 */
class StoryTiming private constructor(private val data: GameData) {
    private val itemMemo = HashMap<String, Int?>()
    private val inProgress = HashSet<String>()

    /** The bosses a timing is worded against: gym leaders, the Elite Four and the Champion, first fights only. */
    val milestones: List<Boss> = data.bosses
        .filter { (it.group == BossGroup.GYM_LEADER || it.group == BossGroup.ELITE_FOUR || it.group == BossGroup.CHAMPION) && !it.rematch && !it.postgame }
        .sortedBy { it.order }

    private val champion: Boss? = milestones.lastOrNull { it.group == BossGroup.CHAMPION }

    /** Where a location's sources become reachable, with any extra gates of their own. */
    fun position(locationId: String?, requires: List<Requirement> = emptyList()): Int? {
        val location = locationId?.let(data::location)
        val base = location?.order ?: data.bosses.firstOrNull { it.locationId == locationId }?.order ?: 0
        val gates = (location?.requires.orEmpty() + requires).map { position(it) ?: return null }
        return (gates + base).max()
    }

    fun position(req: Requirement): Int? = when (req.kind) {
        "badge" -> data.badges.firstOrNull { it.id == req.value }?.bossId?.let(data::boss)?.order
        "boss" -> data.boss(req.value)?.order
        "item" -> itemPosition(req.value)
        "field_move" -> data.fieldMoves.firstOrNull { it.id == req.value }?.requires
            ?.map { position(it) ?: return null }?.maxOrNull()
        "flag" -> flagPosition(req.value)
        else -> null
    }

    /** The earliest an item can be had: its first reachable placement, Pickup aside. */
    @Synchronized
    fun itemPosition(itemId: String): Int? {
        if (itemId in itemMemo) return itemMemo[itemId]
        if (!inProgress.add(itemId)) return null
        val placements = data.itemLocations.filter { it.itemId == itemId && it.method != ItemMethod.PICKUP }
        val best = placements.mapNotNull(::position).minOrNull()
        inProgress.remove(itemId)
        itemMemo[itemId] = best
        return best
    }

    /**
     * Where a placement becomes reachable. A gift from a boss ("Received TM26 from Giovanni")
     * comes after that boss is beaten, whatever the town's own position.
     */
    fun position(placement: ItemLocation): Int? {
        val base = position(placement.locationId, placement.requires) ?: return null
        val giver = placement.hint?.takeIf { placement.method == ItemMethod.GIFT && " from " in it }?.substringAfterLast(" from ")?.let(::squash)
        val boss = giver?.let { g -> data.bosses.filter { it.locationId == placement.locationId && squash(it.name).startsWith(g) }.minByOrNull { it.order } }
        return maxOf(base, boss?.order ?: base)
    }

    private fun squash(s: String) = s.lowercase().filter { it.isLetterOrDigit() }

    private fun flagPosition(id: String): Int? {
        val flag = data.storyFlags.firstOrNull { it.id == id } ?: return null
        if (flag.unobtainable) return null
        return when (id) {
            "champion", "national_dex" -> champion?.order
            else -> flag.implies.map { position(Requirement(it)) ?: return null }.maxOrNull() ?: champion?.order
        }
    }

    /**
     * When a level can be reached under level caps: while preparing for the first milestone whose
     * cap is at least [level]. Past every cap, after the Champion.
     */
    fun levelPosition(level: Int, starter: String?): Int {
        val boss = milestones.firstOrNull { it.levelCap(starter) >= level } ?: return (champion?.order ?: 0) + 1
        return boss.order - 1
    }

    /** "From the start", "After Erika", "After the Champion", or "Not reachable". */
    fun label(position: Int?): String {
        if (position == null) return "Not reachable"
        val last = milestones.lastOrNull { it.order <= position } ?: return "From the start"
        return "After ${milestoneName(last)}"
    }

    /** True when [position] is past the last gym: the late game the in-game pick avoids. */
    fun isLate(position: Int?): Boolean {
        val lastGym = milestones.lastOrNull { it.group == BossGroup.GYM_LEADER }?.order ?: return false
        return position == null || position > lastGym
    }

    fun isPostgame(position: Int?): Boolean = position == null || (champion != null && position > champion.order)

    private fun milestoneName(boss: Boss): String = if (boss.group == BossGroup.CHAMPION) "the Champion" else boss.name

    companion object {
        private val cache = WeakHashMap<GameData, StoryTiming>()

        fun of(data: GameData): StoryTiming = synchronized(cache) { cache.getOrPut(data) { StoryTiming(data) } }
    }
}
