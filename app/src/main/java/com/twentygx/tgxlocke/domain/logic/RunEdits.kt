package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Boss
import com.twentygx.tgxlocke.domain.model.BossVictory
import com.twentygx.tgxlocke.domain.model.CustomLocation
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.Evolution
import com.twentygx.tgxlocke.domain.model.EvolutionMethod
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Requirement
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.SubAreaMode

/** The outcome of an edit the rules may refuse. */
sealed interface Edit {
    data class Ok(val run: Run) : Edit
    data class Rejected(val reason: String) : Edit
}

/** Team and box management. The team is an ordered list of slot keys. */
object Party {
    const val MAX = 6

    fun addToTeam(run: Run, key: String): Edit {
        val encounter = run.encounter(key)
        return when {
            key in run.team -> Edit.Ok(run)
            encounter == null || !encounter.isAvailable -> Edit.Rejected("Only a Pokémon you have can join the team.")
            run.team.size >= MAX -> Edit.Rejected("The team is full. Move one to the box first.")
            else -> Edit.Ok(run.copy(team = run.team + key))
        }
    }

    fun removeFromTeam(run: Run, key: String): Run = run.copy(team = run.team - key)

    /** Puts [boxKey] where [teamKey] was and sends [teamKey] to the box. */
    fun swap(run: Run, teamKey: String, boxKey: String): Edit {
        val incoming = run.encounter(boxKey)
        return when {
            teamKey !in run.team -> Edit.Rejected("That Pokémon is not on the team.")
            incoming == null || !incoming.isAvailable -> Edit.Rejected("Only a Pokémon you have can join the team.")
            else -> Edit.Ok(run.copy(team = run.team.map { if (it == teamKey) boxKey else it }))
        }
    }

    fun move(run: Run, key: String, toIndex: Int): Run {
        if (key !in run.team) return run
        val list = run.team.toMutableList()
        list.remove(key)
        list.add(toIndex.coerceIn(0, list.size), key)
        return run.copy(team = list)
    }

    /** Available Pokémon not on the team, newest first. */
    fun box(run: Run): List<Encounter> = run.encounters.values
        .filter { it.isAvailable && it.slotKey !in run.team }
        .sortedByDescending { it.updatedAt }

    fun graveyard(run: Run): List<Encounter> = run.encounters.values
        .filter { it.status == EncounterStatus.DEAD && it.speciesId != null }
        .sortedByDescending { it.death?.at ?: it.updatedAt }

    fun team(run: Run): List<Encounter> = run.team.mapNotNull { run.encounter(it) }
}

/** Edits to a run's encounters. Every function returns a new [Run]; none mutate. */
object EncounterEdits {
    private const val PERMADEATH = "Permadeath is on: a dead Pokémon stays dead."

    private fun locked(run: Run, key: String): Boolean =
        run.ruleset.permadeath && run.encounter(key)?.status == EncounterStatus.DEAD

    private fun Run.put(encounter: Encounter, now: Long): Run =
        copy(encounters = encounters + (encounter.slotKey to encounter.copy(updatedAt = now)), updatedAt = now)

    /**
     * The fast path: species and status in one go. An available Pokémon joins the team
     * when there is room, so the first six catches need no extra taps.
     */
    fun log(run: Run, key: String, speciesId: String, status: EncounterStatus?, now: Long, metLevel: Int? = null): Edit {
        if (locked(run, key)) return Edit.Rejected(PERMADEATH)
        val previous = run.encounter(key) ?: Encounter(key)
        val sameSpecies = previous.speciesId == speciesId
        val encounter = previous.copy(
            speciesId = speciesId,
            status = status,
            // A different species makes the old details meaningless.
            nickname = if (sameSpecies) previous.nickname else "",
            ability = if (sameSpecies) previous.ability else null,
            gender = if (sameSpecies) previous.gender else null,
            moves = if (sameSpecies) previous.moves else emptyList(),
            metLevel = if (sameSpecies) previous.metLevel ?: metLevel else metLevel,
            level = if (sameSpecies) previous.level ?: metLevel else metLevel,
        )
        var next = run.put(encounter, now)
        next = if (encounter.isAvailable) {
            (Party.addToTeam(next, key) as? Edit.Ok)?.run ?: next
        } else {
            Party.removeFromTeam(next, key)
        }
        return Edit.Ok(next)
    }

    fun setStatus(run: Run, key: String, status: EncounterStatus?, now: Long): Edit {
        if (locked(run, key) && status != EncounterStatus.DEAD) return Edit.Rejected(PERMADEATH)
        val previous = run.encounter(key) ?: return Edit.Rejected("Pick a Pokémon first.")
        val encounter = previous.copy(status = status, death = if (status == EncounterStatus.DEAD) previous.death else null)
        val next = run.put(encounter, now)
        return Edit.Ok(if (encounter.isAvailable) next else Party.removeFromTeam(next, key))
    }

