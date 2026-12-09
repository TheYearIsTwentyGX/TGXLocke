package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.Run

data class LevelCap(val boss: Boss, val level: Int)

enum class CapCheck { UNDER, AT, OVER }

object LevelCaps {
    /** Every boss in progression order. */
    fun progression(data: GameData): List<Boss> {
        val order = data.locations.withIndex().associate { (i, loc) -> loc.id to i }
        return data.bosses.sortedWith(compareBy<Boss> { order[it.locationId] ?: Int.MAX_VALUE }.thenBy { it.order })
    }

    /** The first boss in scope the run has not beaten; null when caps are off or all are beaten. */
    fun next(run: Run, data: GameData): LevelCap? {
        val scope = run.ruleset.levelCaps
        if (scope == LevelCapScope.OFF) return null
        val boss = progression(data).firstOrNull { scope.includes(it.group) && it.id !in run.victories } ?: return null
        return LevelCap(boss, boss.levelCap(run.starter))
    }

    fun check(level: Int?, cap: LevelCap?): CapCheck = when {
        level == null || cap == null -> CapCheck.UNDER
        level > cap.level -> CapCheck.OVER
        level == cap.level -> CapCheck.AT
        else -> CapCheck.UNDER
    }
}
