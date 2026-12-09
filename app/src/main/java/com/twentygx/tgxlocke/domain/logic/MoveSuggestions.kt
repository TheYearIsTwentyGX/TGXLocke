package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.Move

/** One move offered for a move slot, with every way this Pokémon could have it. */
data class MoveSuggestion(
    val move: Move,
    /** Earliest level on its own level-up list, or null when it never learns it by level. */
    val level: Int? = null,
    /** Only a pre-evolution learns it by level, so it was learned before evolving. */
    val preEvo: Boolean = false,
    val tm: Boolean = false,
    val hm: Boolean = false,
    val tutor: Boolean = false,
    val egg: Boolean = false,
) {
    /** "Lv 22", "pre-evo, TM", "egg". */
    val methods: String
        get() = listOfNotNull(
            level?.let { "Lv $it" },
            "pre-evo".takeIf { preEvo },
            "TM".takeIf { tm },
            "HM".takeIf { hm },
            "tutor".takeIf { tutor },
            "egg".takeIf { egg },
        ).joinToString(", ")

    /** "Razor Leaf (Lv 22)". */
    val label: String get() = if (methods.isEmpty()) move.name else "${move.name} ($methods)"
}

object MoveSuggestions {
    /**
     * Every move [speciesId] could know, each once. Level-up moves reached by [level] come first
     * (latest first), then the ones still to come, then pre-evolution moves, then TM/HM, tutor and
     * egg moves. With no [level] the level-up moves are in learning order.
     */
    fun of(data: GameData, speciesId: String, level: Int?): List<MoveSuggestion> {
        val entries = data.learnsets[speciesId].orEmpty()
            .ifEmpty { data.species(speciesId)?.let { data.learnsets[it.family] }.orEmpty() }
        val byMove = LinkedHashMap<String, MoveSuggestion>()
        fun add(moveId: String, change: (MoveSuggestion) -> MoveSuggestion) {
            val current = byMove[moveId] ?: data.move(moveId)?.let { MoveSuggestion(it) } ?: return
            byMove[moveId] = change(current)
        }

        val levelUp = entries.filter { it.method == LearnMethod.LEVEL_UP && it.level != null }.sortedBy { it.level }
        levelUp.forEach { e -> add(e.moveId) { it.copy(level = it.level ?: e.level) } }
        val own = levelUp.map { it.moveId }.toSet()
        preEvolutions(data, speciesId)
            .flatMap { data.learnsets[it].orEmpty() }
            .filter { it.method == LearnMethod.LEVEL_UP && it.moveId !in own }
            .sortedBy { it.level }
            .forEach { e -> add(e.moveId) { it.copy(preEvo = true) } }

        val hms = data.machines.filterKeys { it.startsWith("hm") }.values.toSet()
        entries.forEach { e ->
            when (e.method) {
                LearnMethod.LEVEL_UP -> Unit
                LearnMethod.MACHINE -> add(e.moveId) { if (e.moveId in hms) it.copy(hm = true) else it.copy(tm = true) }
                LearnMethod.TUTOR -> add(e.moveId) { it.copy(tutor = true) }
                LearnMethod.EGG -> add(e.moveId) { it.copy(egg = true) }
            }
        }

        // Sorting is stable, so moves in the same group keep the order they were added in.
        return byMove.values.sortedWith(
            compareBy<MoveSuggestion> { s ->
                when {
                    s.level != null -> if (level != null && s.level <= level) 0 else 1
                    s.preEvo -> 2
                    s.tm || s.hm -> 3
                    s.tutor -> 4
                    else -> 5
                }
            }.thenBy { s -> s.level?.let { if (level != null && it <= level) -it else it } ?: 0 },
        )
    }

    /**
     * What the picker lists for [query]: the matching [suggestions], then any other move in the
     * game whose name matches. A blank query lists the suggestions only.
     */
    fun search(data: GameData, suggestions: List<MoveSuggestion>, query: String): List<MoveSuggestion> {
        val q = query.trim()
        if (q.isEmpty()) return suggestions
        val offered = suggestions.map { it.move.id }.toSet()
        return suggestions.filter { it.move.name.contains(q, ignoreCase = true) } +
            data.moves.filter { it.id !in offered && it.name.contains(q, ignoreCase = true) }.map { MoveSuggestion(it) }
    }

    /** Earlier stages of the evolution line, nearest first. */
    private fun preEvolutions(data: GameData, speciesId: String): List<String> =
        generateSequence(data.species(speciesId)?.evolvesFrom) { data.species(it)?.evolvesFrom }.take(3).toList()
}
