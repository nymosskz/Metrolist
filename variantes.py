import re
f = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/settings/SettingsFeatureControls.kt'
k = open(f, encoding='utf-8').read()
start = k.index('@Composable\nprivate fun ColorSliders(')
end = k.index('private fun Color.toHexRgb(): String {')
helper = '''private fun colorVariant(
    hue: Float,
    position: Float,
): Color =
    if (position < 0.5f) {
        Color.hsv(hue, 0.25f + 1.5f * position, 1f)
    } else {
        Color.hsv(hue, 1f, 1f - (position - 0.5f) * 1.2f)
    }

@Composable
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
        }.coerceIn(0f, 360f)
    val saturation = if (max == 0f) 0f else delta / max
    val selectedPosition =
        if (max > 0.99f) {
            ((saturation - 0.25f) / 1.5f).coerceIn(0f, 0.5f)
        } else {
            (0.5f + (1f - max) / 1.2f).coerceIn(0.5f, 1f)
        }
    var hue by remember { mutableStateOf(selectedHue) }
    var position by remember { mutableStateOf(selectedPosition) }
    LaunchedEffect(selected) {
        if (colorVariant(hue, position).toHexRgb() != selected.toHexRgb()) {
            hue = selectedHue
            position = selectedPosition
        }
    }
    val latestOnPick by rememberUpdatedState(onPick)
    val pickHue = { fraction: Float ->
        hue = fraction.coerceIn(0f, 1f) * 360f
        latestOnPick(colorVariant(hue, position))
    }
    val rainbow = List(7) { Color.hsv(it * 60f, 1f, 1f) }
    val marker = MaterialTheme.colorScheme.onSurface
    Text("Color", style = MaterialTheme.typography.labelLarge)
    Canvas(
        Modifier
            .fillMaxWidth()
            .height(36.dp)
            .pointerInput(Unit) { detectTapGestures { pickHue(it.x / size.width) } }
            .pointerInput(Unit) {
                detectHorizontalDragGestures { change, _ -> pickHue(change.position.x / size.width) }
            },
    ) {
        drawRect(androidx.compose.ui.graphics.Brush.horizontalGradient(rainbow))
        val x = size.width * hue / 360f
        drawLine(marker, start.copy(x = x, y = 0f), start.copy(x = x, y = size.height), 4.dp.toPx())
    }
    Text("Variantes", style = MaterialTheme.typography.labelLarge)
    val variants = List(11) { colorVariant(hue, it / 10f) }
    Canvas(Modifier.fillMaxWidth().height(20.dp)) {
        drawRect(androidx.compose.ui.graphics.Brush.horizontalGradient(variants))
    }
    androidx.compose.material3.Slider(
        value = position,
        onValueChange = {
            position = it
            onPick(colorVariant(hue, it))
        },
        valueRange = 0f..1f,
    )
}

'''.replace('start.copy(', 'androidx.compose.ui.geometry.Offset.Zero.copy(')
k = k[:start] + helper + k[end:]
for line in ['androidx.compose.foundation.gestures.detectHorizontalDragGestures',
             'androidx.compose.foundation.gestures.detectTapGestures',
             'androidx.compose.ui.input.pointer.pointerInput']:
    if 'import ' + line + '\n' not in k:
        k = k.replace('import ', 'import ' + line + '\nimport ', 1)
open(f, 'w', encoding='utf-8').write(k)
print('LISTO')
