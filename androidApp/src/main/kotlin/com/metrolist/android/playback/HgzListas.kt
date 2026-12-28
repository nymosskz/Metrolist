package com.metrolist.android.playback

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
