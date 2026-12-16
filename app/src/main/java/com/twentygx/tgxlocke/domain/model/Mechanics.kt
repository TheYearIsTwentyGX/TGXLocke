package com.twentygx.tgxlocke.domain.model

/**
 * How a game plays, as far as the tracker's rules care. Every rule in domain/logic that
 * differs between generations reads this instead of assuming Gen 3. A game's mechanics
 * resolve in layers (docs/multi-gen.md): [forGeneration], then its [VersionGroups] entry,
 * then a ROM hack's base game, then the game's own `game.json` `mechanics` block.
 */
data class Mechanics(
    val generation: Int,
    val statModel: StatModel,
    /** Abilities exist (Gen 3+, not Let's Go or Legends Arceus). */
    val abilities: Boolean,
    /** Natures exist (Gen 3+). */
    val natures: Boolean,
    /** Pokémon have genders (Gen 2+). */
    val genders: Boolean,
    /** Pokémon can hold items (Gen 2+, not Let's Go or Legends Arceus). */
    val heldItems: Boolean,
    val categorySplit: CategorySplit,
    /** Which canonical chart the game uses. Informational: the chart itself is data (`types.json`). */
    val typeChart: TypeChartEra,
    val damageFormula: DamageFormula,
    /** Critical hit multiplier: ×2 before Gen 6, ×1.5 after. Gen 1 doubles the level instead. */
    val critMultiplier: Double,
    /** Highest EV per stat (255, or 252 from Gen 6), or stat experience (65535) for DV games. */
    val maxEv: Int,
    /** Badge id that boosts each stat ×1.1 on the player's side (Gen 1–3); empty when none do. */
    val badgeBoosts: Map<Stat, String> = emptyMap(),
    /** Encounter condition dimensions the game has: `time`, `season`, `weather`, `swarm`, `radar`… */
    val encounterConditions: Set<String> = emptySet(),
    /** Smogon's generation code for its sets: `rby`, `gsc`, `adv`, `dpp`, `bw`, `xy`, `sm`, `ss`, `sv`. */
    val smogonGen: String? = null,
    /** Where breeding (and so egg moves) first becomes possible; null when the game has no breeding. */
    val breeding: Breeding? = null,
    /** Terastallization exists (Scarlet and Violet): a boss Pokémon may carry a Tera Type. */
    val terastal: Boolean = false,
) {
    /** The game has Poké Radar or dual-slot tables, which a ruleset may opt into ([Ruleset.radarAndDualSlot]). */
    val hasOptInConditions: Boolean get() = "radar" in encounterConditions || "dual_slot" in encounterConditions

    /** Physical or special, as this game decides it: by the move's type up to Gen 3, per move from Gen 4. */
    fun categoryOf(move: Move): MoveCategory = when {
        move.category == MoveCategory.STATUS -> MoveCategory.STATUS
        categorySplit == CategorySplit.PER_MOVE -> move.category
        isPhysicalType(move.type) -> MoveCategory.PHYSICAL
        else -> MoveCategory.SPECIAL
    }

    fun isPhysical(move: Move): Boolean = categoryOf(move) == MoveCategory.PHYSICAL

    /** "IVs"/"DVs", "EVs"/"Stat Exp": what the player's spreads are called in this game. */
    val ivLabel: String get() = if (statModel.usesDvs) "DVs" else "IVs"
    val evLabel: String get() = if (statModel.usesDvs) "Stat Exp" else "EVs"

    /** A stat's short name here: Gen 1's one Special is "Spc", whichever side of a move it's on. */
    fun statShort(stat: Stat): String =
        if (statModel == StatModel.GEN1_SPECIAL && (stat == Stat.SPA || stat == Stat.SPD)) "Spc" else stat.short

    /** A stat's full name here: Gen 1's one Special is "Special". */
    fun statLabel(stat: Stat): String =
        if (statModel == StatModel.GEN1_SPECIAL && (stat == Stat.SPA || stat == Stat.SPD)) "Special" else stat.label

    /** Highest IV (31) or DV (15). */
    val maxIv: Int get() = if (statModel.usesDvs) 15 else 31

    /** "Smogon RBY", "Smogon ADV", "Smogon DPP"… for labels. */
    val smogonLabel: String? get() = smogonGen?.let { "Smogon ${it.uppercase()}" }

    /** How this game splits physical and special, in words: for footnotes and notes. */
    val splitText: String get() = when (categorySplit) {
        CategorySplit.BY_TYPE -> "a move's type decides whether it is physical or special"
        CategorySplit.PER_MOVE -> "each move is physical or special on its own"
    }

    companion object {
        /** The types whose damaging moves are physical when the split is by type (Gen 1–3). */
        val PHYSICAL_TYPES: Set<PokemonType> = setOf(
            PokemonType.NORMAL, PokemonType.FIGHTING, PokemonType.FLYING, PokemonType.POISON, PokemonType.GROUND,
            PokemonType.ROCK, PokemonType.BUG, PokemonType.GHOST, PokemonType.STEEL,
        )

        fun isPhysicalType(type: PokemonType): Boolean = type in PHYSICAL_TYPES

        /** Mainline defaults for a generation; [VersionGroups] adds per-version-group details. */
        fun forGeneration(generation: Int): Mechanics = when {
            generation <= 1 -> Mechanics(
                generation = 1, statModel = StatModel.GEN1_SPECIAL,
                abilities = false, natures = false, genders = false, heldItems = false,
                categorySplit = CategorySplit.BY_TYPE, typeChart = TypeChartEra.GEN1, damageFormula = DamageFormula.GEN1,
                critMultiplier = 2.0, maxEv = 65535, smogonGen = "rby",
            )
            generation == 2 -> Mechanics(
                generation = 2, statModel = StatModel.GEN2_DV,
                abilities = false, natures = false, genders = true, heldItems = true,
                categorySplit = CategorySplit.BY_TYPE, typeChart = TypeChartEra.GEN2_5, damageFormula = DamageFormula.GEN2,
                critMultiplier = 2.0, maxEv = 65535, encounterConditions = setOf("time"), smogonGen = "gsc",
            )
            generation == 3 -> Mechanics(
                generation = 3, statModel = StatModel.MODERN,
                abilities = true, natures = true, genders = true, heldItems = true,
                categorySplit = CategorySplit.BY_TYPE, typeChart = TypeChartEra.GEN2_5, damageFormula = DamageFormula.GEN3,
                critMultiplier = 2.0, maxEv = 255, smogonGen = "adv",
            )
            generation == 4 -> forGeneration(3).copy(
                generation = 4, categorySplit = CategorySplit.PER_MOVE, damageFormula = DamageFormula.GEN4,
                encounterConditions = setOf("time"), smogonGen = "dpp",
            )
            generation == 5 -> forGeneration(4).copy(
                generation = 5, damageFormula = DamageFormula.GEN5,
                encounterConditions = setOf("season"), smogonGen = "bw",
            )
            else -> forGeneration(5).copy(
                generation = generation, typeChart = TypeChartEra.GEN6_PLUS, damageFormula = DamageFormula.GEN6_PLUS,
                critMultiplier = 1.5, maxEv = 252, encounterConditions = emptySet(),
                smogonGen = when (generation) { 6 -> "xy"; 7 -> "sm"; 8 -> "ss"; else -> "sv" },
            )
        }
    }
}

