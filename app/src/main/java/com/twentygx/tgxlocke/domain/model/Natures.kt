package com.twentygx.tgxlocke.domain.model

/** Gen 3+ natures with the stat each raises and lowers (null for the five neutral ones). */
data class Nature(val name: String, val raises: String?, val lowers: String?)

object Natures {
    val all: List<Nature> = listOf(
        Nature("Hardy", null, null), Nature("Lonely", "Atk", "Def"), Nature("Brave", "Atk", "Spe"),
        Nature("Adamant", "Atk", "SpA"), Nature("Naughty", "Atk", "SpD"), Nature("Bold", "Def", "Atk"),
        Nature("Docile", null, null), Nature("Relaxed", "Def", "Spe"), Nature("Impish", "Def", "SpA"),
        Nature("Lax", "Def", "SpD"), Nature("Timid", "Spe", "Atk"), Nature("Hasty", "Spe", "Def"),
        Nature("Serious", null, null), Nature("Jolly", "Spe", "SpA"), Nature("Naive", "Spe", "SpD"),
        Nature("Modest", "SpA", "Atk"), Nature("Mild", "SpA", "Def"), Nature("Quiet", "SpA", "Spe"),
        Nature("Bashful", null, null), Nature("Rash", "SpA", "SpD"), Nature("Calm", "SpD", "Atk"),
        Nature("Gentle", "SpD", "Def"), Nature("Sassy", "SpD", "Spe"), Nature("Careful", "SpD", "SpA"),
        Nature("Quirky", null, null),
    ).sortedBy { it.name }

    fun byName(name: String?): Nature? = all.firstOrNull { it.name.equals(name, ignoreCase = true) }
}
