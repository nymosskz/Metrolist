f = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/settings/SettingsFeatureControls.kt'
k = open(f, encoding='utf-8').read()
anchor = '        val hexText = hex.text.toString()\n'
assert k.count(anchor) == 1 and 'ColorSliders(' not in k, 'No se pudo aplicar (¿ya estaba aplicado?)'
call = '''        ColorSliders(selectedColor) { color -> hex.setTextAndPlaceCursorAtEnd(color.toHexRgb()) }

'''
k = k.replace(anchor, call + anchor)
helper = '''@Composable
private fun ColorSliders(
    selected: Color,
    onPick: (Color) -> Unit,
) {
    val max = maxOf(selected.red, selected.green, selected.blue)
    val delta = max - minOf(selected.red, selected.green, selected.blue)
    val selectedHue =
        when {
            delta == 0f -> 0f
            max == selected.red -> (60f * ((selected.green - selected.blue) / delta) + 360f) % 360f
            max == selected.green -> 60f * ((selected.blue - selected.red) / delta) + 120f
            else -> 60f * ((selected.red - selected.green) / delta) + 240f
        }
    val selectedSaturation = if (max == 0f) 0f else delta / max
    var hue by remember { mutableStateOf(selectedHue) }
    var saturation by remember { mutableStateOf(selectedSaturation) }
    LaunchedEffect(selected) {
        if (Color.hsv(hue, saturation, 0.9f).toHexRgb() != selected.toHexRgb()) {
            hue = selectedHue.coerceIn(0f, 360f)
            saturation = selectedSaturation.coerceIn(0f, 1f)
        }
    }
    val rainbow = List(7) { Color.hsv(it * 60f, 0.85f, 0.95f) }
    Text("Color", style = MaterialTheme.typography.labelLarge)
    Canvas(Modifier.fillMaxWidth().height(14.dp)) {
        drawRect(androidx.compose.ui.graphics.Brush.horizontalGradient(rainbow))
    }
    androidx.compose.material3.Slider(
        value = hue,
        onValueChange = {
            hue = it
            onPick(Color.hsv(hue, saturation, 0.9f))
        },
        valueRange = 0f..360f,
    )
    Text("Intensidad", style = MaterialTheme.typography.labelLarge)
    androidx.compose.material3.Slider(
        value = saturation,
        onValueChange = {
            saturation = it
            onPick(Color.hsv(hue, saturation, 0.9f))
        },
        valueRange = 0f..1f,
    )
}

'''
end = 'private fun Color.toHexRgb(): String {'
assert k.count(end) == 1
k = k.replace(end, helper + end)
open(f, 'w', encoding='utf-8').write(k)
print('LISTO')
