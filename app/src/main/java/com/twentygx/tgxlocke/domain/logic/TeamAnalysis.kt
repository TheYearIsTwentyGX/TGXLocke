package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species

/** One Pokémon of the player's, as the analysis sees it. */
data class Member(
    val slotKey: String,
    val species: Species,
    val nickname: String,
    val level: Int?,
    val nature: String?,
    /** The ability it has: the one logged, or the species' only one. Null when it could be either. */
    val ability: String?,
    /** Known moves that resolved against the game data. */
    val moves: List<Move>,
    val onTeam: Boolean,
) {
    val name: String get() = nickname.ifBlank { species.name }

    /** Types of attack this Pokémon can use: known damaging moves, else its own types (STAB). */
    val attackTypes: Set<PokemonType> get() = damagingMoves.map { it.type }.toSet().ifEmpty { species.types.toSet() }

    val damagingMoves: List<Move> get() = moves.filter { it.category != MoveCategory.STATUS && (it.power ?: 0) > 0 }

    /** Whether [attackTypes] come from moves the player logged, rather than the STAB fallback. */
    val attackFromMoves: Boolean get() = damagingMoves.isNotEmpty()
}

/** How strongly an attack type hits one Pokémon, abilities included. */
object Matchups {
    /** Abilities that change how a type hits: immunities and resistances (the Gen 3 set; Wonder Guard is left out). Ignored where the game has no abilities. */
    private val abilityImmunities = mapOf(
        "levitate" to PokemonType.GROUND,
        "flash_fire" to PokemonType.FIRE,
        "water_absorb" to PokemonType.WATER,
        "volt_absorb" to PokemonType.ELECTRIC,
    )
    private val abilityHalves = mapOf("thick_fat" to setOf(PokemonType.FIRE, PokemonType.ICE))

    fun incoming(data: GameData, attack: PokemonType, defender: Member): Double {
        val ability = defender.ability?.takeIf { data.game.mechanics.abilities }
        if (ability != null && abilityImmunities[ability] == attack) return 0.0
        val base = Gen3.effectiveness(data, attack, defender.species.types)
        return if (ability != null && attack in abilityHalves[ability].orEmpty()) base / 2 else base
    }

    fun incoming(data: GameData, attack: PokemonType, defender: Species): Double = Gen3.effectiveness(data, attack, defender.types)

    /** Best multiplier any of [member]'s attack types gets against a defender of [defender] types. */
    fun bestOffense(data: GameData, member: Member, defender: List<PokemonType>): Double =
        member.attackTypes.maxOfOrNull { Gen3.effectiveness(data, it, defender) } ?: 1.0
}

data class DefenseCell(val member: Member, val multiplier: Double)

/** One attacking type against the whole group. */
data class DefenseRow(val type: PokemonType, val cells: List<DefenseCell>) {
    val weak: List<DefenseCell> get() = cells.filter { it.multiplier > 1.0 }
    val doubleWeak: List<DefenseCell> get() = cells.filter { it.multiplier >= 4.0 }
    val resists: List<DefenseCell> get() = cells.filter { it.multiplier in 0.0001..0.9999 }
    val immune: List<DefenseCell> get() = cells.filter { it.multiplier == 0.0 }

    /** Two or more Pokémon share this weakness. */
    val shared: Boolean get() = weak.size >= 2

    /** Someone is weak to it and nobody resists or ignores it. */
    val unanswered: Boolean get() = weak.isNotEmpty() && resists.isEmpty() && immune.isEmpty()
}

data class CoverageRow(val type: PokemonType, val hitters: List<Member>) {
    val covered: Boolean get() = hitters.isNotEmpty()
}

data class TeamReport(
    val members: List<Member>,
    val defense: List<DefenseRow>,
    val coverage: List<CoverageRow>,
) {
    /** Types nobody in the group hits super-effectively. */
    val uncovered: List<PokemonType> get() = coverage.filter { !it.covered }.map { it.type }

    /** Weaknesses at least two Pokémon share, worst first. */
    val sharedWeaknesses: List<DefenseRow> get() = defense.filter { it.shared }.sortedWith(
        compareByDescending<DefenseRow> { it.weak.size }.thenByDescending { it.doubleWeak.size }.thenBy { it.resists.size + it.immune.size },
    )

    /** Types that hit someone for super-effective damage while nothing in the group resists them. */
    val unanswered: List<DefenseRow> get() = defense.filter { it.unanswered }.sortedByDescending { it.weak.size }

    /** True when the game data has no type chart, so nothing here can be trusted. */
    val noChart: Boolean get() = members.isNotEmpty() && defense.all { row -> row.cells.all { it.multiplier == 1.0 } }
}

object TeamAnalysis {
    /** Team members, plus the box when [includeBox]. Each is a living Pokémon with a species the data knows. */
    fun members(run: Run, data: GameData, includeBox: Boolean): List<Member> {
        val teamKeys = run.team.toSet()
        val ordered = run.team.mapNotNull(run::encounter) + if (includeBox) Party.box(run) else emptyList()
        return ordered.mapNotNull { member(it, data, it.slotKey in teamKeys) }
    }

    fun member(e: Encounter, data: GameData, onTeam: Boolean): Member? {
        val species = e.speciesId?.let(data::species) ?: return null
        if (!e.isAvailable) return null
        return Member(
            slotKey = e.slotKey,
            species = species,
            nickname = e.nickname,
            level = e.level ?: e.metLevel,
            nature = e.nature,
            ability = e.ability ?: species.abilities.singleOrNull(),
            moves = e.moves.mapNotNull(data::move),
            onTeam = onTeam,
        )
    }

    fun analyse(members: List<Member>, data: GameData): TeamReport {
        val types = data.types
        val defense = types.map { attack -> DefenseRow(attack, members.map { DefenseCell(it, Matchups.incoming(data, attack, it)) }) }
        val coverage = types.map { target ->
            CoverageRow(target, members.filter { m -> m.attackTypes.any { Gen3.effectiveness(data, it, listOf(target)) >= 2.0 } })
        }
        return TeamReport(members, defense, coverage)
    }
}
