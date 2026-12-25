f = 'androidApp/src/main/kotlin/com/metrolist/android/ui/screens/HomeScreen.kt'
s = open(f, encoding='utf-8').read()
start = s.index('                item(key = "hgz_saludo") {')
end = s.index('                if (isTv) {', start)
new = '''                item(key = "hgz_saludo") {
                    val inicio =
                        androidx.compose.runtime.saveable.rememberSaveable { System.currentTimeMillis() }
                    val restante = 60_000L - (System.currentTimeMillis() - inicio)
                    val visible =
                        androidx.compose.runtime.remember {
                            androidx.compose.runtime.mutableStateOf(restante > 0)
                        }
                    androidx.compose.runtime.LaunchedEffect(Unit) {
                        kotlinx.coroutines.delay(restante.coerceAtLeast(0L))
                        visible.value = false
                    }
                    if (visible.value) {
                        val hour = java.util.Calendar.getInstance().get(java.util.Calendar.HOUR_OF_DAY)
                        val saludo =
                            when (hour) {
                                in 5..11 -> "¡Buenos días!"
                                in 12..18 -> "¡Buenas tardes!"
                                else -> "¡Buenas noches!"
                            }
                        Text(
                            text = "$saludo Bienvenido a HGZ Music",
                            style = MaterialTheme.typography.titleSmall,
                            modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp),
                        )
                    }
                }
'''
open(f, 'w', encoding='utf-8').write(s[:start] + new + s[end:])
print('LISTO')
