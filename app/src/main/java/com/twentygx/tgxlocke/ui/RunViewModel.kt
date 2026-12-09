package com.twentygx.tgxlocke.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.twentygx.tgxlocke.di.AppContainer
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.EncounterLockout
import com.twentygx.tgxlocke.domain.logic.LockoutAnalysis
import com.twentygx.tgxlocke.domain.logic.Journal
import com.twentygx.tgxlocke.domain.logic.LevelCap
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.QuickLevel
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.logic.UndoStep
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.filterNotNull
import kotlinx.coroutines.flow.mapLatest
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

/** Everything a run's screens draw, derived once per change of the stored run. */
data class RunState(
    val run: Run,
    val data: GameData,
    val route: List<RouteEntry>,
    val placesByKey: Map<String, RouteEntry.Place>,
    val nextCap: LevelCap?,
) {
    /** What each catch would cost the rest of the run; computed on first use, under a millisecond. */
    val lockout: LockoutAnalysis by lazy { EncounterLockout.analyse(run, data, route) }

    /** A slot as a sentence names it: "Route 9", "Route 6 (Old Rod)". */
    fun slotName(slotKey: String): String = EncounterLockout.slotName(slotKey, placesByKey)

    fun placeName(slotKey: String): String =
        placesByKey[slotKey]?.name ?: run.customLocations.firstOrNull { it.id == slotKey }?.name ?: "Unknown place"
}

@OptIn(ExperimentalCoroutinesApi::class)
class RunViewModel(private val runId: String, private val container: AppContainer) : ViewModel() {
    private var cachedData: GameData? = null

    val state: StateFlow<RunState?> = container.runs.run(runId)
        .filterNotNull()
        .mapLatest { run ->
            val data = cachedData?.takeIf { it.game.id == run.gameId } ?: container.gameData.load(run.gameId).also { cachedData = it }
            val route = RouteBuilder.build(run, data)
            RunState(run, data, route, RouteBuilder.placesBySlotKey(route), LevelCaps.next(run, data))
        }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    private val _messages = MutableSharedFlow<String>(extraBufferCapacity = 4)
    /** Rule refusals and confirmations, shown as a snackbar. */
    val messages: SharedFlow<String> = _messages.asSharedFlow()

    private val _stamped = MutableStateFlow<String?>(null)
    /** The slot key just logged, so its node can play the stamp. */
    val stamped: StateFlow<String?> = _stamped.asStateFlow()

    private val _undoOffers = MutableSharedFlow<String>(extraBufferCapacity = 4)
    /** One label per edit that changed the run, for a snackbar with an Undo button. */
    val undoOffers: SharedFlow<String> = _undoOffers.asSharedFlow()

    /** The edit Undo would take back, for screens that show a standing Undo. */
    val undoLabel: Flow<String?> = container.undo.top(runId)

    /**
     * An edit the rules may refuse; a refusal becomes a message and changes nothing. An accepted
     * edit is journaled, remembered for undo and offered back to the player.
     */
    fun edit(stampKey: String? = null, label: ((before: Run) -> String)? = null, block: (Run, Long) -> Edit) {
        viewModelScope.launch {
            var rejection: String? = null
            var step: UndoStep? = null
            val now = container.clock()
            val current = state.value
            container.runs.update(runId) { run ->
                when (val result = block(run, now)) {
                    is Edit.Ok -> {
                        val next = current?.let { s -> Journal.record(run, result.run, s.data, now) { s.placesByKey[it]?.name } } ?: result.run
                        if (next != run) step = UndoStep(label?.invoke(run) ?: undoLabel(run, next, current?.data), run, next)
                        next
                    }
                    is Edit.Rejected -> {
                        rejection = result.reason
                        run
                    }
                }
            }
            step?.let {
                container.undo.push(it)
                _undoOffers.emit(it.label)
            }
            rejection?.let { _messages.emit(it) } ?: stampKey?.let { _stamped.value = it }
        }
    }

    private fun undoLabel(before: Run, after: Run, data: GameData?): String {
        val added = after.journal.drop(before.journal.size)
        val first = added.firstOrNull() ?: return "Saved"
        val text = if (data != null) Journal.describe(first, data) else "Saved"
        return if (added.size > 1) "$text, and ${added.size - 1} more" else text
    }

    /** Takes back the latest edit, unless the run has changed since. */
    fun undo() {
        viewModelScope.launch {
            var restored = false
            container.runs.update(runId) { current ->
                container.undo.undo(current)?.also { restored = true } ?: current
            }
            _messages.emit(if (restored) "Undone" else "That change can't be undone any more.")
        }
    }

    /**
     * The party's quick level button: [by] levels up (or down) under the run's level cap rule.
     * The Undo snackbar says what the new level brings, or that it passed a soft cap.
     */
    fun level(slotKey: String, by: Int) {
        val data = state.value?.data ?: return
        edit(
            stampKey = null,
            label = { before ->
                val e = before.encounter(slotKey)
                val name = e?.nickname?.ifBlank { null } ?: e?.speciesId?.let { data.species(it)?.name } ?: "It"
                QuickLevel.step(before, data, slotKey, by)?.let { QuickLevel.message(name, it, data) } ?: "Saved"
            },
        ) { run, now -> QuickLevel.apply(run, data, slotKey, by, now) }
    }

    /** An edit the rules cannot refuse. */
    fun apply(block: (Run, Long) -> Run) = edit { run, now -> Edit.Ok(block(run, now)) }

    fun say(message: String) {
        _messages.tryEmit(message)
    }

    fun stampConsumed() {
        _stamped.value = null
    }
}
