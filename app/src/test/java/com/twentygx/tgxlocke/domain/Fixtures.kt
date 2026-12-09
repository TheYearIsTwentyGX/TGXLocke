package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.data.fake.FakeLeafGreen
import com.twentygx.tgxlocke.domain.logic.Edit
import com.twentygx.tgxlocke.domain.logic.RunEdits
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Run
import com.twentygx.tgxlocke.domain.model.Ruleset
import org.junit.Assert.fail

val data = FakeLeafGreen.data

fun newRun(ruleset: Ruleset = Ruleset.Nuzlocke, starter: String? = "bulbasaur"): Run =
    RunEdits.create("run-1", "Test", GameId.LeafGreen, ruleset, starter, data, now = 1)

fun Edit.ok(): Run = when (this) {
    is Edit.Ok -> run
    is Edit.Rejected -> {
        fail("Expected the edit to succeed, was rejected: $reason")
        error("unreachable")
    }
}

fun Edit.rejected(): String = when (this) {
    is Edit.Rejected -> reason
    is Edit.Ok -> {
        fail("Expected the edit to be rejected")
        error("unreachable")
    }
}
