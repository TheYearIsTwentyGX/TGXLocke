package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Run

/**
 * The order of a run's route line: places and bosses as ids (a location's id, or `boss:<id>`).
 *
 * Most games have one order, the data's (`order`, a place before a boss at the same number).
 * In a game whose story is free ([com.twentygx.tgxlocke.domain.model.Game.freeOrder]: Scarlet and
 * Violet's gyms, Titans and Team Star bases) the run keeps its own order in [Run.storyOrder], and
 * this is the one place that reads it. The route line, the level caps and the Bosses tab all go
 * through here.
 *
 * The only constraints are the data's gates: an entry can't come before a boss its gate names
 * (`boss:`, `badge:`, `badges:<n>`, a field move's own gates). A boss with [Boss.beforeGym] is
 * not the player's to move: it sits just before the player's n-th gym, wherever that is.
 */
object StoryOrder {
    const val BOSS_PREFIX = "boss:"

    fun bossKey(id: String): String = BOSS_PREFIX + id

    /** The data's order: by `order`, a place before a boss that shares its number. */
    fun recommended(data: GameData): List<String> =
        (data.locations.map { Triple(it.order, 0, it.id) } + data.bosses.map { Triple(it.order, 1, bossKey(it.id)) })
            .sortedWith(compareBy({ it.first }, { it.second }))
            .map { it.third }

    /** The run's order: its own where the game allows one, else [recommended]. */
    fun ids(run: Run, data: GameData): List<String> {
        val recommended = recommended(data)
        if (!data.game.freeOrder) return recommended
        val floating = floatingKeys(data)
        return placeFloating(merge(run.storyOrder, recommended.filterNot { it in floating }), data)
    }

    /** The bosses in the run's order. */
    fun bosses(run: Run, data: GameData): List<Boss> = ids(run, data).mapNotNull { key ->
        if (key.startsWith(BOSS_PREFIX)) data.boss(key.removePrefix(BOSS_PREFIX)) else null
    }

    /** Whether the player may move this entry: a free game, and not a boss placed by its gym count. */
    fun canMove(data: GameData, key: String): Boolean = data.game.freeOrder && key !in floatingKeys(data)

    /** Whether the run has an order of its own. */
    fun isCustom(run: Run): Boolean = run.storyOrder.isNotEmpty()

    /** Back to the game's recommended order. */
    fun reset(run: Run, now: Long): Run = run.copy(storyOrder = emptyList(), updatedAt = now)

    /** Moves [key] to just after [afterKey] (null: first). Rejected when it would break a gate. */
    fun moveAfter(run: Run, data: GameData, key: String, afterKey: String?, now: Long): Edit {
        refusal(data, key)?.let { return Edit.Rejected(it) }
        val current = movable(run, data)
        if (key !in current || (afterKey != null && afterKey !in current)) return Edit.Rejected("That place isn't on this run's line.")
        if (key == afterKey) return Edit.Ok(run)
        val next = current.toMutableList().apply {
            remove(key)
            add(if (afterKey == null) 0 else indexOf(afterKey) + 1, key)
        }
        return commit(run, data, current, next, now)
    }

    /** Moves [key] to just before [beforeKey]. */
    fun moveBefore(run: Run, data: GameData, key: String, beforeKey: String, now: Long): Edit {
        refusal(data, key)?.let { return Edit.Rejected(it) }
        val current = movable(run, data)
        if (key !in current || beforeKey !in current) return Edit.Rejected("That place isn't on this run's line.")
        if (key == beforeKey) return Edit.Ok(run)
        val next = current.toMutableList().apply {
            remove(key)
            add(indexOf(beforeKey), key)
        }
        return commit(run, data, current, next, now)
    }

