package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Run

/**
 * The version of the stored and exported run format. Bump it when a change needs more than
 * a defaulted field, and add its step to [toCurrent].
 *
 * - 1: encounters, team, wins, rules.
 * - 2: adds the run journal and the attempt archive. Older runs get a journal rebuilt from
 *   what they kept, and a placeholder for each attempt they went through.
 */
object RunMigrations {
    const val CURRENT = 2

    fun toCurrent(run: Run, from: Int): Run {
        var r = run
        if (from < 2) r = v1ToV2(r)
        return r
    }

    private fun v1ToV2(run: Run): Run = run.copy(
        journal = run.journal.ifEmpty { Journal.backfill(run) },
        attemptHistory = run.attemptHistory.ifEmpty { AttemptHistory.backfill(run) },
    )
}
