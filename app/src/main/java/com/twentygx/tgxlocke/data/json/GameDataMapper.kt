package com.twentygx.tgxlocke.data.json

import com.twentygx.tgxlocke.domain.model.Area
import com.twentygx.tgxlocke.domain.model.Breeding
import com.twentygx.tgxlocke.domain.model.CategorySplit
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.GameStatus
import com.twentygx.tgxlocke.domain.model.HackInfo
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.Stat
import com.twentygx.tgxlocke.domain.model.StatModel
import com.twentygx.tgxlocke.domain.model.TeamRule
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import com.twentygx.tgxlocke.domain.model.VersionGroups
import com.twentygx.tgxlocke.domain.model.Badge
import com.twentygx.tgxlocke.domain.model.BaseStats
import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.AlternateTeams
import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossPokemon
import com.twentygx.tgxlocke.domain.model.BossVariant
import com.twentygx.tgxlocke.domain.model.CompetitiveSet
import com.twentygx.tgxlocke.domain.model.EncounterMethod
import com.twentygx.tgxlocke.domain.model.Evolution
import com.twentygx.tgxlocke.domain.model.EvolutionMethod
import com.twentygx.tgxlocke.domain.model.FieldMove
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.PlayerCharacter
import com.twentygx.tgxlocke.domain.model.RivalPath
import com.twentygx.tgxlocke.domain.model.RivalPaths
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.GenderRule
import com.twentygx.tgxlocke.domain.model.Item
import com.twentygx.tgxlocke.domain.model.ItemLocation
import com.twentygx.tgxlocke.domain.model.ItemMethod
import com.twentygx.tgxlocke.domain.model.LearnMethod
import com.twentygx.tgxlocke.domain.model.LearnsetEntry
import com.twentygx.tgxlocke.domain.model.Location
import com.twentygx.tgxlocke.domain.model.LocationKind
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.SetRole
import com.twentygx.tgxlocke.domain.model.SpecialEncounter
import com.twentygx.tgxlocke.domain.model.SpecialPoolEntry
import com.twentygx.tgxlocke.domain.model.SpecialType
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.StoryFlag
import com.twentygx.tgxlocke.domain.model.TrainerInfo
import com.twentygx.tgxlocke.domain.model.Tutor
import com.twentygx.tgxlocke.domain.model.WildEncounter

/** Decoded files of one game, before mapping. */
internal class GameFiles(
    val game: GameFileDto,
    val types: TypesFileDto,
    val moves: MovesFileDto,
    val machines: MachinesFileDto,
    val abilities: AbilitiesFileDto,
    val species: SpeciesFileDto,
    val learnsets: LearnsetsFileDto,
    val tutors: TutorsFileDto,
    val locations: LocationsFileDto,
    val encounters: EncountersFileDto,
    val specials: SpecialsFileDto,
    val items: ItemsFileDto,
    val itemLocations: ItemLocationsFileDto,
    val trainers: TrainersFileDto,
    val bosses: BossesFileDto,
    val sets: SetsFileDto = SetsFileDto(),
)

/** Data that breaks the contract: a dangling id, an unknown enum value. */
class GameDataException(message: String) : IllegalStateException(message)

/** `Pokémon FireRed` → `FireRed`. */
internal fun shortName(full: String) = full.removePrefix("Pokémon ").trim()

