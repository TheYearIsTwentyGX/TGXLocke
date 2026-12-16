package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.BossGroup
import com.twentygx.tgxlocke.domain.model.BossVictory
import com.twentygx.tgxlocke.domain.model.CustomLocation
import com.twentygx.tgxlocke.domain.model.Death
import com.twentygx.tgxlocke.domain.model.DeathCause
import com.twentygx.tgxlocke.domain.model.DupesMode
import com.twentygx.tgxlocke.domain.model.Encounter
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Gender
import com.twentygx.tgxlocke.domain.model.JournalEntry
import com.twentygx.tgxlocke.domain.model.JournalKind
import com.twentygx.tgxlocke.domain.model.LevelCapScope
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Ruleset
import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.longOrNull

/** A nuzlocke.app save turned into a run, with what could not be carried over. */
data class NzsavResult(
    val run: Run,
    /** Sentences for the player, one per thing left out or guessed ("Route 99: not a place in LeafGreen; kept as a custom place."). */
    val report: List<String>,
)

/**
 * Reads a nuzlocke.app save (`.nzsav`): one JSON object holding `__meta` (name, game,
 * attempts and the settings digits), `__team` and `__teams` (the boss fights won),
 * `__custom` and `__hidden` (the player's own places), and one entry per place, keyed
 * by the place's name (or a custom place's id): `{ pokemon, status, nickname, death… }`.
 */
object NzsavImport {
    private val json = Json { ignoreUnknownKeys = true; isLenient = true }

    const val IMPORTED_FROM = "Imported from nuzlocke.app"

    /** nuzlocke.app game keys this importer understands, to our game ids. */
    val games: Map<String, GameId> = mapOf(
        "red" to GameId("red"), "blue" to GameId("blue"), "yel" to GameId("yellow"),
        "ruby" to GameId("ruby"), "saph" to GameId("sapphire"), "em" to GameId("emerald"),
        "fr" to GameId("firered"), "lg" to GameId("leafgreen"),
        "gold" to GameId("gold"), "silv" to GameId("silver"), "crys" to GameId("crystal"), "d" to GameId("diamond"), "p" to GameId("pearl"), "pt" to GameId("platinum"),
        "hg" to GameId("heartgold"), "ss" to GameId("soulsilver"),
        "bl" to GameId("black"), "wh" to GameId("white"), "bl2" to GameId("black_2"), "wh2" to GameId("white_2"),
        "x" to GameId("x"), "y" to GameId("y"),
        "sun" to GameId("sun"), "moon" to GameId("moon"), "usun" to GameId("ultra_sun"), "umoon" to GameId("ultra_moon"),
        "bd" to GameId("brilliant_diamond"), "sp" to GameId("shining_pearl"),
        "sw" to GameId("sword"), "sh" to GameId("shield"),
        "sc" to GameId("scarlet"), "vi" to GameId("violet"),
        "incem" to GameId("inclement_emerald"), "emrunbun" to GameId("run_and_bun"), "renplat" to GameId("renegade_platinum"),
        "radred" to GameId("radical_red"), "radred_hard" to GameId("radical_red_hardcore"), "emkaizo" to GameId("emerald_kaizo"),
    )

    /** True when [text] looks like a nuzlocke.app save rather than a TGXLocke export. */
    fun looksLikeNzsav(text: String): Boolean = text.contains("\"__meta\"")

    /** The game a save is for, or throws [RunImportException] for games we do not have. */
    fun gameOf(text: String, keys: Map<String, GameId> = games): GameId {
        val key = meta(parse(text))["game"].str()
        return keys[key] ?: throw RunImportException(
            if (key == null) "This nuzlocke.app save does not say which game it is for."
            else "TGXLocke cannot import nuzlocke.app saves for this game yet. It reads saves for the games it can start a run for.",
        )
    }

