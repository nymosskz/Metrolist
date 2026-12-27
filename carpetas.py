base = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens'
screen = f'{base}/AutoPlaylistScreen.kt'
s = open(screen, encoding='utf-8').read()

def change(old, new):
    global s
    assert s.count(old) == 1, 'No se pudo aplicar (¿ya estaba aplicado?): ' + old
    s = s.replace(old, new)

change('''@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AutoPlaylistScreen(
    type: String,''', '''@Composable
fun AutoPlaylistScreen(
    type: String,
    onBackClick: () -> Unit = {},
    onArtistClick: ((String) -> Unit)? = null,
    onAlbumClick: ((String) -> Unit)? = null,
    onOpenDownloadQueue: () -> Unit = {},
) {
    var folderName by androidx.compose.runtime.saveable.rememberSaveable { mutableStateOf<String?>(null) }
    var folderIds by androidx.compose.runtime.saveable.rememberSaveable { mutableStateOf(ArrayList<String>()) }
    val name = folderName
    if (type != "downloaded") {
        HgzCollection(type, onBackClick, onArtistClick, onAlbumClick, onOpenDownloadQueue)
    } else if (name == null) {
        HgzDownloadFolders(onBackClick, onOpenDownloadQueue) { folder ->
            folderIds = ArrayList(folder.ids)
            folderName = folder.name
        }
    } else {
        androidx.activity.compose.BackHandler { folderName = null }
        val folder = remember(name, folderIds) { HgzFolder(name, folderIds.toSet()) }
        HgzCollection(type, { folderName = null }, onArtistClick, onAlbumClick, onOpenDownloadQueue, folder)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun HgzCollection(
    type: String,''')
change('''    onOpenDownloadQueue: () -> Unit = {},
) {
    val playerConnection''', '''    onOpenDownloadQueue: () -> Unit = {},
    hgzFolder: HgzFolder? = null,
) {
    val playerConnection''')
change('"downloaded" to stringResource(Res.string.filter_downloaded),',
       '"downloaded" to (hgzFolder?.name ?: stringResource(Res.string.filter_downloaded)),')
change('database.dao().cachedAudioByKind(KIND_DOWNLOAD).collectLatest { downloadedSongs ->',
       '''database.dao().cachedAudioByKind(KIND_DOWNLOAD).collectLatest { all ->
                    val downloadedSongs =
                        if (hgzFolder == null) all else all.filter { it.songId in hgzFolder.ids }''')
# Dentro de una carpeta, "quitar todo" solo borra esa carpeta
change('songDownloadManager.clearDownloads()', '''if (hgzFolder == null) {
                                        songDownloadManager.clearDownloads()
                                    } else {
                                        songs.toList().filterNot { songDownloadManager.removeDownload(it) }.isEmpty()
                                    }''')