/** Maps the contract's JSON (docs/data-schema.md) onto domain/model. Pure. */
internal object GameDataMapper {
    /** [names]: game id → short name, for the paired version's name. */
    fun map(f: GameFiles, names: Map<String, String> = emptyMap()): GameData {
        val g = f.game
        val machines = f.machines.machines.associate { it.item to it.move }
        val moves = f.moves.moves.mapNotNull { move(it) }
        val moveNames = moves.associate { it.id to it.name }
        val flags = g.storyFlags.map { StoryFlag(it.id, it.name, it.implies, it.unobtainable, it.description) }
        // Tokens of flags normal play cannot reach: tables behind them (Altering Cave's
        // Mystery Gift sets) are not encounters a run can have.
        val unreachable = flags.filter { it.unobtainable }.map { "flag:${it.id}" }.toSet()
        val trainers = f.trainers.trainers.associateBy { it.id }

        return GameData(
            game = game(g).copy(counterpartName = g.counterpart?.let { names[it] ?: GameData.prettify(it) }, gameNames = names),
            species = f.species.species.map(::species),
            moves = moves,
            learnsets = f.learnsets.learnsets.mapValues { (_, l) -> learnset(l, machines) },
            locations = locations(f, unreachable),
            specials = f.specials.specials.map(::special),
            bosses = f.bosses.bosses.map { boss(it, trainers) },
            badges = g.badges.map { Badge(it.id, it.num, it.name, it.boss) },
            fieldMoves = g.fieldMoves.map { (id, fm) -> FieldMove(id, moveNames[id] ?: GameData.prettify(id), fm.requires.map(::Requirement)) },
            storyFlags = flags,
            itemNames = f.items.items.associate { it.id to it.name },
            abilityNames = f.abilities.abilities.associate { it.id to it.name },
            areaNames = f.locations.locations.flatMap { it.areas }.associate { it.id to it.name },
            machines = machines,
            itemLocations = f.itemLocations.itemLocations.map(::itemLocation),
            starters = g.starters,
            items = f.items.items.map { Item(it.id, it.name, it.pocket, it.price, it.keyItem, it.description, it.machine?.move, it.unlocks) },
            tutors = f.tutors.tutors.map { Tutor(it.move, it.location, it.area, it.requires.map(::Requirement), it.oneTime, it.species, it.notes) },
            typeChart = typeChart(f.types),
            abilityDescriptions = f.abilities.abilities.mapNotNull { a -> a.description?.let { a.id to it } }.toMap(),
            trainers = f.trainers.trainers.mapNotNull(::trainerInfo),
            regionNames = f.locations.regions.associate { it.id to it.name },
            competitiveSets = f.sets.species.mapValues { (id, sets) -> sets.map { competitiveSet(it, id) } },
        )
    }

    /** The registry entry for a `game.json`: status, version group and resolved mechanics. */
    fun game(g: GameFileDto): Game {
        val versionGroup = g.versionGroup ?: VersionGroups.forGame(g.id)?.id
            ?: g.hack?.base?.let { VersionGroups.forGame(it)?.id }
        val defaults = VersionGroups.mechanicsFor(versionGroup, g.generation)
        return Game(
            id = GameId(g.id),
            name = shortName(g.name),
            region = g.region,
            generation = g.generation,
            status = enumOf<GameStatus>(g.status, "game ${g.id}"),
            versionGroup = versionGroup,
            mechanics = g.mechanics?.let { mechanics(defaults, it, g.id) } ?: defaults,
            hack = g.hack?.let { HackInfo(GameId(it.base), it.version, it.url, it.credits, it.mode) },
            evilTeam = g.evilTeam ?: "Team Rocket",
            counterpart = g.counterpart?.let(::GameId),
            players = g.players.map { PlayerCharacter(it.id, it.name) },
            rivalPaths = g.rivalPaths?.let { r -> RivalPaths(r.name, r.description, r.options.map { RivalPath(it.id, it.name, it.description) }) },
            ruleHints = g.ruleHints,
            freeOrder = g.freeOrder,
        )
    }

    /** Applies a `mechanics` block over [base]: each field present replaces the default. */
    fun mechanics(base: Mechanics, m: MechanicsDto, where: String): Mechanics {
        val at = "mechanics of $where"
        return base.copy(
            statModel = m.statModel?.let { enumOf<StatModel>(it, at) } ?: base.statModel,
            abilities = m.abilities ?: base.abilities,
            natures = m.natures ?: base.natures,
            genders = m.genders ?: base.genders,
            heldItems = m.heldItems ?: base.heldItems,
            categorySplit = m.categorySplit?.let { enumOf<CategorySplit>(it, at) } ?: base.categorySplit,
            typeChart = m.typeChart?.let { enumOf<TypeChartEra>(it, at) } ?: base.typeChart,
            damageFormula = m.damageFormula?.let { enumOf<DamageFormula>(it, at) } ?: base.damageFormula,
            critMultiplier = m.critMultiplier ?: base.critMultiplier,
            maxEv = m.maxEv ?: base.maxEv,
            badgeBoosts = m.badgeBoosts?.mapKeys { (stat, _) -> Stat.fromId(stat) ?: throw GameDataException("Unknown stat $stat in $at") }
                ?: base.badgeBoosts,
            encounterConditions = m.encounterConditions?.toSet() ?: base.encounterConditions,
            smogonGen = m.smogonGen ?: base.smogonGen,
            breeding = m.breeding?.let { Breeding(it.location, it.label, it.requires.map(::Requirement)) } ?: base.breeding,
        )
    }

