f = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/settings/SettingsFeatureControls.kt'
k = open(f, encoding='utf-8').read()
start = k.index('    val variants = List(11)')
end = k.index('private fun Color.toHexRgb(): String {')
new = '''    val variants = List(11) { colorVariant(hue, it / 10f) }
    val pickVariant = { fraction: Float ->
        position = fraction.coerceIn(0f, 1f)
        latestOnPick(colorVariant(hue, position))
    }
    Canvas(
        Modifier
            .fillMaxWidth()
            .height(36.dp)
            .pointerInput(Unit) { detectTapGestures { pickVariant(it.x / size.width) } }
            .pointerInput(Unit) {
                detectHorizontalDragGestures { change, _ -> pickVariant(change.position.x / size.width) }
            },
    ) {
        drawRect(androidx.compose.ui.graphics.Brush.horizontalGradient(variants))
        val x = size.width * position
        val top = androidx.compose.ui.geometry.Offset(x, 0f)
        val bottom = androidx.compose.ui.geometry.Offset(x, size.height)
        drawLine(marker, top, bottom, 4.dp.toPx())
    }
}

'''
k = k[:start] + new + k[end:]
open(f, 'w', encoding='utf-8').write(k)
print('LISTO')
