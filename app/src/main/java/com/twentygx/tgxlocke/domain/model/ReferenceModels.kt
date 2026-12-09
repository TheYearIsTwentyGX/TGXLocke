package com.twentygx.tgxlocke.domain.model

/**
 * A trainer a map script can battle: trainers.json without the party, for the location
 * screen's "Trainers here" list. Bosses are listed from [GameData.bosses] instead.
 */
data class TrainerInfo(
    val id: String,
    val name: String,
    val className: String,
    val locationId: String,
    val maxLevel: Int,
    val partySize: Int,
    val isBoss: Boolean = false,
    val doubleBattle: Boolean = false,
)