    private fun competitiveSet(s: SetDto, speciesId: String) = CompetitiveSet(
        format = s.format,
        name = s.name,
        role = enumOf<SetRole>(s.role, "set ${s.name} of $speciesId"),
        moves = s.moves,
        items = s.items,
        abilities = s.abilities,
        natures = s.natures,
        evs = s.evs,
    )

    private fun species(s: SpeciesDto) = Species(
        id = s.id,
        dex = s.dex,
        name = s.name,
        types = s.types.map { type(it, "species ${s.id}") },
        family = s.family,
        abilities = s.abilities,
        hiddenAbility = s.hiddenAbility,
        evolutions = s.evolutions.map { e ->
            Evolution(
                to = e.to,
                method = enumOf<EvolutionMethod>(e.method, "evolution of ${s.id}"),
                level = e.level,
                item = e.item,
                requiresNationalDex = e.requiresNationalDex,
                possible = e.possible,
                condition = e.condition,
            )
        },
        gender = GenderRule.fromFemalePercent(s.femalePercent),
        baseStats = s.baseStats?.let { BaseStats(it.hp, it.atk, it.def, it.spa, it.spd, it.spe) },
        evolvesFrom = s.evolvesFrom,
        frontSprite = s.sprites?.front,
        iconSprite = s.sprites?.icon,
        catchRate = s.catchRate,
        growthRate = s.growthRate,
        eggGroups = s.eggGroups,
        evYield = s.evYield,
        versionExclusive = s.versionExclusive,
        obtainable = s.obtainable,
        pokemondbUrl = s.pokemondbUrl,
    )

    /**
     * The `mystery` (???) type has no [PokemonType]. Its only move is Curse, a status
     * move, so the type is shown and never computed with; it is drawn as Ghost, Curse's
     * type from Gen 5 on. Moves of other unknown types are dropped.
     */
    private fun move(m: MoveDto): Move? {
        val type = PokemonType.fromId(m.type) ?: (if (m.type == "mystery") PokemonType.GHOST else return null)
        val category = enumOf<MoveCategory>(m.category, "move ${m.id}")
        return Move(
            id = m.id,
            name = m.name,
            type = type,
            category = category,
            power = m.power.takeIf { it > 0 },
            accuracy = m.accuracy.takeIf { it > 0 },
            pp = m.pp,
            priority = m.priority,
            effectChance = m.effectChance,
            effect = m.effect,
            description = m.description,
        )
    }

    private fun learnset(l: LearnsetDto, machines: Map<String, String>): List<LearnsetEntry> =
        l.levelUp.map { (level, move) -> LearnsetEntry(move.content, LearnMethod.LEVEL_UP, level.content.toInt()) } +
            l.machines.map { tm -> LearnsetEntry(machines[tm] ?: throw GameDataException("Unknown machine $tm"), LearnMethod.MACHINE) } +
            (l.tutor + l.specialTutor).map { LearnsetEntry(it, LearnMethod.TUTOR) } +
            l.egg.map { LearnsetEntry(it, LearnMethod.EGG) }

    private fun locations(f: GameFiles, unreachable: Set<String>): List<Location> {
        // Wild entries per area. A species' gate is its method's, plus the table's, plus
        // the area's own (Seafoam B3F needs Strength); the location's gate stays on the Location.
        val areaGates = f.locations.locations.flatMap { it.areas }.associate { it.id to it.requires }
        val notesByArea = f.encounters.encounters
            .filter { t -> t.requires.none { it in unreachable } }
            .groupBy { it.area }
            .mapValues { (_, tables) -> tables.mapNotNull { it.notes }.distinct() }
        val wildByArea = f.encounters.encounters
            .filter { t -> t.requires.none { it in unreachable } }
            .groupBy { it.area }
            .mapValues { (area, tables) ->
                tables.flatMap { t ->
                    t.methods.flatMap { m ->
                        val method = EncounterMethod.fromId(m.method)
                        val gate = (m.requires + t.requires + areaGates[area].orEmpty()).distinct().map(::Requirement)
                        // A table variant other than the default is one more condition: its rates are a table of their own.
                        val conditions = m.conditions + listOfNotNull(t.variant.takeIf { it != "default" }?.let { "variant:$it" })
                        m.species.map { WildEncounter(it.species, method, it.rate, it.minLevel, it.maxLevel, gate, conditions, m.notes, m.approximate || t.approximate) }
                    }
                }
            }
        return f.locations.locations.map { l ->
            val areasById = l.areas.associateBy { it.id }
            Location(
                id = l.id,
                name = l.name,
                order = l.order,
                kind = LocationKind.entries.firstOrNull { it.name.equals(l.kind, ignoreCase = true) } ?: LocationKind.OTHER,
                region = l.region,
                areas = l.encounterAreas.map { id ->
                    val a = areasById[id]
                    Area(id, a?.name ?: GameData.prettify(id), wildByArea[id].orEmpty(), a?.requires.orEmpty().map(::Requirement), notesByArea[id].orEmpty())
                },
                requires = l.requires.map(::Requirement),
                postgame = l.postgame,
            )
        }
    }

