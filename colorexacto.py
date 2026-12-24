f = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/theme/CommonTheme.kt'
k = open(f, encoding='utf-8').read()
old = '    if (seed == DefaultThemeColor || scheme.isLegible(isDark)) return scheme\n'
new = '''    val custom = seed != null && seed != DefaultThemeColor && !seedFromArtwork
    if (custom && !Settings.shared.materialYouEnabled) return scheme.withExactColor(seed!!, isDark)
''' + old
assert k.count(old) == 1 and 'withExactColor' not in k, 'No se pudo aplicar'
k = k.replace(old, new)
k += '''
private fun textOn(color: Color): Color = if (color.luminance() > 0.18f) Color.Black else Color.White

// Usa la variante elegida tal cual en botones, mini reproductor y fondos
private fun ColorScheme.withExactColor(
    color: Color,
    isDark: Boolean,
): ColorScheme {
    val accent =
        when {
            isDark && color.luminance() < 0.2f -> lerp(color, Color.White, 0.4f)
            !isDark && color.luminance() > 0.35f -> lerp(color, Color.Black, 0.4f)
            else -> color
        }
    val soft = lerp(color, surface, 0.3f)

    fun tint(base: Color) = lerp(base, color, 0.14f)
    return copy(
        primary = accent,
        onPrimary = textOn(accent),
        primaryContainer = color,
        onPrimaryContainer = textOn(color),
        secondaryContainer = soft,
        onSecondaryContainer = textOn(soft),
        surface = tint(surface),
        background = tint(background),
        surfaceContainerLow = tint(surfaceContainerLow),
        surfaceContainer = tint(surfaceContainer),
        surfaceContainerHigh = tint(surfaceContainerHigh),
        surfaceContainerHighest = tint(surfaceContainerHighest),
    )
}
'''
for line in ['androidx.compose.ui.graphics.lerp', 'androidx.compose.ui.graphics.luminance']:
    if 'import ' + line + '\n' not in k:
        k = k.replace('import ', 'import ' + line + '\nimport ', 1)
open(f, 'w', encoding='utf-8').write(k)
print('LISTO')
