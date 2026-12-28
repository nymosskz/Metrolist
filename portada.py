f = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens/AutoPlaylistScreen.kt'
s = open(f, encoding='utf-8').read()

def change(old, new):
    global s
    assert s.count(old) == 1, 'No se pudo aplicar (¿ya estaba aplicado?): ' + old
    s = s.replace(old, new)

change('    val name = folderName\n', '''    var folderCover by androidx.compose.runtime.saveable.rememberSaveable { mutableStateOf("") }
    val name = folderName
''')
change('            folderName = folder.name\n', '''            folderName = folder.name
            folderCover = folder.cover.orEmpty()
''')
change('val folder = remember(name, folderIds) { HgzFolder(name, folderIds.toSet()) }',
       'val folder = remember(name, folderIds) { HgzFolder(name, folderIds.toSet(), cover = folderCover.ifEmpty { null }) }')
change('thumbnail = collectionCovers[currentType],\n                            customThumbnail = collectionCovers[currentType],',
       'thumbnail = hgzFolder?.cover ?: collectionCovers[currentType],\n                            customThumbnail = hgzFolder?.cover ?: collectionCovers[currentType],')
change('cover = libraryCover(currentType).takeIf { collectionCovers[currentType] == null },',
       'cover = libraryCover(currentType).takeIf { hgzFolder?.cover == null && collectionCovers[currentType] == null },')
open(f, 'w', encoding='utf-8').write(s)
print('LISTO')
