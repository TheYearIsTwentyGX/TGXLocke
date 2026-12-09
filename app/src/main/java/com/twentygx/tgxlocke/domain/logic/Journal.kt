package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.JournalEntry
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.domain.model.Run

/**
 * The run journal. Nothing here is typed in by the player: every entry is derived by
 * comparing a run before and after an edit, so any edit path (a sheet, the party tab, an
 * import) is journaled the same way, and undoing an edit rolls its entries back with it.
 */
object Journal {
    /** The entries [after] has that [before] did not, stamped [now]. [placeName] turns a slot key into the route's name for it. */
    fun diff(before: Run, after: Run, data: GameData, now: Long, placeName: (String) -> String? = { null }): List<JournalEntry> {
        val attempt = after.attempts
        if (after.attempts > before.attempts) {
            val record = after.attemptHistory.lastOrNull { it.number == before.attempts }
            return listOf(JournalEntry(now, JournalKind.ATTEMPT_ENDED, before.attempts, detail = record?.cause.orEmpty()))
        }
        val out = mutableListOf<JournalEntry>()
        val touched = mutableSetOf<String>()

        for (key in after.encounters.keys) {
            val was = before.encounters[key]
            val now1 = after.encounters.getValue(key)
            val species = now1.speciesId ?: continue
            val place = placeName(key).orEmpty()
            fun entry(kind: JournalKind, detail: String = "", cause: DeathCause? = null, toSpecies: String? = null) =
                JournalEntry(now, kind, attempt, key, species, toSpecies, now1.nickname, null, cause, place, detail)

            val wasAvailable = was?.isAvailable == true
            when {
                now1.status == EncounterStatus.DEAD && was?.status != EncounterStatus.DEAD -> {
                    touched += key
                    val death = now1.death
                    val foeSpecies = death?.opponentSpeciesId?.let(data::species)?.name
                    out += entry(JournalKind.DIED, death?.let { Epitaphs.how(it, foeSpecies) }.orEmpty(), death?.cause).copy(
                        place = death?.locationName?.takeIf { it.isNotBlank() } ?: place,
                        bossId = death?.bossId,
                    )
                }
                now1.status == EncounterStatus.MISSED && was?.status != EncounterStatus.MISSED -> { touched += key; out += entry(JournalKind.MISSED) }
                now1.status == EncounterStatus.TRASH && was?.status != EncounterStatus.TRASH -> { touched += key; out += entry(JournalKind.RELEASED) }
                now1.isAvailable && !wasAvailable -> { touched += key; out += entry(JournalKind.CAUGHT, now1.status?.label.orEmpty()) }
                now1.isAvailable && wasAvailable && was?.speciesId != now1.speciesId -> {
                    touched += key
                    val from = was?.speciesId
                    val evolved = from != null && data.species(from)?.evolutions?.any { it.to == species } == true
                    out += if (evolved) entry(JournalKind.EVOLVED, toSpecies = species).copy(speciesId = from, nickname = was?.nickname ?: now1.nickname)
                    else entry(JournalKind.CAUGHT, now1.status?.label.orEmpty())
                }
            }
        }

        for (id in after.victories.keys - before.victories.keys) {
            val v = after.victories.getValue(id)
            val names = v.teamSlotKeys.mapNotNull(after::encounter).mapNotNull { e -> e.speciesId?.let { e.nickname.ifBlank { data.species(it)?.name ?: it } } }
            out += JournalEntry(now, JournalKind.BOSS_BEATEN, attempt, bossId = id, detail = names.joinToString(", "))
        }
        for (id in before.victories.keys - after.victories.keys) {
            out += JournalEntry(now, JournalKind.BOSS_UNMARKED, attempt, bossId = id)
        }

        // A catch joins the team by itself, and a death leaves it by itself: those are not team changes.
        for (key in after.team - before.team.toSet()) {
            if (key in touched) continue
            val e = after.encounter(key) ?: continue
            out += teamEntry(JournalKind.TEAM_JOINED, e, now, attempt, placeName(key))
        }
        for (key in before.team - after.team.toSet()) {
            if (key in touched) continue
            val e = after.encounter(key) ?: continue // cleared encounters leave without a word
            if (!e.isAvailable) continue
            out += teamEntry(JournalKind.TEAM_LEFT, e, now, attempt, placeName(key))
        }
        return out
    }

    private fun teamEntry(kind: JournalKind, e: Encounter, now: Long, attempt: Int, place: String?) =
        JournalEntry(now, kind, attempt, e.slotKey, e.speciesId, null, e.nickname, place = place.orEmpty())