    /**
     * Moves [key] one step up or down past its neighbour in [visible], the keys of what the
     * player sees in order (the route line, or a filtered boss list; repeats allowed, null for
     * what has no key, such as a custom place). Neighbours the player can't move (a boss placed
     * by gym count) are stepped over.
     */
    fun step(run: Run, data: GameData, visible: List<String?>, key: String, up: Boolean, now: Long): Edit {
        refusal(data, key)?.let { return Edit.Rejected(it) }
        val floating = floatingKeys(data)
        val indices = if (up) (visible.indexOf(key) - 1 downTo 0) else (visible.lastIndexOf(key) + 1..visible.lastIndex)
        val neighbour = indices.map { visible[it] }.firstOrNull { it != null && it != key && it !in floating }
            ?: return Edit.Rejected(if (up) "That's already first." else "That's already last.")
        return if (up) moveBefore(run, data, key, neighbour, now) else moveAfter(run, data, key, neighbour, now)
    }

    /** A route entry's key in the story order: its location for a place, `boss:<id>` for a boss; null for a custom place. */
    fun keyOf(entry: RouteEntry): String? = when (entry) {
        is RouteEntry.Place -> entry.locationId.takeUnless { entry.isCustom }
        is RouteEntry.BossStop -> bossKey(entry.boss.id)
    }

    /**
     * After [bossId] is beaten: in a free game, a boss beaten ahead of the run's plan moves up to
     * just before the first boss still unbeaten, so the line records the path the player took.
     * Unchanged when that would break a gate, or the boss is already where it was fought.
     */
    fun afterVictory(run: Run, data: GameData, bossId: String, now: Long): Run {
        val key = bossKey(bossId)
        if (!canMove(data, key)) return run
        val current = movable(run, data)
        val firstUnbeaten = current.firstOrNull { it.startsWith(BOSS_PREFIX) && it != key && it.removePrefix(BOSS_PREFIX) !in run.victories }
            ?: return run
        if (current.indexOf(key) < current.indexOf(firstUnbeaten)) return run
        return (moveBefore(run, data, key, firstUnbeaten, now) as? Edit.Ok)?.run ?: run
    }

    /** Why [key] can't be moved at all, or null. */
    private fun refusal(data: GameData, key: String): String? = when {
        !data.game.freeOrder -> "This game's story has a set order."
        key in floatingKeys(data) -> data.boss(key.removePrefix(BOSS_PREFIX))?.let { b ->
            "${b.name} comes on the way to your ${ordinal(b.beforeGym ?: 0)} gym, so it follows your gyms."
        }
        else -> null
    }

    /** The run's order without the bosses placed by gym count. */
    private fun movable(run: Run, data: GameData): List<String> {
        val floating = floatingKeys(data)
        return ids(run, data).filterNot { it in floating }
    }

    private fun commit(run: Run, data: GameData, current: List<String>, next: List<String>, now: Long): Edit {
        val before = violations(placeFloating(current, data), data)
        val broken = violations(placeFloating(next, data), data).firstOrNull { it !in before }
        if (broken != null) return Edit.Rejected("${entryName(data, broken.first)} needs ${requirementName(data, broken.second)} first.")
        val stored = if (next == recommended(data).filterNot { it in floatingKeys(data) }) emptyList() else next
        return Edit.Ok(run.copy(storyOrder = stored, updatedAt = now))
    }

    private fun floatingKeys(data: GameData): Set<String> =
        if (data.game.freeOrder) data.bosses.filter { it.beforeGym != null }.mapTo(mutableSetOf()) { bossKey(it.id) } else emptySet()

    /** [saved] filtered to known ids, with each id it lacks put back after its predecessor in [base]. */
    private fun merge(saved: List<String>, base: List<String>): List<String> {
        if (saved.isEmpty()) return base
        val known = base.toSet()
        val result = saved.filter { it in known }.distinct().toMutableList()
        val present = result.toMutableSet()
        base.forEachIndexed { i, id ->
            if (id in present) return@forEachIndexed
            val predecessor = (i - 1 downTo 0).map { base[it] }.firstOrNull { it in present }
            result.add(if (predecessor == null) 0 else result.indexOf(predecessor) + 1, id)
            present += id
        }
        return result
    }