    fun import(text: String, data: GameData, newId: String, now: Long): NzsavResult {
        val root = parse(text)
        val meta = meta(root)
        val report = mutableListOf<String>()

        val ruleset = settings(meta["settings"].str(), report)
        val places = PlaceIndex(data)
        val encounters = linkedMapOf<String, Encounter>()
        val customs = mutableListOf<CustomLocation>()
        val keyBySaveKey = HashMap<String, String>()
        val customNames = (root["__custom"] as? JsonArray).orEmpty()
            .mapNotNull { it as? JsonObject }
            .mapNotNull { c -> c["id"].str()?.let { it to (c["name"].str() ?: "") } }
            .toMap()
        val lastLocation = data.locations.lastOrNull()?.id

        for ((saveKey, value) in root) {
            if (saveKey.startsWith("__")) continue
            val entry = value as? JsonObject ?: continue
            val speciesName = entry["pokemon"].str() ?: continue
            val locationName = entry["location"].str() ?: saveKey

            val slotKey = when {
                saveKey in customNames -> {
                    // The player's own place on nuzlocke.app: keep it as one here.
                    val id = "nzsav:$saveKey"
                    customs += CustomLocation(id, customNames.getValue(saveKey).ifBlank { "Custom place" }, lastLocation)
                    id
                }
                else -> places.slotFor(locationName) ?: run {
                    val id = "nzsav:$saveKey"
                    customs += CustomLocation(id, locationName, lastLocation)
                    report += "$locationName: not a place in ${data.game.name}, so it is a custom place at the end of the route."
                    id
                }
            }
            if (slotKey in encounters) {
                report += "$locationName: a second encounter for ${places.nameOf(slotKey) ?: slotKey} was left out."
                continue
            }
            val speciesId = speciesId(speciesName, data)
            if (speciesId == null) report += "$locationName: ${pretty(speciesName)} is not a Pokémon in ${data.game.name}, so the encounter has no species."
            val status = status(entry["status"].int())
            if (entry["status"] != null && status == null) report += "$locationName: an unknown status was left blank."
            encounters[slotKey] = Encounter(
                slotKey = slotKey,
                speciesId = speciesId,
                status = if (speciesId == null) null else status,
                nickname = entry["nickname"].str().orEmpty(),
                nature = entry["nature"].str()?.let(::idOf),
                ability = entry["ability"].str()?.let(::idOf),
                gender = when (entry["gender"].str()?.lowercase()) {
                    "male", "m" -> Gender.MALE
                    "female", "f" -> Gender.FEMALE
                    else -> null
                },
                heldItem = entry["item"].str().orEmpty(),
                death = (entry["death"] as? JsonObject)?.let { death(it, locationName, data) },
                updatedAt = now,
            )
            keyBySaveKey[saveKey] = slotKey
        }

        val team = (root["__team"] as? JsonArray).orEmpty()
            .mapNotNull { it.str()?.let(keyBySaveKey::get) }
            .filter { encounters[it]?.isAvailable == true }
            .distinct()
            .take(Party.MAX)

        val victories = linkedMapOf<String, BossVictory>()
        for (fight in (root["__teams"] as? JsonArray).orEmpty().mapNotNull { it as? JsonObject }) {
            val saveId = fight["id"].str() ?: continue
            val bossId = bossId(saveId, data)
            if (bossId == null) {
                report += "${fight["name"].str() ?: saveId}: no matching boss in ${data.game.name}, so the win was left out."
                continue
            }
            val teamKeys = (fight["team"] as? JsonArray).orEmpty()
                .mapNotNull { (it as? JsonObject)?.get("id").str()?.let(keyBySaveKey::get) }
            victories[bossId] = BossVictory(bossId, teamKeys, now)
        }

        val starterEncounter = encounters[RouteBuilder.STARTER_KEY]
        val starter = starterEncounter?.speciesId?.let { id -> data.starters.firstOrNull { data.familyOf(it) == data.familyOf(id) } }
            ?: starterFromType(root["__starter"].str(), data)

        val hidden = (root["__hidden"] as? JsonArray).orEmpty()
            .mapNotNull { it.str() }
            .mapNotNull { places.locationFor(it) }
            .toSet()

        val run = Run(
            id = newId,
            name = meta["name"].str()?.trim()?.ifEmpty { null } ?: "${data.game.name} Nuzlocke",
            gameId = data.game.id,
            ruleset = ruleset,
            starter = starter,
            attempts = meta["attempts"].int()?.coerceAtLeast(1) ?: 1,
            createdAt = meta["created"].long() ?: now,
            updatedAt = meta["updated"].long() ?: now,
            encounters = encounters,
            team = team,
            victories = victories,
            customLocations = customs,
            hiddenLocationIds = hidden,
        )
        // The stored format's history: a journal rebuilt from what the save kept, and a
        // placeholder for each attempt nuzlocke.app counted but did not record.
        val withHistory = run.copy(
            journal = Journal.backfill(run) + JournalEntry(now, JournalKind.IMPORTED, run.attempts, detail = IMPORTED_FROM),
            attemptHistory = AttemptHistory.backfill(run),
        )
        return NzsavResult(withHistory, report)
    }

    private fun parse(text: String): JsonObject = try {
        json.parseToJsonElement(text) as? JsonObject
    } catch (e: SerializationException) {
        null
    } catch (e: IllegalArgumentException) {
        null
    } ?: throw RunImportException("This file is not a nuzlocke.app save.")