    /** Detail edits (nickname, nature, moves…). Species and status go through [log]/[setStatus]. */
    fun update(run: Run, key: String, now: Long, transform: (Encounter) -> Encounter): Edit {
        val previous = run.encounter(key) ?: return Edit.Rejected("Pick a Pokémon first.")
        val changed = transform(previous).copy(slotKey = key, speciesId = previous.speciesId, status = previous.status)
        return Edit.Ok(run.put(changed, now))
    }

    fun markDead(run: Run, key: String, death: Death, now: Long): Edit {
        val previous = run.encounter(key) ?: return Edit.Rejected("Pick a Pokémon first.")
        if (previous.speciesId == null) return Edit.Rejected("Pick a Pokémon first.")
        val encounter = previous.copy(status = EncounterStatus.DEAD, death = death.copy(at = now))
        return Edit.Ok(Party.removeFromTeam(run.put(encounter, now), key))
    }

    fun clear(run: Run, key: String, now: Long): Edit {
        if (locked(run, key)) return Edit.Rejected(PERMADEATH)
        return Edit.Ok(run.copy(encounters = run.encounters - key, team = run.team - key, updatedAt = now))
    }

    fun evolve(run: Run, key: String, toSpeciesId: String, now: Long): Edit {
        val previous = run.encounter(key) ?: return Edit.Rejected("Pick a Pokémon first.")
        if (!previous.isAvailable) return Edit.Rejected("Only a living Pokémon can evolve.")
        return Edit.Ok(run.put(previous.copy(speciesId = toSpeciesId, ability = null), now))
    }
}

data class EvolutionOption(val species: Species, val method: String, val blockedByNationalDex: Boolean)

object Evolutions {
    const val NATIONAL_DEX = "flag:national_dex"

    fun options(speciesId: String, run: Run, data: GameData): List<EvolutionOption> {
        val hasNationalDex = Gates.satisfied(Requirement(NATIONAL_DEX), run, data)
        return data.species(speciesId)?.evolutions.orEmpty().filter { it.possible }.mapNotNull { evo ->
            data.species(evo.to)?.let { EvolutionOption(it, describe(evo, data), evo.requiresNationalDex && !hasNationalDex) }
        }
    }

    fun describe(evo: Evolution, data: GameData): String = when (evo.method) {
        EvolutionMethod.LEVEL -> evo.item?.let { "Level up holding ${data.itemName(it)}" } ?: evo.level?.let { "Level $it" } ?: "Level up"
        EvolutionMethod.ITEM -> evo.item?.let(data::itemName) ?: "Item"
        EvolutionMethod.TRADE -> "Trade"
        EvolutionMethod.TRADE_ITEM -> "Trade holding ${evo.item?.let(data::itemName) ?: "an item"}"
        EvolutionMethod.FRIENDSHIP -> "Friendship"
        EvolutionMethod.BEAUTY -> "Beauty"
    }
}

/** Run-level edits: locations, bosses, rules, starter. */
object RunEdits {
    fun insertLocationAfter(run: Run, afterId: String?, name: String, newId: String, now: Long): Run =
        run.copy(customLocations = run.customLocations + CustomLocation(newId, name.trim(), afterId), updatedAt = now)

    fun renameLocation(run: Run, id: String, name: String, now: Long): Run {
        val trimmed = name.trim()
        return if (run.customLocations.any { it.id == id }) {
            run.copy(customLocations = run.customLocations.map { if (it.id == id) it.copy(name = trimmed) else it }, updatedAt = now)
        } else {
            run.copy(renamedLocations = run.renamedLocations + (id to trimmed), updatedAt = now)
        }
    }

    /** Hides a place (a location, or one area of it) and wipes its encounters. Custom places are deleted. */
    fun hidePlace(run: Run, place: RouteEntry.Place, now: Long): Run {
        val keys = place.slots.map { it.key }.toSet()
        return if (place.isCustom) {
            run.copy(
                customLocations = run.customLocations
                    .filter { it.id != place.id }
                    // Keep anything anchored to the deleted one in place.
                    .map { if (it.afterLocationId == place.id) it.copy(afterLocationId = run.customLocations.first { c -> c.id == place.id }.afterLocationId) else it },
                encounters = run.encounters - keys,
                team = run.team - keys,
                updatedAt = now,
            )
        } else {
            run.copy(
                hiddenLocationIds = run.hiddenLocationIds + place.id,
                encounters = run.encounters - keys,
                team = run.team - keys,
                updatedAt = now,
            )
        }
    }

    fun unhideAll(run: Run, now: Long): Run = run.copy(hiddenLocationIds = emptySet(), updatedAt = now)