    /** The gym leaders' first fights, in [order]: what [Boss.beforeGym] counts. */
    private fun gyms(order: List<String>, data: GameData): List<String> = order.filter { key ->
        key.startsWith(BOSS_PREFIX) && data.boss(key.removePrefix(BOSS_PREFIX))?.let {
            it.group == BossGroup.GYM_LEADER && it.badge != null && !it.rematch && !it.postgame
        } == true
    }

    /** Puts each [Boss.beforeGym] boss just before the n-th gym of [order] (after the last gym when there are fewer). */
    private fun placeFloating(order: List<String>, data: GameData): List<String> {
        val floating = data.bosses.filter { it.beforeGym != null && data.game.freeOrder }
        if (floating.isEmpty()) return order
        val result = order.toMutableList()
        val gyms = gyms(order, data)
        for (boss in floating.sortedWith(compareBy({ it.beforeGym }, { it.order }))) {
            val gym = gyms.getOrNull(boss.beforeGym!! - 1)
            val at = when {
                gym != null -> result.indexOf(gym)
                gyms.isNotEmpty() -> result.indexOf(gyms.last()) + 1
                else -> result.size
            }
            result.add(at, bossKey(boss.id))
        }
        return result
    }

    /** Every (entry, requirement) whose gate names a boss that comes later in [order]. */
    private fun violations(order: List<String>, data: GameData): List<Pair<String, Requirement>> {
        val beaten = mutableSetOf<String>()
        val result = mutableListOf<Pair<String, Requirement>>()
        for (key in order) {
            for (req in requirementsOf(key, data)) if (!metBy(req, beaten, data, 0)) result += key to req
            if (key.startsWith(BOSS_PREFIX)) beaten += key.removePrefix(BOSS_PREFIX)
        }
        return result
    }

    private fun requirementsOf(key: String, data: GameData): List<Requirement> =
        if (key.startsWith(BOSS_PREFIX)) {
            data.boss(key.removePrefix(BOSS_PREFIX))?.let { b -> b.requires + data.location(b.locationId)?.requires.orEmpty() }.orEmpty()
        } else {
            data.location(key)?.requires.orEmpty()
        }

    /** Whether [req] is met once the bosses in [beaten] are; gates the order can't speak to (items, flags) count as met. */
    private fun metBy(req: Requirement, beaten: Set<String>, data: GameData, depth: Int): Boolean = when (req.kind) {
        "boss" -> data.boss(req.value) == null || req.value in beaten
        "badge" -> data.badges.firstOrNull { it.id == req.value }?.let { it.bossId in beaten } ?: true
        "badges" -> (req.value.toIntOrNull() ?: 0) <= data.badges.count { it.bossId in beaten }
        "field_move" -> depth > 4 || data.fieldMoves.firstOrNull { it.id == req.value }?.requires.orEmpty().all { metBy(it, beaten, data, depth + 1) }
        else -> true
    }

    private fun entryName(data: GameData, key: String): String =
        if (key.startsWith(BOSS_PREFIX)) data.boss(key.removePrefix(BOSS_PREFIX))?.name ?: key else data.location(key)?.name ?: key

    private fun requirementName(data: GameData, req: Requirement): String = when (req.kind) {
        "boss" -> data.boss(req.value)?.name ?: req.value
        "badge" -> data.badges.firstOrNull { it.id == req.value }?.let { b -> data.boss(b.bossId)?.name ?: b.name } ?: req.value
        "badges" -> "${req.value} badges"
        // A field move names what opens it: "the Open Sky Titan", not "Swim".
        "field_move" -> data.fieldMoves.firstOrNull { it.id == req.value }
            ?.let { fm -> fm.requires.filter { it.kind in setOf("boss", "badge", "badges") }.joinToString(" and ") { requirementName(data, it) }.ifEmpty { fm.name } }
            ?: GameData.prettify(req.value)
        else -> req.token
    }

    private fun ordinal(n: Int): String = when {
        n % 100 in 11..13 -> "${n}th"
        n % 10 == 1 -> "${n}st"
        n % 10 == 2 -> "${n}nd"
        n % 10 == 3 -> "${n}rd"
        else -> "${n}th"
    }
}
