package com.twentygx.tgxlocke.ui.settings

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.core.content.FileProvider
import com.twentygx.tgxlocke.domain.logic.RunCodec
import com.twentygx.tgxlocke.domain.model.Run
import java.io.File

/** Moving run exports in and out through the Storage Access Framework and the share sheet. */
object RunFiles {
    fun write(context: Context, uri: Uri, run: Run, now: Long) {
        context.contentResolver.openOutputStream(uri, "wt")?.use { it.write(RunCodec.encode(run, now).encodeToByteArray()) }
            ?: error("Could not open the file for writing.")
    }

    fun read(context: Context, uri: Uri): String =
        context.contentResolver.openInputStream(uri)?.use { it.readBytes().decodeToString() }
            ?: error("Could not open the file.")

    fun share(context: Context, run: Run, now: Long) {
        val dir = File(context.cacheDir, "exports").apply { mkdirs() }
        val file = File(dir, RunCodec.fileName(run))
        file.writeText(RunCodec.encode(run, now))
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.exports", file)
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "application/json"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_SUBJECT, run.name)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(Intent.createChooser(send, "Share ${run.name}"))
    }
}
