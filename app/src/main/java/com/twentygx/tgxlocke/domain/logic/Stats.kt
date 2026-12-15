package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.Nature
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import kotlin.math.ceil
import kotlin.math.sqrt

/**
 * Stat formulas per [StatModel], with integer truncation where the games truncate:
 * - Gen 3 on: `(2·base + IV + ⌊EV/4⌋)·L/100 + 5`, then the nature's ×1.1 or ×0.9.
 * - Gen 1–2: `((base + DV)·2 + ⌊min(255, ⌈√statExp⌉)/4⌋)·L/100 + 5`. HP's DV is built from the
 *   low bits of the others, so with one DV for every stat it is 15 when that DV is odd, else 0.
 * HP adds `L + 10` instead of 5 in both.
 */
object Stats {
    fun hp(m: Mechanics, base: Int, spread: Spread, level: Int): Int = when (m.statModel) {
        StatModel.MODERN -> (2 * base + spread.iv + spread.ev / 4) * level / 100 + level + 10
        else -> ((base + hpDv(spread.iv)) * 2 + statExpBonus(spread.ev)) * level / 100 + level + 10
    }

    /** A stat other than HP. [nature] only counts in games with natures. */
    fun other(m: Mechanics, base: Int, spread: Spread, level: Int, nature: Nature?, stat: Stat): Int = when (m.statModel) {
        StatModel.MODERN -> withNature((2 * base + spread.iv + spread.ev / 4) * level / 100 + 5, nature.takeIf { m.natures }, stat)
        else -> ((base + spread.iv) * 2 + statExpBonus(spread.ev)) * level / 100 + 5
    }

    fun withNature(raw: Int, nature: Nature?, stat: Stat): Int = when {
        nature?.raises == stat && nature.lowers != stat -> raw * 110 / 100
        nature?.lowers == stat && nature.raises != stat -> raw * 90 / 100
        else -> raw
    }

    /** HP's DV when every other stat has [dv]: the low bit of each, as bits 3–0. */
    fun hpDv(dv: Int): Int = if (dv % 2 == 1) 15 else 0

    /** Stat experience's contribution: ⌊min(255, ⌈√statExp⌉) / 4⌋, so 0 to 63. */
    fun statExpBonus(statExp: Int): Int = minOf(255, ceil(sqrt(statExp.toDouble())).toInt()) / 4
}