    fun beatBoss(run: Run, bossId: String, now: Long): Run =
        run.copy(victories = run.victories + (bossId to BossVictory(bossId, run.team, now)), updatedAt = now)

    /** [beatBoss], and where the story is free, the line moves the boss up to where it was fought ([StoryOrder.afterVictory]). */
    fun beatBoss(run: Run, data: GameData, bossId: String, now: Long): Run =
        StoryOrder.afterVictory(beatBoss(run, bossId, now), data, bossId, now)

    fun unbeatBoss(run: Run, bossId: String, now: Long): Run =
        run.copy(victories = run.victories - bossId, updatedAt = now)

    fun setObtained(run: Run, requirementId: String, obtained: Boolean, now: Long): Run =
        run.copy(obtained = if (obtained) run.obtained + requirementId else run.obtained - requirementId, updatedAt = now)

    fun setRuleset(run: Run, ruleset: Ruleset, now: Long): Run = run.copy(ruleset = ruleset, updatedAt = now)

    fun setSubAreaMode(run: Run, groupId: String, mode: SubAreaMode?, now: Long): Run =
        run.copy(
            subAreaOverrides = if (mode == null || mode == run.ruleset.subAreas) run.subAreaOverrides - groupId
            else run.subAreaOverrides + (groupId to mode),
            updatedAt = now,
        )

    /** Changes the starter, which also switches which rival teams the run sees. */
    fun setStarter(run: Run, speciesId: String, data: GameData, now: Long): Edit {
        if (speciesId !in data.starters) return Edit.Rejected("That is not a starter in ${data.game.name}.")
        val starter = run.encounter(RouteBuilder.STARTER_KEY)
        if (starter?.status == EncounterStatus.DEAD && run.ruleset.permadeath) {
            return Edit.Ok(run.copy(starter = speciesId, updatedAt = now))
        }
        val logged = EncounterEdits.log(run, RouteBuilder.STARTER_KEY, speciesId, starter?.status ?: EncounterStatus.RECEIVED, now, metLevel = 5)
        return when (logged) {
            is Edit.Ok -> Edit.Ok(logged.run.copy(starter = speciesId))
            is Edit.Rejected -> logged
        }
    }

    /** Picks the player character, which switches which rival teams the run sees (Brendan's rival is May). */
    fun setPlayer(run: Run, playerId: String, data: GameData, now: Long): Edit {
        if (data.game.players.none { it.id == playerId }) return Edit.Rejected("${data.game.name} has no player called $playerId.")
        return Edit.Ok(run.copy(player = playerId, updatedAt = now))
    }

    /** Picks the rival's path, which switches which rival teams the run sees (Yellow: the rival's Eevee evolution). */
    fun setRivalPath(run: Run, pathId: String, data: GameData, now: Long): Edit {
        val paths = data.game.rivalPaths ?: return Edit.Rejected("${data.game.name} has no rival paths.")
        if (paths.options.none { it.id == pathId }) return Edit.Rejected("${data.game.name} has no rival path called $pathId.")
        return Edit.Ok(run.copy(rivalPath = pathId, updatedAt = now))
    }

    /** Picks which of a boss's alternate teams to prepare for; the damage calculator and Who to bring follow it. */
    fun pickTeam(run: Run, boss: Boss, index: Int, now: Long): Edit {
        val teams = boss.teamsFor(run)
        if (index !in teams.indices) return Edit.Rejected("${boss.name} has no team ${index + 1}.")
        val picks = if (index == 0) run.teamPicks - boss.id else run.teamPicks + (boss.id to index)
        return Edit.Ok(run.copy(teamPicks = picks, updatedAt = now))
    }

    fun newAttempt(run: Run, now: Long): Run = run.copy(attempts = run.attempts + 1, updatedAt = now)

    fun create(
        id: String,
        name: String,
        gameId: GameId,
        ruleset: Ruleset,
        starterSpeciesId: String?,
        data: GameData,
        now: Long,
        playerId: String? = null,
        rivalPathId: String? = null,
    ): Run {
        val player = playerId?.takeIf { p -> data.game.players.any { it.id == p } } ?: data.game.players.firstOrNull()?.id
        val paths = data.game.rivalPaths?.options.orEmpty()
        val rivalPath = rivalPathId?.takeIf { p -> paths.any { it.id == p } } ?: paths.firstOrNull()?.id
        val run = Run(
            id = id, name = name.trim().ifEmpty { "${data.game.name} Nuzlocke" }, gameId = gameId, ruleset = ruleset,
            player = player, rivalPath = rivalPath, createdAt = now, updatedAt = now,
        )
        val started = if (starterSpeciesId == null) run else (setStarter(run, starterSpeciesId, data, now) as? Edit.Ok)?.run ?: run
        return started.copy(journal = listOf(Journal.started(started, data, now)))
    }
}
