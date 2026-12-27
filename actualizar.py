about = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/screens/AboutScreen.kt'
theme = 'androidApp/src/main/kotlin/com/metrolist/android/ui/theme'
files = {p: open(p, encoding='utf-8').read() for p in [about, f'{theme}/HgzBackground.kt']}

def change(path, old, new):
    assert files[path].count(old) == 1, 'No se pudo aplicar: ' + old
    files[path] = files[path].replace(old, new)

assert 'LocalHgzAboutExtra' not in files[about], 'Ya estaba aplicado'
call = '''                onOpenLink = openCommunityLink,
            )

            CollaboratorsList(
                contributors = listOf(AboutContributors.lead),'''
change(about, call, '''                onOpenLink = openCommunityLink,
            )

            LocalHgzAboutExtra.current?.invoke()

            CollaboratorsList(
                contributors = listOf(AboutContributors.lead),''')
files[about] += '''
val LocalHgzAboutExtra =
    androidx.compose.runtime.staticCompositionLocalOf<(@androidx.compose.runtime.Composable () -> Unit)?> { null }
'''
provide = 'LocalHgzBackgroundSettings provides { HgzBackgroundSettings() },\n'
change(f'{theme}/HgzBackground.kt', provide,
       provide + '        com.metrolist.shared.ui.screens.LocalHgzAboutExtra provides { HgzUpdateButton() },\n')

UPDATE = '''package com.metrolist.android.ui.theme

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Column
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
private fun latestRelease(): Pair<String, String>? {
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
        return json.getString("tag_name") to link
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
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Button(onClick = {
            val download = link.value
            if (download != null) {
                runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(download))) }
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
}
'''
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
open(f'{theme}/HgzUpdate.kt', 'w', encoding='utf-8').write(UPDATE)
print('LISTO')
