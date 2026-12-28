base = 'androidApp/src/main/kotlin/com/metrolist/android/ui'
action = f'{base}/menu/MediaDownloadAction.kt'
folders = f'{base}/screens/HgzDownloads.kt'
files = {p: open(p, encoding='utf-8').read() for p in [action, folders]}

def change(path, old, new):
    assert files[path].count(old) == 1, 'No se pudo aplicar: ' + old
    files[path] = files[path].replace(old, new)

assert 'hgz_listas' not in files[action], 'Ya estaba aplicado'
old = 'val count = downloadManager.downloadAll(songs, (item as? PlaylistItem)?.id)'
# Guarda nombre, portada y canciones de la lista que se descarga
change(action, old, '''if (item is PlaylistItem && !item.id.startsWith("auto:")) {
                                    val lista =
                                        org.json.JSONObject()
                                            .put("nombre", item.title)
                                            .put("portada", item.thumbnail.orEmpty())
                                            .put("canciones", org.json.JSONArray(songs.map { it.id }))
                                    context
                                        .getSharedPreferences("hgz_listas", android.content.Context.MODE_PRIVATE)
                                        .edit()
                                        .putString(item.id, lista.toString())
                                        .apply()
                                }
                                ''' + old)

change(folders, '''    database: MusicDatabase,
    songs: List<SongItem>,
): List<HgzFolder> {''', '''    database: MusicDatabase,
    songs: List<SongItem>,
    saved: Collection<Any?>,
): List<HgzFolder> {''')
change(folders, 'folders += HgzFolder(playlist.name, present, "Lista", downloaded[present.first()]?.thumbnail)',
       '''val cover = playlist.thumbnailUrl ?: downloaded[present.first()]?.thumbnail
            folders += HgzFolder(playlist.name, present, "Lista", cover)''')
change(folders, '''    songs
        .filter { !it.album?.name.isNullOrBlank() }''', '''    for (entry in saved) {
        val lista = runCatching { org.json.JSONObject(entry as String) }.getOrNull() ?: continue
        val canciones = lista.getJSONArray("canciones")
        val present = (0 until canciones.length()).map { canciones.getString(it) }.filter { it in downloaded }.toSet()
        val name = lista.getString("nombre")
        if (present.size >= 2 && folders.none { it.name == name }) {
            val cover = lista.optString("portada").ifEmpty { downloaded[present.first()]?.thumbnail }
            folders += HgzFolder(name, present, "Lista", cover)
            used += present
        }
    }
    songs
        .filter { !it.album?.name.isNullOrBlank() }''')
change(folders, '    val manager: SongDownloadManager = koinInject()\n', '''    val manager: SongDownloadManager = koinInject()
    val context = androidx.compose.ui.platform.LocalContext.current
''')
change(folders, 'buildFolders(database, entries.map { it.toSongItem(stored[it.songId]) })',
       '''val saved = context.getSharedPreferences("hgz_listas", android.content.Context.MODE_PRIVATE).all.values
                    buildFolders(database, entries.map { it.toSongItem(stored[it.songId]) }, saved)''')
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
print('LISTO')
