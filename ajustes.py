theme = 'androidApp/src/main/kotlin/com/metrolist/android/ui/theme'
shared = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/settings'
back, upd = f'{theme}/HgzBackground.kt', f'{theme}/HgzUpdate.kt'
controls, reg = f'{shared}/SettingsFeatureControls.kt', f'{shared}/AppearanceSettingsRegistration.kt'
files = {p: open(p, encoding='utf-8').read() for p in [back, upd, controls, reg]}

def change(path, old, new):
    assert files[path].count(old) == 1, 'No se pudo aplicar: ' + old
    files[path] = files[path].replace(old, new)

def block(path, start, end, new):
    s = files[path]
    a, b = s.index(start), s.index(end)
    files[path] = s[:a] + new + s[b:]

assert 'HgzPhotoDialog' not in files[back], 'Ya estaba aplicado'

# 1. Apartado propio en Apariencia, fuera de "Color del tema"
change(controls, '        LocalHgzBackgroundSettings.current?.invoke()\n', '')
change(reg, '        group("theme", stringResource(Res.string.appearance_theme)) {', '''        if (host.platform != SettingsPlatform.DESKTOP) {
            group("hgz", "HGZ Music") {
                custom(
                    id = "hgzPersonal",
                    title = "Personalización",
                    description = "Tu nombre y tu foto de fondo",
                ) {
                    LocalHgzBackgroundSettings.current?.invoke()
                }
            }
        }
        group("theme", stringResource(Res.string.appearance_theme)) {''')

# 2. Zoom y posición de la foto
change(back, 'var dim by mutableFloatStateOf(-1f)\n', '''var dim by mutableFloatStateOf(-1f)
    var zoom by mutableFloatStateOf(1f)
    var x by mutableFloatStateOf(0f)
    var y by mutableFloatStateOf(0f)
''')
change(back, 'if (HgzBg.dim < 0f) HgzBg.dim = preferences(context).getFloat("dim", 0.55f)', '''if (HgzBg.dim < 0f) {
        val saved = preferences(context)
        HgzBg.dim = saved.getFloat("dim", 0.55f)
        HgzBg.zoom = saved.getFloat("zoom", 1f)
        HgzBg.x = saved.getFloat("x", 0f)
        HgzBg.y = saved.getFloat("y", 0f)
    }''')
change(back, 'Image(image, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)', 'HgzPhoto(image)')