    private fun meta(root: JsonObject): JsonObject =
        root["__meta"] as? JsonObject ?: throw RunImportException("This file is not a nuzlocke.app save.")

    /**
     * The settings digits, by nuzlocke.app's index: 0 permadeath, 1 encounter
     * suggestions, 2 dupes clause (off, highlight, hide), 3 level caps (off, gyms, gyms
     * and rival, everything), 4 team size caps, 5 nickname clause, 6 missed counts as dupe.
     */
    internal fun settings(digits: String?, report: MutableList<String>): Ruleset {
        val base = Ruleset.Nuzlocke
        if (digits.isNullOrEmpty()) return base
        fun at(i: Int): Int? = digits.getOrNull(i)?.digitToIntOrNull()
        fun flag(i: Int, default: Boolean) = at(i)?.let { it == 1 } ?: default
        return base.edit {
            copy(
                permadeath = flag(0, permadeath),
                encounterSuggestions = flag(1, encounterSuggestions),
                dupes = DupesMode.entries.getOrNull(at(2) ?: -1) ?: dupes,
                levelCaps = LevelCapScope.entries.getOrNull(at(3) ?: -1) ?: levelCaps,
                teamSizeCap = flag(4, teamSizeCap),
                nicknameClause = flag(5, nicknameClause),
                missedCountAsDupes = flag(6, missedCountAsDupes),
            )
        }
    }

    /** nuzlocke.app statuses: 1 captured, 2 received, 3 traded, 4 missed, 5 dead, 6 shiny, 7 trash. */
    internal fun status(code: Int?): EncounterStatus? = when (code) {
        1 -> EncounterStatus.CAPTURED
        2 -> EncounterStatus.RECEIVED
        3 -> EncounterStatus.TRADED
        4 -> EncounterStatus.MISSED
        5 -> EncounterStatus.DEAD
        6 -> EncounterStatus.SHINY
        7 -> EncounterStatus.TRASH
        else -> null
    }

    /** nuzlocke.app writes `nidoranf`, `mrmime`, `hooh`; ours are `nidoran_f`, `mr_mime`, `ho_oh`. */
    internal fun speciesId(name: String, data: GameData): String? {
        data.species(name)?.let { return it.id }
        val key = squash(name)
        return data.species.firstOrNull { squash(it.id) == key || squash(it.name) == key }?.id
    }

    /**
     * nuzlocke.app's boss ids. A boss whose data names its id ([com.twentygx.tgxlocke.domain.model.Boss.nzsav],
     * the Hoenn games) matches that; a rival id split by player character (`r1b` Brendan, `r1m`
     * May, in a ROM hack's list) matches the one boss `r1`, whose variants differ by player. An Elite Four or
     * Champion team id (`e1b`, a member's second random team) matches the member whose data names any of its
     * teams, and a Gen 4 Lucas id (`l1`, fought by a Dawn player) matches the boss named by its Dawn id (`d1`),
     * whose variants differ by player. Otherwise the FRLG rule: gyms by badge number, rivals `r1`–`r7` in story
     * order, Team Rocket `g1`/`g2`, the Elite Four `e1`–`e4` and the Champion `c`.
     */
    internal fun bossId(saveId: String, data: GameData): String? {
        data.bosses.firstOrNull { it.nzsav == saveId }?.let { return it.id }
        if (data.bosses.any { it.nzsav != null }) {
            // An Elite Four member or Champion who draws one of several teams (`e1a`–`e1d`, `ca`–`cd`) is one boss.
            Regex("(e\\d|c)[a-d]").matchEntire(saveId)?.let { team ->
                return data.bosses.firstOrNull { b -> b.nzsav?.let { Regex("${team.groupValues[1]}[a-d]").matches(it) } == true }?.id
            }
            Regex("l(\\d+)").matchEntire(saveId)?.let { lucas ->
                return data.bosses.firstOrNull { it.nzsav == "d${lucas.groupValues[1]}" }?.id
            }
            // A rival filed under each character (Emerald Kaizo's `b0` Brendan, `r0` May) is one boss, which carries the `r` id.
            Regex("b(\\d+)").matchEntire(saveId)?.let { brendan ->
                return data.bosses.firstOrNull { it.nzsav == "r${brendan.groupValues[1]}" }?.id
            }
            // A battle filed under each player character (`lyra`, `ethan`) is one boss, which carries the `lyra` id.
            if (saveId == "ethan") return data.bosses.firstOrNull { it.nzsav == "lyra" }?.id
            val byPlayer = Regex("(r\\d+)[bm]").matchEntire(saveId) ?: return null
            return data.bosses.firstOrNull { it.nzsav == byPlayer.groupValues[1] }?.id
        }
        saveId.toIntOrNull()?.let { n -> return data.badges.firstOrNull { it.num == n }?.bossId }
        val story = data.bosses.filter { !it.rematch && !it.postgame }
        fun nth(group: BossGroup, n: Int?) =
            n?.let { story.filter { b -> b.group == group }.getOrNull(it - 1)?.id }
        val n = saveId.drop(1).toIntOrNull()
        return when (saveId.firstOrNull()) {
            'r' -> nth(BossGroup.RIVAL, n)
            'g' -> nth(BossGroup.EVIL_TEAM, n)
            'e' -> nth(BossGroup.ELITE_FOUR, n)
            'c' -> story.firstOrNull { it.group == BossGroup.CHAMPION }?.id
            else -> null
        }?.takeIf { data.boss(it) != null }
    }

