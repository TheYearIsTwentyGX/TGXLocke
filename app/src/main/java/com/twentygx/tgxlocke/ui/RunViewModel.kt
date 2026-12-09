package com.twentygx.tgxlocke.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.twentygx.tgxlocke.di.AppContainer
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.LevelCap
import com.twentygx.tgxlocke.domain.logic.LevelCaps
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.logic.RouteEntry
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.Run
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

    /** An edit the rules may refuse; a refusal becomes a message and changes nothing. */
    fun edit(stampKey: String? = null, block: (Run, Long) -> Edit) {
        viewModelScope.launch {
            var rejection: String? = null
            val now = container.clock()
            container.runs.update(runId) { run ->
                when (val result = block(run, now)) {
                    is Edit.Ok -> result.run
                    is Edit.Rejected -> {
                        rejection = result.reason
                        run
                    }
                }
            }
            rejection?.let { _messages.emit(it) } ?: stampKey?.let { _stamped.value = it }
        }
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
