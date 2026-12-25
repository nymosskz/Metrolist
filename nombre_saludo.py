home = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens/HomeScreen.kt'
fondo = 'androidApp/src/main/kotlin/com/metrolist/android/ui/theme/HgzBackground.kt'
h = open(home, encoding='utf-8').read()
f = open(fondo, encoding='utf-8').read()

def change(text, old, new):
    assert text.count(old) == 1, 'No se pudo aplicar: ' + old
    return text.replace(old, new)

assert 'hgz_nombre' not in f, 'Ya estaba aplicado'
h = change(h, '60_000L', '20_000L')
h = change(h, 'text = "$saludo Bienvenido a HGZ Music",', 'text = saludoConNombre,')
h = change(h, '''                        Text(
                            text = saludoConNombre,''', '''                        val nombre =
                            androidx.compose.ui.platform.LocalContext.current
                                .getSharedPreferences("hgz", android.content.Context.MODE_PRIVATE)
                                .getString("hgz_nombre", "")
                                .orEmpty()
                                .trim()
                        val saludoConNombre =
                            if (nombre.isEmpty()) saludo else saludo.removeSuffix("!") + ", $nombre!"
                        Text(
                            text = saludoConNombre,''')

f = change(f, '''    Column {
        Text("Foto de fondo"''', '''    Column {
        val nombre =
            androidx.compose.runtime.remember {
                androidx.compose.runtime.mutableStateOf(
                    preferences(context).getString("hgz_nombre", "").orEmpty(),
                )
            }
        androidx.compose.material3.OutlinedTextField(
            value = nombre.value,
            onValueChange = {
                nombre.value = it.take(20)
                preferences(context).edit().putString("hgz_nombre", nombre.value).apply()
            },
            label = { Text("Tu nombre para el saludo") },
            singleLine = true,
        )
        Text("Foto de fondo"''')
open(home, 'w', encoding='utf-8').write(h)
open(fondo, 'w', encoding='utf-8').write(f)
print('LISTO')
