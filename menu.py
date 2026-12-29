menu = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/AccountMenu.kt'
screen = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens/AutoPlaylistScreen.kt'
files = {p: open(p, encoding='utf-8').read() for p in [menu, screen]}

def change(path, old, new):
    assert files[path].count(old) == 1, 'No se pudo aplicar: ' + old
    files[path] = files[path].replace(old, new)

assert 'LocalHgzAboutExtra' not in files[menu], 'Ya estaba aplicado'
anchor = '''        Column(
            modifier = Modifier.fillMaxWidth().expressiveEntrance(4)'''
change(menu, anchor, '''        Column(
            modifier = Modifier.fillMaxWidth(),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            com.metrolist.shared.ui.screens.LocalHgzAboutExtra.current?.invoke()
        }

''' + anchor)

change(screen, '    hgzFolder: HgzFolder? = null,\n) {\n', '''    hgzFolder: HgzFolder? = null,
) {
    val hgzContext = androidx.compose.ui.platform.LocalContext.current
''')
change(screen, 'songs.toList().filterNot { songDownloadManager.removeDownload(it) }.isEmpty()',
       '''val prefs = hgzContext.getSharedPreferences("hgz_listas", android.content.Context.MODE_PRIVATE)
                                        val shared = mutableSetOf<String>()
                                        prefs.all.forEach { (key, value) ->
                                            val list =
                                                runCatching { org.json.JSONObject(value as String) }.getOrNull()
                                                    ?: return@forEach
                                            if (list.optString("nombre") == hgzFolder.name) {
                                                prefs.edit().remove(key).apply()
                                            } else {
                                                val ids = list.getJSONArray("canciones")
                                                repeat(ids.length()) { shared += ids.getString(it) }
                                            }
                                        }
                                        songs
                                            .toList()
                                            .filter { it.id !in shared }
                                            .filterNot { songDownloadManager.removeDownload(it) }
                                            .isEmpty()''')
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
print('LISTO')