FOLDERS = '''package com.metrolist.android.ui.screens

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ListItem
import androidx.compose.material3.ListItemDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import com.metrolist.android.LocalMiniPlayerBottomInset
import com.metrolist.android.playback.SongDownloadManager
import com.metrolist.shared.db.MusicDatabase
import com.metrolist.shared.db.entities.KIND_DOWNLOAD
import com.metrolist.shared.db.entities.toSongItem
import com.metrolist.shared.model.SongItem
import com.metrolist.shared.state.GlobalYouTubeRepository
import com.metrolist.shared.ui.icons.MetrolistIcons
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext
import org.koin.compose.koinInject

data class HgzFolder(
    val name: String,
    val ids: Set<String>,
    val kind: String = "",
    val cover: String? = null,
)

// Primero las listas, luego los álbumes con 2 o más canciones y al final las canciones individuales
private suspend fun buildFolders(
    database: MusicDatabase,
    songs: List<SongItem>,
): List<HgzFolder> {
    val downloaded = songs.associateBy { it.id }
    val folders = mutableListOf<HgzFolder>()
    val used = mutableSetOf<String>()
    for (row in database.dao().playlistsByNameAsc().first()) {
        val playlist = row.playlist
        var ids =
            database
                .dao()
                .playlistSongs(playlist.id)
                .first()
                .map { it.song.id }
                .toSet()
        val browseId = playlist.browseId
        if (ids.isEmpty() && !playlist.isLocal && browseId != null) {
            ids = runCatching { GlobalYouTubeRepository.instance.playlistSongIds(browseId) }.getOrDefault(emptySet())
        }
        val present = ids.filter { it in downloaded }.toSet()
        if (present.size >= 2) {
            folders += HgzFolder(playlist.name, present, "Lista", downloaded[present.first()]?.thumbnail)
            used += present
        }
    }
    songs
        .filter { !it.album?.name.isNullOrBlank() }
        .groupBy { it.album?.name.orEmpty() to it.artists.firstOrNull()?.name }
        .values
        .filter { group -> group.size >= 2 && group.any { it.id !in used } }
        .sortedBy { it.first().album?.name }
        .forEach { group ->
            val ids = group.map { it.id }.toSet()
            folders += HgzFolder(group.first().album?.name.orEmpty(), ids, "Álbum", group.first().thumbnail)
        }
    val grouped = folders.flatMapTo(mutableSetOf()) { it.ids }
    val loose = songs.filter { it.id !in grouped }
    if (loose.isNotEmpty()) {
        folders += HgzFolder("Canciones", loose.map { it.id }.toSet(), "", loose.first().thumbnail)
    }
    return folders
}

@Composable
fun HgzDownloadFolders(
    onBackClick: () -> Unit,
    onOpenDownloadQueue: () -> Unit,
    onOpen: (HgzFolder) -> Unit,
) {
    val database: MusicDatabase = koinInject()
    val manager: SongDownloadManager = koinInject()
    val folders by produceState<List<HgzFolder>?>(initialValue = null, database) {
        database.dao().cachedAudioByKind(KIND_DOWNLOAD).collectLatest { entries ->
            value =
                withContext(Dispatchers.IO) {
                    val stored = database.dao().getSongsByIds(entries.map { it.songId }).associateBy { it.id }
                    buildFolders(database, entries.map { it.toSongItem(stored[it.songId]) })
                }
        }
    }
    Column(Modifier.fillMaxSize().statusBarsPadding()) {
        Row(Modifier.padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(onClick = onBackClick) {
                Icon(MetrolistIcons.AutoMirrored.Filled.ArrowBack, contentDescription = "Volver")
            }
            Text("Descargado", style = MaterialTheme.typography.headlineSmall)
        }
        LazyColumn(contentPadding = PaddingValues(bottom = LocalMiniPlayerBottomInset.current + 16.dp)) {
            item {
                DownloadQueuePanel(manager = manager, onSeeAll = onOpenDownloadQueue, modifier = Modifier.padding(16.dp, 0.dp))
            }
            val list = folders
            if (list != null && list.isEmpty()) {
                item { Text("Aún no tienes descargas", Modifier.padding(16.dp)) }
            }
            items(list.orEmpty()) { folder ->
                ListItem(
                    headlineContent = { Text(folder.name, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                    supportingContent = { Text(listOf(folder.kind, "${folder.ids.size} canciones").filter { it.isNotEmpty() }.joinToString(" • ")) },
                    leadingContent = {
                        AsyncImage(
                            model = folder.cover,
                            contentDescription = null,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.size(56.dp).clip(RoundedCornerShape(8.dp)),
                        )
                    },
                    colors = ListItemDefaults.colors(containerColor = Color.Transparent),
                    modifier = Modifier.clickable { onOpen(folder) },
                )
            }
        }
    }
}
'''
imports = [l for l in s.split('\n') if 'DownloadQueuePanel' in l and l.startswith('import ')]
if imports:
    FOLDERS = FOLDERS.replace('import coil3.compose.AsyncImage\n', 'import coil3.compose.AsyncImage\n' + imports[0] + '\n')
open(screen, 'w', encoding='utf-8').write(s)
open(f'{base}/HgzDownloads.kt', 'w', encoding='utf-8').write(FOLDERS)
print('LISTO')
