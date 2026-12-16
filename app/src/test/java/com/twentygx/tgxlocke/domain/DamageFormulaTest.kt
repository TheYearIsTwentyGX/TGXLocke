package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.Combatant
import com.twentygx.tgxlocke.domain.logic.DamageCalc
import com.twentygx.tgxlocke.domain.logic.DamageInput
import com.twentygx.tgxlocke.domain.logic.DamageOutcome
import com.twentygx.tgxlocke.domain.logic.Spread
import com.twentygx.tgxlocke.domain.model.BaseStats
import com.twentygx.tgxlocke.domain.model.DamageFormula
import com.twentygx.tgxlocke.domain.model.Game
import com.twentygx.tgxlocke.domain.model.GameData
import com.twentygx.tgxlocke.domain.model.GameId
import com.twentygx.tgxlocke.domain.model.Mechanics
import com.twentygx.tgxlocke.domain.model.Move
import com.twentygx.tgxlocke.domain.model.MoveCategory
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.VersionGroups
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.domain.model.TypeChartEra
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.double
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * Every damage formula against golden rolls from a port of Smogon's damage calculator, and the
 * three type charts against PokeAPI's (tools/data/tests/golden: damage_reference.py and
 * make_golden.py say where each comes from). No Gen 1, 2 or 4+ game data is needed: each case
 * builds its own Pokémon, chart and mechanics.
 */
class DamageFormulaTest {
    private val golden = File(dataDir.parentFile, "tools/data/tests/golden")
    private val charts: Map<String, Map<PokemonType, Map<PokemonType, Double>>> =
        Json.parseToJsonElement(File(golden, "type_charts.json").readText()).jsonObject["charts"]!!.jsonObject.mapValues { (_, chart) ->
            chart.jsonObject.entries.associate { (a, row) ->
                PokemonType.fromId(a)!! to row.jsonObject.entries.associate { (d, x) -> PokemonType.fromId(d)!! to x.jsonPrimitive.double }
            }
        }

    private fun stats(o: JsonObject) = o.let {
        fun s(k: String) = it[k]!!.jsonPrimitive.int
        BaseStats(s("hp"), s("atk"), s("def"), s("spa"), s("spd"), s("spe"))
    }

    private fun types(o: kotlinx.serialization.json.JsonElement) = o.jsonArray.map { PokemonType.fromId(it.jsonPrimitive.content)!! }

    private fun mechanicsFor(formula: String): Mechanics = when (formula) {
        "gen1" -> Mechanics.forGeneration(1)
        "gen2" -> Mechanics.forGeneration(2)
        "gen4" -> Mechanics.forGeneration(4)
        "gen5" -> Mechanics.forGeneration(5)
        "gen9" -> VersionGroups.byId("scarlet_violet")!!.mechanics
        else -> Mechanics.forGeneration(6)
    }

    private fun tera(e: kotlinx.serialization.json.JsonElement?): PokemonType? = e?.jsonPrimitive?.content?.let(PokemonType::fromId)

    @Test
    fun `every formula matches the golden rolls`() {
        val cases = Json.parseToJsonElement(File(golden, "damage_cases.json").readText()).jsonObject["cases"]!!.jsonArray
        assertTrue(cases.size >= 12)
        val formulas = mutableSetOf<DamageFormula>()
        cases.map { it.jsonObject }.forEach { c ->
            val name = c["name"]!!.jsonPrimitive.content
            val m = mechanicsFor(c["formula"]!!.jsonPrimitive.content)
            formulas += m.damageFormula
            val chart = charts.getValue(c["chart"]!!.jsonPrimitive.content)
            val game = GameData(
                game = Game(GameId("golden"), "Golden", "none", m.generation, mechanics = m),
                species = emptyList(), moves = emptyList(), learnsets = emptyMap(), locations = emptyList(),
                specials = emptyList(), bosses = emptyList(), starters = emptyList(), typeChart = chart,
            )
            val dvGame = m.statModel.usesDvs
            val spread = if (dvGame) Spread(c["dv"]!!.jsonPrimitive.int, c["statexp"]!!.jsonPrimitive.int)
            else Spread(c["iv"]!!.jsonPrimitive.int, c["ev"]!!.jsonPrimitive.int)
            val attacker = Species("a", 1, "Attacker", types(c["attacker_types"]!!), "a", emptyList(), baseStats = stats(c["attacker_base"]!!.jsonObject))
            val defender = Species("d", 2, "Defender", types(c["defender_types"]!!), "d", emptyList(), baseStats = stats(c["defender_base"]!!.jsonObject))
            val category = if (c["category"]!!.jsonPrimitive.content == "physical") MoveCategory.PHYSICAL else MoveCategory.SPECIAL
            val move = Move("m", "Move", PokemonType.fromId(c["move_type"]!!.jsonPrimitive.content)!!, category, c["power"]!!.jsonPrimitive.int, 100, 10)
            val result = DamageCalc.calculate(
                DamageInput(
                    attacker = Combatant(attacker, c["level"]!!.jsonPrimitive.int, spread, teraType = tera(c["attacker_tera"])),
                    defender = Combatant(defender, c["defender_level"]!!.jsonPrimitive.int, spread, teraType = tera(c["defender_tera"])),
                    move = move,
                    critical = c["crit"]!!.jsonPrimitive.boolean,
                    burned = c["burned"]!!.jsonPrimitive.boolean,
                ),
                game,
            ) as DamageOutcome.Calculated
            val expected = c["rolls"]!!.jsonArray.map { it.jsonPrimitive.int }
            assertEquals(name, expected, result.rolls)
        }
        assertEquals(DamageFormula.entries.toSet() - DamageFormula.GEN3, formulas)
    }

    @Test
    fun `LeafGreen's chart from the decomp is PokeAPI's Gen 2-5 chart`() {
        val mine = data.typeChart
        charts.getValue("gen2_5").forEach { (a, row) ->
            row.forEach { (d, x) -> assertEquals("$a → $d", x, mine[a]?.get(d) ?: 1.0, 0.0) }
        }
        assertEquals(charts.getValue("gen2_5").keys, data.types.toSet())
    }

    @Test
    fun `the Gen 1 chart has 15 types and the cartridge's quirks`() {
        val g1 = charts.getValue("gen1")
        assertEquals(15, g1.size)
        assertEquals(0.0, g1[PokemonType.GHOST]!![PokemonType.PSYCHIC]!!, 0.0)
        assertEquals(2.0, g1[PokemonType.BUG]!![PokemonType.POISON]!!, 0.0)
        assertEquals(1.0, g1[PokemonType.ICE]!![PokemonType.FIRE]!!, 0.0)
        assertEquals(TypeChartEra.GEN1, Mechanics.forGeneration(1).typeChart)
    }

    @Test
    fun `Fairy is in the Gen 6 chart only`() {
        assertTrue(PokemonType.FAIRY in charts.getValue("gen6_plus"))
        assertTrue(PokemonType.FAIRY !in charts.getValue("gen2_5"))
        assertEquals(1.0, charts.getValue("gen6_plus")[PokemonType.GHOST]!![PokemonType.STEEL]!!, 0.0)
        assertEquals(0.5, charts.getValue("gen2_5")[PokemonType.GHOST]!![PokemonType.STEEL]!!, 0.0)
    }
}
