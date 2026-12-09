package com.twentygx.tgxlocke.domain.logic

import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

/** How the journal writes a timestamp: "Today, 14:32", "Yesterday, 09:10", "3 Dec, 21:05". */
object JournalTime {
    private val clock = DateTimeFormatter.ofPattern("HH:mm", Locale.getDefault())
    private val day = DateTimeFormatter.ofPattern("d MMM", Locale.getDefault())
    private val dayWithYear = DateTimeFormatter.ofPattern("d MMM yyyy", Locale.getDefault())

    fun stamp(at: Long, now: Long, zone: ZoneId = ZoneId.systemDefault()): String {
        if (at <= 0) return ""
        val moment = Instant.ofEpochMilli(at).atZone(zone)
        val today = Instant.ofEpochMilli(now).atZone(zone).toLocalDate()
        val date: LocalDate = moment.toLocalDate()
        val label = when {
            date == today -> "Today"
            date == today.minusDays(1) -> "Yesterday"
            date.year == today.year -> day.format(date)
            else -> dayWithYear.format(date)
        }
        return "$label, ${clock.format(moment)}"
    }

    /** A date range for an attempt: "3 Dec to 9 Dec", or one date when it fits in a day. */
    fun range(from: Long, to: Long, now: Long, zone: ZoneId = ZoneId.systemDefault()): String {
        if (from <= 0 || to <= 0) return ""
        val a = Instant.ofEpochMilli(from).atZone(zone).toLocalDate()
        val b = Instant.ofEpochMilli(to).atZone(zone).toLocalDate()
        val year = Instant.ofEpochMilli(now).atZone(zone).toLocalDate().year
        fun f(d: LocalDate) = if (d.year == year) day.format(d) else dayWithYear.format(d)
        return if (a == b) f(a) else "${f(a)} to ${f(b)}"
    }
}
