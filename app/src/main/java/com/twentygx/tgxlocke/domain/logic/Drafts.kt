package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.Gender

/**
 * The edit sheet's draft of a Pokémon's details (nickname, levels, gender, ability, nature,
 * held item, moves). The sheet keeps it until Save, and asks before a swipe or Back throws it away.
 */
object Drafts {
    /** True when [draft] holds a detail the player changed from [original] and has not saved. */
    fun isDirty(draft: Encounter, original: Encounter): Boolean = details(draft) != details(original)

    /**
     * [draft] carried over to a new saved state: a detail the player left alone follows
     * [now] (a level-up, an evolution's new ability), a detail they changed keeps their value.
     * [base] is what the draft started from.
     */
    fun rebase(draft: Encounter, base: Encounter, now: Encounter): Encounter {
        fun <T> pick(get: (Encounter) -> T): T = if (get(draft) == get(base)) get(now) else get(draft)
        return now.copy(
            nickname = pick { it.nickname },
            level = pick { it.level },
            metLevel = pick { it.metLevel },
            gender = pick { it.gender },
            ability = pick { it.ability },
            nature = pick { it.nature },
            heldItem = pick { it.heldItem },
            moves = if (normalMoves(draft.moves) == normalMoves(base.moves)) now.moves else draft.moves,
        )
    }

    /** [saved] with the draft's details written over it. Species, status and death stay as saved. */
    fun applyDetails(saved: Encounter, draft: Encounter): Encounter = saved.copy(
        nickname = draft.nickname,
        level = draft.level,
        metLevel = draft.metLevel,
        gender = draft.gender,
        ability = draft.ability,
        nature = draft.nature,
        heldItem = draft.heldItem,
        moves = normalMoves(draft.moves),
    )

    private data class Details(
        val nickname: String,
        val level: Int?,
        val metLevel: Int?,
        val gender: Gender?,
        val ability: String?,
        val nature: String?,
        val heldItem: String,
        val moves: List<String>,
    )

    private fun details(e: Encounter) = Details(
        nickname = e.nickname.trim(),
        level = e.level,
        metLevel = e.metLevel,
        gender = e.gender,
        ability = e.ability?.ifBlank { null },
        nature = e.nature?.lowercase(),
        heldItem = e.heldItem.trim(),
        moves = normalMoves(e.moves),
    )

    /** Empty slots at the end mean nothing: ["tackle", ""] is the same moveset as ["tackle"]. */
    private fun normalMoves(moves: List<String>): List<String> = moves.dropLastWhile { it.isBlank() }
}
