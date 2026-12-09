package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Run

enum class RouteFilter(val label: String) {
    ALL("All"),
    UPCOMING("Upcoming"),
    PLANNED("Planned"),
    MISSED("Missed"),
    BOSSES("Bosses"),
}

object RouteFilters {
    fun apply(
        entries: List<RouteEntry>,
        run: Run,
        data: GameData,
        filter: RouteFilter,
        bossGroup: BossGroup? = null,
        query: String = "",
    ): List<RouteEntry> {
        val q = query.trim()
        return entries.filter { entry ->
            val passesFilter = when (entry) {
                is RouteEntry.Place -> when (filter) {
                    RouteFilter.ALL -> true
                    RouteFilter.UPCOMING -> entry.slots.any { run.encounter(it.key)?.status == null }
                    RouteFilter.PLANNED -> entry.slots.any { run.encounter(it.key)?.isPlanned == true }
                    RouteFilter.MISSED -> entry.slots.any { run.encounter(it.key)?.status == EncounterStatus.MISSED }
                    RouteFilter.BOSSES -> false
                }
                is RouteEntry.BossStop -> when (filter) {
                    RouteFilter.ALL -> true
                    RouteFilter.UPCOMING -> entry.boss.id !in run.victories
                    RouteFilter.BOSSES -> bossGroup == null || entry.boss.group == bossGroup
                    RouteFilter.PLANNED, RouteFilter.MISSED -> false
                }
            }
            passesFilter && (q.isEmpty() || matches(entry, run, data, q))
        }
    }

    private fun matches(entry: RouteEntry, run: Run, data: GameData, q: String): Boolean = when (entry) {
        is RouteEntry.BossStop -> entry.boss.name.contains(q, true) || data.bossSubtitle(entry.boss).contains(q, true)
        is RouteEntry.Place -> entry.name.contains(q, true) || entry.slots.any { slot ->
            val e = run.encounter(slot.key)
            e != null && (
                e.nickname.contains(q, true) ||
                    (e.speciesId?.let { data.species(it)?.name?.contains(q, true) } == true) ||
                    (e.status?.label?.contains(q, true) == true)
                )
        }
    }
}
