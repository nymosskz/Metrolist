base = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens'
screen = f'{base}/PlaylistScreen.kt'
folders = f'{base}/HgzDownloads.kt'
files = {p: open(p, encoding='utf-8').read() for p in [screen, folders]}

def change(path, old, new):
    assert files[path].count(old) == 1, 'No se pudo aplicar: ' + old
    files[path] = files[path].replace(old, new)

assert 'hgz_listas' not in files[screen], 'Ya estaba aplicado'
old = '''    LaunchedEffect(playlistId, songs) {
        downloadManager.downloadMissing(songs, playlistId)
    }
'''
# Si casi toda la lista abierta está descargada, se recuerda como carpeta
change(screen, old, old + '''
    LaunchedEffect(playlistInfo, songs, downloadedSongIds) {
        val info = playlistInfo ?: return@LaunchedEffect
        if (info.isLocal || info.id in setOf("liked", "downloaded", "LP_LIKED", "LP_DOWNLOADED", "LM")) return@LaunchedEffect
        val ids = songs.map { it.id }.distinct()
        val downloaded = ids.count { it in downloadedSongIds }
        if (downloaded < 2 || downloaded * 5 < ids.size * 4) return@LaunchedEffect
        val prefs = context.getSharedPreferences("hgz_listas", android.content.Context.MODE_PRIVATE)
        val previous =
            prefs.getString(info.id, null)?.let { saved ->
                runCatching {
                    val array = org.json.JSONObject(saved).getJSONArray("canciones")
                    List(array.length()) { array.getString(it) }
                }.getOrNull()
            }
        val lista =
            org.json.JSONObject()
                .put("nombre", info.title)
                .put("portada", info.thumbnail.orEmpty())
                .put("canciones", org.json.JSONArray((previous.orEmpty() + ids).distinct()))
        prefs.edit().putString(info.id, lista.toString()).apply()
    }
''')
# "y" no es un álbum: sale de leer mal "Artista y Artista"
change(folders, '.filter { !it.album?.name.isNullOrBlank() }',
       '.filter { (it.album?.name?.trim()?.length ?: 0) > 1 }')
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
print('LISTO')
