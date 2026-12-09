package com.twentygx.tgxlocke.domain.logic

import com.twentygx.tgxlocke.domain.model.Run
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json

/** The envelope a run is exported in. Bump [RunCodec.VERSION] on breaking changes. */
@Serializable
data class RunFile(
    val format: String,
    val version: Int,
    @SerialName("exported_at") val exportedAt: Long,
    val run: Run,
)

class RunImportException(message: String) : Exception(message)

object RunCodec {
    const val FORMAT = "tgxlocke-run"
    const val VERSION = RunMigrations.CURRENT

    private val json = Json {
        prettyPrint = true
        encodeDefaults = true
        ignoreUnknownKeys = true
    }

    fun encode(run: Run, now: Long): String = json.encodeToString(RunFile.serializer(), RunFile(FORMAT, VERSION, now, run))

    /** Reads an exported run. Throws [RunImportException] with a message fit to show the player. */
    fun decode(text: String): Run {
        val file = try {
            json.decodeFromString(RunFile.serializer(), text)
        } catch (e: SerializationException) {
            throw RunImportException("This file is not a TGXLocke run export.")
        } catch (e: IllegalArgumentException) {
            throw RunImportException("This file is not a TGXLocke run export.")
        }
        if (file.format != FORMAT) throw RunImportException("This file is not a TGXLocke run export.")
        if (file.version > VERSION) throw RunImportException("This run was exported by a newer TGXLocke. Update the app to import it.")
        return RunMigrations.toCurrent(file.run, file.version)
    }

    /** A file name for the export: the run name, made safe for a file system. */
    fun fileName(run: Run): String =
        run.name.replace(Regex("[^A-Za-z0-9 _-]"), "").trim().replace(' ', '-').ifEmpty { "run" }.lowercase() + ".tgxlocke.json"
}
