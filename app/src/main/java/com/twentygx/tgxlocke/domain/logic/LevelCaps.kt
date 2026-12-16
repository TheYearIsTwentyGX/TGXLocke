package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Run

data class LevelCap(val boss: Boss, val level: Int)

enum class CapCheck { UNDER, AT, OVER }

object LevelCaps {
    /** Every boss in the game's recommended order. */
    fun progression(data: GameData): List<Boss> = data.bosses.sortedBy { it.order }

    /** Every boss in [run]'s order ([StoryOrder]): the game's, or the player's own where the story is free. */
    fun progression(run: Run, data: GameData): List<Boss> = StoryOrder.bosses(run, data)

    /**
     * The first boss in scope the run has not beaten, in the run's order; null when caps are
     * off or all are beaten. Optional fights (the early Route 22 rival) never set the cap.
     */
    fun next(run: Run, data: GameData): LevelCap? = next(run, progression(run, data))

    /** [next] over [bosses] in progression order. A boss with alternate teams caps at its highest ([Boss.levelCap]). */
    fun next(run: Run, bosses: List<Boss>): LevelCap? {
        val scope = run.ruleset.levelCaps
        if (scope == LevelCapScope.OFF) return null
        val boss = bosses.firstOrNull { !it.optional && scope.includes(it.group) && it.id !in run.victories } ?: return null
        return LevelCap(boss, boss.levelCap(run))
    }

    fun check(level: Int?, cap: LevelCap?): CapCheck = when {
        level == null || cap == null -> CapCheck.UNDER
        level > cap.level -> CapCheck.OVER
        level == cap.level -> CapCheck.AT
        else -> CapCheck.UNDER
    }
}
