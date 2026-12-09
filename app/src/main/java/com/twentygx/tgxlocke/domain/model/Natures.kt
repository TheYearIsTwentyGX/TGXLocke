package com.twentygx.tgxlocke.domain.model

/**
 * The five stats a nature can touch. [id] is the data contract's stat id (`spd` is Special
 * Defense, `spe` is Speed); [short] and [label] are display text only.
 */
enum class Stat(val id: String, val short: String, val label: String) {
    ATK("atk", "Atk", "Attack"),
    DEF("def", "Def", "Defense"),
    SPA("spa", "SpAtk", "Special Attack"),
    SPD("spd", "SpDef", "Special Defense"),
    SPE("spe", "Spd", "Speed"),
    ;

    fun of(base: BaseStats): Int = when (this) {
        ATK -> base.atk
        DEF -> base.def
        SPA -> base.spa
        SPD -> base.spd
        SPE -> base.spe
    }

    companion object {
        fun fromId(id: String?): Stat? = entries.firstOrNull { it.id == id }
    }
}

/** Gen 3+ natures with the stat each raises and lowers (null for the five neutral ones). */
data class Nature(val name: String, val raises: Stat?, val lowers: Stat?) {
    val id: String get() = name.lowercase()
    val neutral: Boolean get() = raises == null || raises == lowers

    /** "+Atk −SpAtk", or "Neutral". */
    val effect: String get() = if (neutral) "Neutral" else "+${raises!!.short} −${lowers!!.short}"
}

object Natures {
    private fun n(name: String, raises: Stat?, lowers: Stat?) = Nature(name, raises, lowers)

    val all: List<Nature> = run {
        listOf(
            n("Hardy", null, null), n("Lonely", Stat.ATK, Stat.DEF), n("Brave", Stat.ATK, Stat.SPE),
            n("Adamant", Stat.ATK, Stat.SPA), n("Naughty", Stat.ATK, Stat.SPD), n("Bold", Stat.DEF, Stat.ATK),
            n("Docile", null, null), n("Relaxed", Stat.DEF, Stat.SPE), n("Impish", Stat.DEF, Stat.SPA),
            n("Lax", Stat.DEF, Stat.SPD), n("Timid", Stat.SPE, Stat.ATK), n("Hasty", Stat.SPE, Stat.DEF),
            n("Serious", null, null), n("Jolly", Stat.SPE, Stat.SPA), n("Naive", Stat.SPE, Stat.SPD),
            n("Modest", Stat.SPA, Stat.ATK), n("Mild", Stat.SPA, Stat.DEF), n("Quiet", Stat.SPA, Stat.SPE),
            n("Bashful", null, null), n("Rash", Stat.SPA, Stat.SPD), n("Calm", Stat.SPD, Stat.ATK),
            n("Gentle", Stat.SPD, Stat.DEF), n("Sassy", Stat.SPD, Stat.SPE), n("Careful", Stat.SPD, Stat.SPA),
            n("Quirky", null, null),
        ).sortedBy { it.name }
    }

    fun byName(name: String?): Nature? = all.firstOrNull { it.name.equals(name, ignoreCase = true) }
}
