base = 'androidApp/src/main/kotlin/com/metrolist/android'
manager = f'{base}/playback/SongDownloadManager.kt'
action = f'{base}/ui/menu/MediaDownloadAction.kt'
screen = f'{base}/ui/screens/PlaylistScreen.kt'
folders = f'{base}/ui/screens/HgzDownloads.kt'
files = {p: open(p, encoding='utf-8').read() for p in [manager, action, screen, folders]}

def change(path, old, new, times=1):
    assert files[path].count(old) == times, 'No se pudo aplicar: ' + old
    files[path] = files[path].replace(old, new)

assert 'HgzListas' not in files[manager], 'Ya estaba aplicado'

# 1. Todo lo que se descarga con una lista queda anotado, sea del tipo que sea
change(manager, '            val added = enqueue(validSongs, playlistId?.let(::trackedDownloadPlaylistId))',
       '''            if (playlistId != null) HgzListas.save(context, playlistId, songs.map { it.id })
            val added = enqueue(validSongs, playlistId?.let(::trackedDownloadPlaylistId))''')
change(manager, '''        return enqueueMissingTracked(songs, subscription,''', '''        HgzListas.save(context, playlistId, songs.map { it.id })
        return enqueueMissingTracked(songs, subscription,''')

# 2. El menú guarda también el nombre y la portada
start = files[action].index('if (item is PlaylistItem && !item.id.startsWith("auto:")) {\n                                    val lista =')
end = files[action].index('val count = downloadManager.downloadAll(', start)
files[action] = files[action][:start] + '''if (item is PlaylistItem && !item.id.startsWith("auto:")) {
                                    com.metrolist.android.playback.HgzListas.save(
                                        context, item.id, songs.map { it.id }, item.title, item.thumbnail,
                                    )
                                }
                                ''' + files[action][end:]

# 3. El botón de la pantalla de la lista
change(screen, '{ viewModel.toggleFavorite { downloadManager.downloadAll(it) } }', '''{
                                viewModel.toggleFavorite { list ->
                                    playlistInfo?.let { info ->
                                        com.metrolist.android.playback.HgzListas.save(
                                            context, info.id, list.map { it.id }, info.title, info.thumbnail,
                                        )
                                    }
                                    downloadManager.downloadAll(list, playlistId)
                                }
                            }''', 2)

# 4. Las carpetas usan el nombre guardado o el de la base de datos
change(folders, 'val name = lista.getString("nombre")', '''val name =
            lista.optString("nombre").ifEmpty {
                database.dao().findPlaylistEntity(lista.optString("id"))?.name ?: "Lista descargada"
            }''')
change(folders, 'present.size >= 2 && folders.none { it.name == name }',
       'present.size >= 2 && folders.none { it.ids == present || (it.name == name && name != "Lista descargada") }')

HELPER = '''package com.metrolist.android.playback

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

object HgzListas {
    // Suma canciones a lo ya anotado, sin borrar el nombre ni la portada
    fun save(
        context: Context,
        playlistId: String,
        songIds: List<String>,
        name: String? = null,
        cover: String? = null,
    ) {
        val id = playlistId.removePrefix("VL")
        if (songIds.isEmpty() || id.startsWith("auto:") || id in setOf("liked", "downloaded", "LM")) return
        synchronized(this) {
            val prefs = context.getSharedPreferences("hgz_listas", Context.MODE_PRIVATE)
            val entry = prefs.getString(id, null)?.let { runCatching { JSONObject(it) }.getOrNull() } ?: JSONObject()
            val previous = entry.optJSONArray("canciones")
            val old = List(previous?.length() ?: 0) { previous!!.getString(it) }
            entry.put("id", id)
            entry.put("canciones", JSONArray((old + songIds).distinct()))
            if (!name.isNullOrBlank()) entry.put("nombre", name)
            if (!cover.isNullOrBlank()) entry.put("portada", cover)
            prefs.edit().putString(id, entry.toString()).apply()
        }
    }
}
'''
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
open(f'{base}/playback/HgzListas.kt', 'w', encoding='utf-8').write(HELPER)
print('LISTO')
