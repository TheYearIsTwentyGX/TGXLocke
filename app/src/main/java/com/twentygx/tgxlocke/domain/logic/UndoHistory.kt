package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map

/** One undoable edit: the run before and after it. */
data class UndoStep(val label: String, val before: Run, val after: Run)

/**
 * The last few edits of each run, in memory only. An undo restores the run as it was before
 * the edit, but only while the run is still exactly as that edit left it, so it can never
 * quietly throw away a later change made somewhere else.
 */
class UndoHistory(private val limit: Int = 20) {
    private val steps = HashMap<String, ArrayDeque<UndoStep>>()
    private val labels = MutableStateFlow<Map<String, String>>(emptyMap())

    /** The label of the edit [undo] would take back for [runId], or null when there is none. */
    fun top(runId: String): Flow<String?> = labels.map { it[runId] }.distinctUntilChanged()

    @Synchronized
    fun push(step: UndoStep) {
        val deque = steps.getOrPut(step.before.id) { ArrayDeque() }
        deque.addLast(step)
        while (deque.size > limit) deque.removeFirst()
        publish(step.before.id)
    }

    @Synchronized
    fun peek(runId: String): UndoStep? = steps[runId]?.lastOrNull()

    /**
     * Pops the latest step for [current]'s run and returns the run to restore, or null when there
     * is nothing to undo or the run has moved on since. A stale step is dropped.
     */
    @Synchronized
    fun undo(current: Run): Run? {
        val deque = steps[current.id] ?: return null
        val step = deque.removeLastOrNull() ?: return null
        publish(current.id)
        return if (step.after == current) step.before else null
    }

    @Synchronized
    fun clear(runId: String) {
        steps.remove(runId)
        publish(runId)
    }

    private fun publish(runId: String) {
        val label = steps[runId]?.lastOrNull()?.label
        labels.value = if (label == null) labels.value - runId else labels.value + (runId to label)
    }
}
