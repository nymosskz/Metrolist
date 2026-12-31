package com.metrolist.android.ui.theme

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.platform.LocalContext
import com.metrolist.android.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private const val LATEST = "https://api.github.com/repos/nymosskz/Metrolist/releases/latest"

private fun numbers(version: String): Int {
    val parts = version.removePrefix("hgz-").removePrefix("v").split(".").map { it.toIntOrNull() ?: 0 }
    return parts.getOrElse(0) { 0 } * 1_000_000 + parts.getOrElse(1) { 0 } * 1_000 + parts.getOrElse(2) { 0 }
}

// Devuelve la versión publicada y su enlace, o null si aún no hay ningún Release
private fun latestRelease(): Triple<String, String, String>? {
    val connection = URL(LATEST).openConnection() as HttpURLConnection
    connection.connectTimeout = 10_000
    connection.readTimeout = 10_000
    try {
        if (connection.responseCode == 404) return null
        val json = JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
        var link = json.getString("html_url")
        val assets = json.getJSONArray("assets")
        for (index in 0 until assets.length()) {
            val asset = assets.getJSONObject(index)
            if (asset.getString("name").endsWith(".apk")) link = asset.getString("browser_download_url")
        }
        val notes = json.optString("body").takeIf { it != "null" }.orEmpty()
        return Triple(json.getString("tag_name"), link, notes.replace("**", "").replace("#", "").trim())
    } finally {
        connection.disconnect()
    }
}

@Composable
fun HgzUpdateButton() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val message = remember { mutableStateOf("") }
    val link = remember { mutableStateOf<String?>(null) }
    val notes = remember { mutableStateOf<String?>(null) }
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Button(onClick = {
            val download = link.value
            if (download != null) {
                if (android.os.Build.VERSION.SDK_INT >= 26 && !context.packageManager.canRequestPackageInstalls()) {
                    message.value = "Permite instalar apps y vuelve a tocar el botón"
                    context.startActivity(
                        Intent(
                            android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                            Uri.parse("package:" + context.packageName),
                        ),
                    )
                } else if (!download.endsWith(".apk")) {
                    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(download)))
                } else if (message.value != "Descargando...") {
                    message.value = "Descargando..."
                    scope.launch {
                        val apk = withContext(Dispatchers.IO) { runCatching { downloadApk(context, download) } }
                        apk
                            .onSuccess {
                                message.value = ""
                                install(context, it)
                            }.onFailure { message.value = "No se pudo descargar. Inténtalo de nuevo." }
                    }
                }
            } else {
                message.value = "Buscando..."
                scope.launch {
                    val result = withContext(Dispatchers.IO) { runCatching { latestRelease() } }
                    val release = result.getOrNull()
                    message.value =
                        when {
                            result.isFailure -> "No se pudo comprobar. Revisa tu conexión."
                            release != null && numbers(release.first) > numbers(BuildConfig.VERSION_NAME) -> {
                                link.value = release.second
                                notes.value = release.third.ifEmpty { "Mejoras y correcciones." }
                                "Hay una nueva versión: " + release.first.removePrefix("hgz-")
                            }
                            else -> "Ya tienes la última versión"
                        }
                }
            }
        }) {
            Text(if (link.value == null) "Buscar actualizaciones" else "Descargar actualización")
        }
        if (message.value.isNotEmpty()) Text(message.value)
    }
    val news = notes.value
    if (news != null) {
        androidx.compose.material3.AlertDialog(
            onDismissRequest = { notes.value = null },
            title = { Text("Novedades") },
            text = {
                Column(
                    androidx.compose.ui.Modifier.verticalScroll(androidx.compose.foundation.rememberScrollState()),
                ) { Text(news) }
            },
            confirmButton = {
                Button(onClick = { notes.value = null }) { Text("Entendido") }
            },
        )
    }
}

private fun downloadApk(
    context: android.content.Context,
    link: String,
): java.io.File {
    val folder = java.io.File(context.cacheDir, "shared_apks").apply { mkdirs() }
    val file = java.io.File(folder, "hgz-music.apk")
    val connection = URL(link).openConnection() as HttpURLConnection
    connection.connectTimeout = 15_000
    connection.readTimeout = 30_000
    try {
        check(connection.responseCode == 200)
        connection.inputStream.use { input -> file.outputStream().use { input.copyTo(it) } }
    } finally {
        connection.disconnect()
    }
    return file
}

private fun install(
    context: android.content.Context,
    file: java.io.File,
) {
    val uri = androidx.core.content.FileProvider.getUriForFile(context, context.packageName + ".fileprovider", file)
    context.startActivity(
        Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK),
    )
}
