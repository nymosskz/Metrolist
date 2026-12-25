fondo = 'androidApp/src/main/kotlin/com/metrolist/android/ui/theme/HgzBackground.kt'
f = open(fondo, encoding='utf-8').read()
anchor = '    CompositionLocalProvider(\n        LocalInsideHgzBackground provides true,'
assert f.count(anchor) == 1 and 'PreguntarNombre' not in f, 'No se pudo aplicar'
f = f.replace(anchor, '    PreguntarNombre()\n' + anchor)
f += '''
@Composable
private fun PreguntarNombre() {
    val context = LocalContext.current
    val prefs = preferences(context)
    val abierto =
        remember {
            mutableStateOf(
                !prefs.getBoolean("hgz_preguntado", false) &&
                    prefs.getString("hgz_nombre", "").isNullOrBlank(),
            )
        }
    if (!abierto.value) return
    val nombre = remember { mutableStateOf("") }

    fun cerrar(valor: String) {
        prefs
            .edit()
            .putString("hgz_nombre", valor.trim())
            .putBoolean("hgz_preguntado", true)
            .apply()
        abierto.value = false
    }
    androidx.compose.material3.AlertDialog(
        onDismissRequest = { cerrar("") },
        title = { Text("¿Cómo te llamas?") },
        text = {
            androidx.compose.material3.OutlinedTextField(
                value = nombre.value,
                onValueChange = { nombre.value = it.take(20) },
                label = { Text("Tu nombre") },
                singleLine = true,
            )
        },
        confirmButton = {
            Button(onClick = { cerrar(nombre.value) }) { Text("Guardar") }
        },
        dismissButton = {
            OutlinedButton(onClick = { cerrar("") }) { Text("Omitir") }
        },
    )
}
'''
open(fondo, 'w', encoding='utf-8').write(f)
print('LISTO')
