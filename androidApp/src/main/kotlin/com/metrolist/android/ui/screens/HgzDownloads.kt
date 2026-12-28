package com.metrolist.android.ui.screens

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
    saved: Collection<Any?>,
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
            val cover = playlist.thumbnailUrl ?: downloaded[present.first()]?.thumbnail
            folders += HgzFolder(playlist.name, present, "Lista", cover)
            used += present
        }
    }
    for (entry in saved) {
        val lista = runCatching { org.json.JSONObject(entry as String) }.getOrNull() ?: continue
        val canciones = lista.getJSONArray("canciones")
        val present = (0 until canciones.length()).map { canciones.getString(it) }.filter { it in downloaded }.toSet()
        val name =
            lista.optString("nombre").ifEmpty {
                database.dao().findPlaylistEntity(lista.optString("id"))?.name ?: "Lista descargada"
            }
        if (present.size >= 2 && folders.none { it.ids == present || (it.name == name && name != "Lista descargada") }) {
            val cover = lista.optString("portada").ifEmpty { downloaded[present.first()]?.thumbnail }
            folders += HgzFolder(name, present, "Lista", cover)
            used += present
        }
    }
    // Listas y mixes que la app ya recuerda como descargados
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
    songs
        .filter { (it.album?.name?.trim()?.length ?: 0) > 1 }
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
    val context = androidx.compose.ui.platform.LocalContext.current
    val folders by produceState<List<HgzFolder>?>(initialValue = null, database) {
        database.dao().cachedAudioByKind(KIND_DOWNLOAD).collectLatest { entries ->
            value =
                withContext(Dispatchers.IO) {
                    val stored = database.dao().getSongsByIds(entries.map { it.songId }).associateBy { it.id }
                    val saved = context.getSharedPreferences("hgz_listas", android.content.Context.MODE_PRIVATE).all.values
                    buildFolders(database, entries.map { it.toSongItem(stored[it.songId]) }, saved)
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