/** How stats are built from base stats. */
enum class StatModel {
    /** Gen 1: one Special stat, DVs (0–15) and stat experience. */
    GEN1_SPECIAL,

    /** Gen 2: Special Attack and Special Defense share a DV and stat experience. */
    GEN2_DV,

    /** Gen 3 on: IVs (0–31), EVs and natures. */
    MODERN,
    ;

    val usesDvs: Boolean get() = this != MODERN
}

enum class CategorySplit { BY_TYPE, PER_MOVE }

/** The three mainline type charts: Gen 1 (15 types), Gen 2–5 (adds Dark and Steel), Gen 6 on (adds Fairy). */
enum class TypeChartEra(val label: String) { GEN1("Gen 1"), GEN2_5("Gen 2–5"), GEN6_PLUS("Gen 6+") }

enum class DamageFormula { GEN1, GEN2, GEN3, GEN4, GEN5, GEN6_PLUS }

/** Where breeding opens: [label] reads "the Four Island Day-Care". */
data class Breeding(val locationId: String?, val label: String, val requires: List<Requirement> = emptyList())

/** `complete` is playable; `preview` is built but unverified; `coming_soon` is a registry entry with no data yet. */
enum class GameStatus { COMPLETE, PREVIEW, COMING_SOON }

/**
 * A ROM hack's provenance: its data is [base]'s plus patch files (docs/multi-gen.md). [mode] marks
 * an overlay that is one of the original game's own modes (Black 2's Challenge Mode), not a hack.
 */
data class HackInfo(
    val base: GameId,
    val version: String? = null,
    val url: String? = null,
    val credits: String? = null,
    val mode: Boolean = false,
)
