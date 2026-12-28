f = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens/HgzDownloads.kt'
s = open(f, encoding='utf-8').read()
anchor = '''    songs
        .filter { !it.album?.name.isNullOrBlank() }'''
assert s.count(anchor) == 1 and 'DownloadedPlaylists' not in s, 'No se pudo aplicar (¿ya estaba aplicado?)'
loop = '''    // Listas y mixes que la app ya recuerda como descargados
    for (id in com.metrolist.shared.storage.DownloadedPlaylists.ids()) {
        val entity = database.dao().findPlaylistEntity(id)
        var ids =
            database
                .dao()
                .playlistSongs(entity?.id ?: id)
                .first()
                .map { it.song.id }
                .toSet()
        if (ids.isEmpty()) {
            ids = runCatching { GlobalYouTubeRepository.instance.playlistSongIds(id) }.getOrDefault(emptySet())
        }
        val present = ids.filter { it in downloaded }.toSet()
        val name = entity?.name ?: "Mix descargado"
        if (present.size >= 2 && folders.none { it.ids == present || (entity != null && it.name == name) }) {
            val cover = entity?.thumbnailUrl ?: downloaded[present.first()]?.thumbnail
            folders += HgzFolder(name, present, "Lista", cover)
            used += present
        }
    }
'''
open(f, 'w', encoding='utf-8').write(s.replace(anchor, loop + anchor))
print('LISTO')
