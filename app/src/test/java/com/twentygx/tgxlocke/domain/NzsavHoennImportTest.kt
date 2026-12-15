package com.twentygx.tgxlocke.domain

import com.twentygx.tgxlocke.domain.logic.NzsavImport
import com.twentygx.tgxlocke.domain.logic.RouteBuilder
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.GameId
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Synthetic nuzlocke.app saves for the Hoenn games, with places and boss ids spelled as
 * nuzlocke.app spells them (domtronn/nuzlocke.data routes/em.txt and saph.txt).
 */
class NzsavHoennImportTest {
    private fun save(name: String) = javaClass.getResourceAsStream("/nzsav/$name.nzsav")!!.readBytes().decodeToString()
    private val emerald by lazy { runBlocking { gameDataRepository.load(GameId("emerald")) } }
    private val sapphire by lazy { runBlocking { gameDataRepository.load(GameId("sapphire")) } }

    @Test
    fun `the game keys are nuzlocke app's`() {
        assertEquals(GameId("emerald"), NzsavImport.gameOf(save("emerald-synthetic")))
        assertEquals(GameId("sapphire"), NzsavImport.gameOf(save("sapphire-synthetic")))
        assertEquals(GameId("ruby"), NzsavImport.gameOf("""{"__meta":{"game":"ruby"}}"""))
    }

    @Test
    fun `an Emerald save maps every place and boss`() {
        val result = NzsavImport.import(save("emerald-synthetic"), emerald, "imported", now = 99)
        val run = result.run
        assertEquals(emptyList<String>(), result.report)
        assertEquals(
            setOf(
                RouteBuilder.STARTER_KEY, "route_101", "route_102", "petalburg_woods", "rustboro_city", "mt_pyre",
                "magma_hideout", "route_130", "safari_zone", "pacifidlog_town",
            ),
            run.encounters.keys,
        )
        assertEquals("mudkip", run.starter)
        assertEquals(2, run.attempts)
        assertEquals(EncounterStatus.DEAD, run.encounter("petalburg_woods")!!.status)
        assertEquals("wynaut", run.encounter("route_130")!!.speciesId)
        assertEquals(
            setOf(
                "roxanne", "rival_route_103", "rival_rustboro", "wally_mauville", "tabitha_mt_chimney",
                "maxie_magma_hideout", "juan", "champion", "steven_meteor_falls",
            ),
            run.victories.keys,
        )
        assertEquals(listOf(RouteBuilder.STARTER_KEY, "route_101", "route_102", "magma_hideout"), run.team)
    }

    @Test
    fun `a Sapphire save maps its version's bosses, and keeps an Emerald-only place as a custom one`() {
        val result = NzsavImport.import(save("sapphire-synthetic"), sapphire, "imported", now = 99)
        val run = result.run
        assertEquals(setOf("rival_route_103", "matt_mt_chimney", "archie_seafloor_cavern", "wallace", "champion"), run.victories.keys)
        assertEquals("kyogre", run.encounter("cave_of_origin")!!.speciesId)
        assertEquals("zubat", run.encounter("team_hideout")!!.speciesId)
        assertEquals(1, run.customLocations.size)
        assertEquals(listOf("Altering Cave"), run.customLocations.map { it.name })
        assertTrue(result.report.single().startsWith("Altering Cave: not a place in Sapphire"))
    }
}
