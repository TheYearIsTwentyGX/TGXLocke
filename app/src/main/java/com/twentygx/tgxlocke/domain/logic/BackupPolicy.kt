package com.twentygx.tgxlocke.domain.logic

import kotlinx.serialization.Serializable

@Serializable
enum class BackupReason(val label: String) {
    AUTO("Automatic"),
    MANUAL("Saved by you"),
    BEFORE_RESTORE("Before a restore"),
    BEFORE_DELETE("Before a run was deleted"),
    BEFORE_IMPORT("Before an import"),
}

/** A snapshot on disk, as the restore screen lists it. */
data class BackupInfo(
    val id: String,
    val createdAt: Long,
    val reason: BackupReason,
    val runs: List<BackupRunInfo>,
)

data class BackupRunInfo(val id: String, val name: String, val updatedAt: Long = 0, val attempts: Int = 1, val encounters: Int = 0)

/** When to snapshot and how many to keep. */
object BackupPolicy {
    const val KEEP = 10

    /** While you play, at most one automatic snapshot this often. */
    const val MIN_GAP_MS = 20L * 60 * 1000

    /** Quiet time after the last change before an automatic snapshot is taken. */
    const val SETTLE_MS = 30L * 1000

    fun shouldAutoSnapshot(lastSnapshotAt: Long?, now: Long, changedSinceLast: Boolean): Boolean =
        changedSinceLast && (lastSnapshotAt == null || now - lastSnapshotAt >= MIN_GAP_MS)

    /** The snapshots to delete so only the newest [KEEP] stay. */
    fun toPrune(all: List<BackupInfo>): List<BackupInfo> = all.sortedByDescending { it.createdAt }.drop(KEEP)
}