    /** [next] with the journal entries its change from [before] earned. Returns [next] untouched when nothing happened. */
    fun record(before: Run, next: Run, data: GameData, now: Long, placeName: (String) -> String? = { null }): Run {
        if (next.journal != before.journal) return next // the edit wrote its own entries
        val entries = diff(before, next, data, now, placeName)
        return if (entries.isEmpty()) next else next.copy(journal = next.journal + entries)
    }

    /** One Pokémon's story: the entries for its slot, oldest first. */
    fun about(run: Run, slotKey: String): List<JournalEntry> = run.journal.filter { it.slotKey == slotKey }

    /** The opening entry of a run, or of a new attempt. */
    fun started(run: Run, data: GameData, now: Long): JournalEntry {
        val starter = run.starter?.let(data::species)?.name
        return JournalEntry(
            at = now,
            kind = JournalKind.RUN_STARTED,
            attempt = run.attempts,
            speciesId = run.starter,
            detail = if (starter != null) "Starter: $starter" else "",
        )
    }

    /**
     * A timeline for a run saved before the journal existed, rebuilt from what the run kept:
     * when each Pokémon was last touched, when each death and boss win happened.
     */
    fun backfill(run: Run): List<JournalEntry> {
        val out = mutableListOf(JournalEntry(run.createdAt, JournalKind.RUN_STARTED, 1, speciesId = run.starter))
        for (e in run.encounters.values) {
            val species = e.speciesId ?: continue
            val kind = when (e.status) {
                EncounterStatus.DEAD -> JournalKind.DIED
                EncounterStatus.MISSED -> JournalKind.MISSED
                EncounterStatus.TRASH -> JournalKind.RELEASED
                EncounterStatus.CAPTURED, EncounterStatus.RECEIVED, EncounterStatus.SHINY, EncounterStatus.TRADED -> JournalKind.CAUGHT
                null -> continue
            }
            val at = if (kind == JournalKind.DIED) e.death?.at?.takeIf { it > 0 } ?: e.updatedAt else e.updatedAt
            out += JournalEntry(
                at = at, kind = kind, attempt = run.attempts, slotKey = e.slotKey, speciesId = species, nickname = e.nickname,
                cause = e.death?.cause, bossId = e.death?.bossId, place = e.death?.locationName.orEmpty(),
                detail = if (kind == JournalKind.CAUGHT) e.status?.label.orEmpty() else e.death?.let { Epitaphs.how(it, null) }.orEmpty(),
            )
        }
        for (v in run.victories.values) out += JournalEntry(v.at, JournalKind.BOSS_BEATEN, run.attempts, bossId = v.bossId)
        return out.sortedBy { it.at }
    }

    /** One line for an entry, in the player's words. Names resolve against [data]. */
    fun describe(e: JournalEntry, data: GameData): String {
        fun mon(id: String?, nick: String): String {
            val name = id?.let { data.species(it)?.name ?: GameData.prettify(it) } ?: "A Pokémon"
            return if (nick.isNotBlank() && !nick.equals(name, ignoreCase = true)) "$nick the $name" else name
        }
        val boss = e.bossId?.let { data.boss(it)?.name ?: GameData.prettify(it) }
        return when (e.kind) {
            JournalKind.RUN_STARTED -> if (e.attempt > 1) "Attempt ${e.attempt} begins" else "Run started"
            JournalKind.CAUGHT -> when (e.detail) {
                "Received" -> "Received ${mon(e.speciesId, e.nickname)}"
                "Traded" -> "Got ${mon(e.speciesId, e.nickname)} in a trade"
                "Shiny" -> "Found a shiny ${mon(e.speciesId, e.nickname)}"
                else -> "Caught ${mon(e.speciesId, e.nickname)}"
            }
            JournalKind.MISSED -> "Missed ${mon(e.speciesId, e.nickname)}"
            JournalKind.RELEASED -> "Released ${mon(e.speciesId, e.nickname)}"
            JournalKind.DIED -> "${mon(e.speciesId, e.nickname)} died"
            JournalKind.EVOLVED -> "${mon(e.speciesId, e.nickname)} evolved into ${e.toSpeciesId?.let { data.species(it)?.name ?: GameData.prettify(it) } ?: "something new"}"
            JournalKind.BOSS_BEATEN -> "Beat ${boss ?: "a boss"}"
            JournalKind.BOSS_UNMARKED -> "Took back the win over ${boss ?: "a boss"}"
            JournalKind.TEAM_JOINED -> "${mon(e.speciesId, e.nickname)} joined the team"
            JournalKind.TEAM_LEFT -> "${mon(e.speciesId, e.nickname)} moved to the box"
            JournalKind.ATTEMPT_ENDED -> "Attempt ${e.attempt} ended"
            JournalKind.IMPORTED -> e.detail.ifBlank { "Imported" }
        }
    }
}