    private fun special(s: SpecialDto) = SpecialEncounter(
        id = s.id,
        // Kinds later games add (raids, overworld legendaries…) play like a static until the app knows them.
        type = SpecialType.entries.firstOrNull { it.name.equals(s.type, ignoreCase = true) } ?: SpecialType.STATIC,
        name = s.name,
        locationId = s.location,
        areaId = s.area,
        speciesOptions = s.species?.let(::listOf) ?: s.speciesOptions,
        level = s.level,
        choiceGroup = s.choiceGroup,
        requires = s.requires.map(::Requirement),
        notes = s.notes,
        requestedSpecies = s.requestedSpecies,
        uncatchable = s.uncatchable,
        eventOnly = s.eventOnly,
        pool = s.pool.map { SpecialPoolEntry(it.species, it.rate, it.minLevel, it.maxLevel) },
    )

    private fun boss(b: BossDto, trainers: Map<String, TrainerDto>) = Boss(
        id = b.id,
        name = b.name,
        group = BossGroup.fromId(b.kind) ?: throw GameDataException("Unknown boss kind ${b.kind} on ${b.id}"),
        locationId = b.location,
        order = b.order,
        variants = b.variants.map { v ->
            val t = trainers[v.trainer] ?: throw GameDataException("Boss ${b.id} names missing trainer ${v.trainer}")
            BossVariant(
                playerStarter = v.playerStarter,
                player = v.player,
                rivalPath = v.rivalPath,
                label = v.label,
                party = t.party.map { p ->
                    BossPokemon(p.species, p.level, p.moves, p.ability, p.heldItem, p.nature, p.gender, p.iv, p.teraType?.let(PokemonType::fromId))
                },
                trainerId = t.id,
                items = t.items,
                doubleBattle = t.doubleBattle,
            )
        },
        badge = b.badge,
        optional = b.optional,
        postgame = b.postgame,
        rematch = b.rematch,
        enforcedLevelCap = b.enforcedLevelCap,
        nzsav = b.nzsav,
        alternates = b.alternateTeams?.let { AlternateTeams(TeamRule.fromId(it.rule), it.note) },
        requires = b.requires.map(::Requirement),
        beforeGym = b.beforeGym,
        notes = (listOfNotNull(b.notes) + b.variants.mapNotNull { trainers[it.trainer]?.notes }).distinct(),
    )

    /** A trainer without a location cannot be listed on a place, so it is skipped. */
    private fun trainerInfo(t: TrainerDto): TrainerInfo? = t.location?.let {
        TrainerInfo(t.id, t.name, t.className, it, t.maxLevel, t.party.size, t.isBoss, t.doubleBattle)
    }

    private fun itemLocation(i: ItemLocationDto) = ItemLocation(
        itemId = i.item,
        locationId = i.location,
        method = enumOf<ItemMethod>(i.method, "item location of ${i.item}"),
        requires = i.requires.map(::Requirement),
        hint = i.hint,
        areaId = i.area,
        quantity = i.quantity,
        price = i.price ?: i.coins,
        chancePercent = i.chancePercent,
        notes = i.notes,
    )

    private fun typeChart(t: TypesFileDto): Map<PokemonType, Map<PokemonType, Double>> =
        t.chart.mapNotNull { (atk, row) ->
            val a = PokemonType.fromId(atk) ?: return@mapNotNull null
            a to row.mapNotNull { (def, x) -> PokemonType.fromId(def)?.let { it to x } }.toMap()
        }.toMap()

    private fun type(id: String, where: String) = PokemonType.fromId(id) ?: throw GameDataException("Unknown type $id on $where")

    private inline fun <reified E : Enum<E>> enumOf(id: String, where: String): E =
        enumValues<E>().firstOrNull { it.name.equals(id, ignoreCase = true) }
            ?: throw GameDataException("Unknown ${E::class.simpleName} '$id' on $where")
}