block(back, '@Composable\nprivate fun HgzBackgroundSettings()', '@Composable\nprivate fun PreguntarNombre()', '''@Composable
private fun HgzPhoto(image: androidx.compose.ui.graphics.ImageBitmap) {
    Image(
        bitmap = image,
        contentDescription = null,
        modifier =
            Modifier.fillMaxSize().graphicsLayer {
                scaleX = HgzBg.zoom
                scaleY = HgzBg.zoom
                transformOrigin = TransformOrigin((HgzBg.x + 1f) / 2f, (HgzBg.y + 1f) / 2f)
            },
        contentScale = ContentScale.Crop,
        alignment = BiasAlignment(HgzBg.x, HgzBg.y),
    )
}

@Composable
private fun HgzBackgroundSettings() {
    val context = LocalContext.current
    val photoOpen = remember { mutableStateOf(false) }
    val nameOpen = remember { mutableStateOf(false) }
    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Personalización", style = MaterialTheme.typography.titleMedium)
        OutlinedButton(onClick = { nameOpen.value = true }, modifier = Modifier.fillMaxWidth()) {
            Text("Tu nombre para el saludo")
        }
        OutlinedButton(onClick = { photoOpen.value = true }, modifier = Modifier.fillMaxWidth()) {
            Text("Foto de fondo")
        }
    }
    if (photoOpen.value) HgzPhotoDialog { photoOpen.value = false }
    if (nameOpen.value) {
        val name = remember { mutableStateOf(preferences(context).getString("hgz_nombre", "").orEmpty()) }
        AlertDialog(
            onDismissRequest = { nameOpen.value = false },
            title = { Text("Tu nombre") },
            text = {
                OutlinedTextField(value = name.value, onValueChange = { name.value = it.take(20) }, singleLine = true)
            },
            confirmButton = {
                Button(onClick = {
                    preferences(context).edit().putString("hgz_nombre", name.value.trim()).apply()
                    nameOpen.value = false
                }) { Text("Guardar") }
            },
            dismissButton = { TextButton(onClick = { nameOpen.value = false }) { Text("Cancelar") } },
        )
    }
}

@Composable
private fun HgzSlider(
    label: String,
    value: Float,
    range: ClosedFloatingPointRange<Float>,
    onChange: (Float) -> Unit,
) {
    Text(label)
    Slider(value = value, onValueChange = onChange, valueRange = range)
}

@Composable
private fun HgzPhotoDialog(onClose: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val before = remember { listOf(HgzBg.dim, HgzBg.zoom, HgzBg.x, HgzBg.y) }
    val photo by produceState<Bitmap?>(initialValue = null, key1 = HgzBg.version) {
        value = withContext(Dispatchers.IO) { runCatching { loadPhoto(context) }.getOrNull() }
    }
    val picker =
        rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
            if (uri != null) {
                scope.launch {
                    withContext(Dispatchers.IO) { runCatching { savePhoto(context, uri) } }
                    HgzBg.zoom = 1f
                    HgzBg.x = 0f
                    HgzBg.y = 0f
                    HgzBg.version++
                }
            }
        }

    fun cancel() {
        HgzBg.dim = before[0]
        HgzBg.zoom = before[1]
        HgzBg.x = before[2]
        HgzBg.y = before[3]
        onClose()
    }
    AlertDialog(
        onDismissRequest = { cancel() },
        title = { Text("Foto de fondo") },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                val current = photo
                if (current != null) {
                    Box(Modifier.size(135.dp, 240.dp).clipToBounds()) {
                        HgzPhoto(remember(current) { current.asImageBitmap() })
                    }
                }
                Button(
                    onClick = {
                        picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                    },
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Elegir foto") }
                if (current != null) {
                    HgzSlider("Opacidad de la foto", 1f - HgzBg.dim, 0.05f..1f) { HgzBg.dim = 1f - it }
                    HgzSlider("Zoom", HgzBg.zoom, 1f..3f) { HgzBg.zoom = it }
                    HgzSlider("Mover a los lados", HgzBg.x, -1f..1f) { HgzBg.x = it }
                    HgzSlider("Mover arriba y abajo", HgzBg.y, -1f..1f) { HgzBg.y = it }
                    TextButton(onClick = {
                        photoFile(context).delete()
                        HgzBg.version++
                    }) { Text("Quitar foto") }
                }
            }
        },
        confirmButton = {
            Button(onClick = {
                preferences(context)
                    .edit()
                    .putFloat("dim", HgzBg.dim)
                    .putFloat("zoom", HgzBg.zoom)
                    .putFloat("x", HgzBg.x)
                    .putFloat("y", HgzBg.y)
                    .apply()
                onClose()
            }) { Text("Aceptar") }
        },
        dismissButton = { TextButton(onClick = { cancel() }) { Text("Cancelar") } },
    )
}

''')
for line in ['androidx.compose.foundation.layout.Arrangement', 'androidx.compose.foundation.layout.fillMaxWidth',
             'androidx.compose.foundation.layout.padding', 'androidx.compose.foundation.layout.size',
             'androidx.compose.foundation.rememberScrollState', 'androidx.compose.foundation.verticalScroll',
             'androidx.compose.material3.AlertDialog', 'androidx.compose.material3.OutlinedTextField',
             'androidx.compose.material3.TextButton', 'androidx.compose.ui.Alignment',
             'androidx.compose.ui.BiasAlignment', 'androidx.compose.ui.draw.clipToBounds',
             'androidx.compose.ui.graphics.TransformOrigin', 'androidx.compose.ui.graphics.graphicsLayer',
             'androidx.compose.ui.unit.dp']:
    if f'import {line}\n' not in files[back]:
        files[back] = files[back].replace('import ', f'import {line}\nimport ', 1)

# 3. Novedades antes de actualizar
change(upd, 'private fun latestRelease(): Pair<String, String>? {', 'private fun latestRelease(): Triple<String, String, String>? {')
change(upd, 'return json.getString("tag_name") to link', '''val notes = json.optString("body").takeIf { it != "null" }.orEmpty()
        return Triple(json.getString("tag_name"), link, notes.replace("**", "").replace("#", "").trim())''')
change(upd, '    val link = remember { mutableStateOf<String?>(null) }\n', '''    val link = remember { mutableStateOf<String?>(null) }
    val notes = remember { mutableStateOf<String?>(null) }
''')
change(upd, '''                                link.value = release.second
''', '''                                link.value = release.second
                                notes.value = release.third.ifEmpty { "Mejoras y correcciones." }
''')
change(upd, '        if (message.value.isNotEmpty()) Text(message.value)\n', '''        if (message.value.isNotEmpty()) Text(message.value)
    }
    val news = notes.value
    if (news != null) {
        androidx.compose.material3.AlertDialog(
            onDismissRequest = { notes.value = null },
            title = { Text("Novedades") },
            text = {
                Column(
                    androidx.compose.ui.Modifier.verticalScroll(androidx.compose.foundation.rememberScrollState()),
                ) { Text(news) }
            },
            confirmButton = {
                Button(onClick = { notes.value = null }) { Text("Entendido") }
            },
        )
''')
change(upd, 'import androidx.compose.foundation.layout.Column\n',
       'import androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.verticalScroll\n')
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
print('LISTO')