    private fun starterFromType(type: String?, data: GameData): String? {
        val wanted = when (type) {
            "grass" -> PokemonType.GRASS
            "fire" -> PokemonType.FIRE
            "water" -> PokemonType.WATER
            else -> return null
        }
        return data.starters.firstOrNull { data.species(it)?.types?.contains(wanted) == true }
    }

    private fun death(d: JsonObject, locationName: String, data: GameData): Death {
        val trainer = d["trainer"] as? JsonObject
        val opponent = d["opponent"] as? JsonObject
        val cause = when (d["type"].str()?.lowercase()) {
            "boss" -> DeathCause.BOSS
            "trainer" -> DeathCause.TRAINER
            "wild" -> DeathCause.WILD
            else -> DeathCause.OTHER
        }
        return Death(
            cause = cause,
            bossId = if (cause == DeathCause.BOSS) trainer?.get("id").str()?.let { bossId(it, data) } else null,
            opponentName = trainer?.get("name").str() ?: opponent?.get("name").str().orEmpty(),
            opponentSpeciesId = opponent?.get("id").str(),
            locationName = (d["location"] as? JsonObject)?.get("name").str() ?: locationName,
            level = d["level"].int(),
            // nuzlocke.app keeps its placeholders in the saved text; leave them out.
            epitaph = d["epitaph"].str()?.takeUnless { it.contains('<') }.orEmpty(),
            at = d["time"].long() ?: 0,
        )
    }

    /** Matches nuzlocke.app place names onto this game's slots. */
    private class PlaceIndex(private val data: GameData) {
        private val byName = HashMap<String, String>()

        init {
            for (loc in data.locations) {
                byName.putIfAbsent(squash(loc.name), loc.id)
                // "Route 17 (Cycling Road)" is "Route 17" there.
                byName.putIfAbsent(squash(loc.name.substringBefore(" (")), loc.id)
                byName.putIfAbsent(squash(loc.id), loc.id)
            }
            for ((alias, id) in ALIASES) if (data.location(id) != null) byName[squash(alias)] = id
        }

        fun locationFor(name: String): String? = byName[squash(name)]

        fun slotFor(name: String): String? =
            if (squash(name) == "starter") RouteBuilder.STARTER_KEY else locationFor(name)

        fun nameOf(key: String): String? = data.location(key)?.name

        companion object {
            /** nuzlocke.app's spellings that differ from the games'. */
            val ALIASES = mapOf(
                "Vermillion City" to "vermilion_city",
                "Fuschia City" to "fuchsia_city",
                "Pokemon Tower" to "pokemon_tower",
                "Pokemon Mansion" to "pokemon_mansion",
                "Cycling Road" to "route_17",
                // Hoenn: Emerald's hideout is "Magma Hideout" in the game; Mirage Island's grass is part of Route 130 here.
                "Team Magma Hideout" to "magma_hideout",
                "Mirage Island" to "route_130",
                // Johto: the Mahogany hideout is "Team Rocket HQ" here.
                "Rocket Hideout" to "team_rocket_base",
            )
        }
    }

    private fun squash(s: String): String =
        java.text.Normalizer.normalize(s, java.text.Normalizer.Form.NFD)
            .lowercase()
            .filter { it in 'a'..'z' || it in '0'..'9' }

    private fun idOf(s: String): String = s.trim().lowercase().replace(Regex("[^a-z0-9]+"), "_").trim('_')

    private fun pretty(s: String): String = s.replaceFirstChar { it.uppercase() }

    private fun JsonElement?.str(): String? = (this as? JsonPrimitive)?.contentOrNull
    private fun JsonElement?.int(): Int? = (this as? JsonPrimitive)?.let { it.intOrNull ?: it.contentOrNull?.toIntOrNull() }
    private fun JsonElement?.long(): Long? = (this as? JsonPrimitive)?.let { it.longOrNull ?: it.contentOrNull?.toLongOrNull() }
}
