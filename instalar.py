foss = 'androidApp/src/foss/AndroidManifest.xml'
update = 'androidApp/src/main/kotlin/com/metrolist/android/ui/theme/HgzUpdate.kt'
files = {p: open(p, encoding='utf-8').read() for p in [foss, update]}

def change(path, old, new):
    assert files[path].count(old) == 1, 'No se pudo aplicar (¿ya estaba aplicado?): ' + old
    files[path] = files[path].replace(old, new)

# La variante foss quitaba el permiso para instalar
change(foss, '''    <uses-permission
        android:name="android.permission.REQUEST_INSTALL_PACKAGES"
        tools:node="remove" />
''', '')
change(update, 'runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(download))) }',
       '''if (android.os.Build.VERSION.SDK_INT >= 26 && !context.packageManager.canRequestPackageInstalls()) {
                    message.value = "Permite instalar apps y vuelve a tocar el botón"
                    context.startActivity(
                        Intent(
                            android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                            Uri.parse("package:" + context.packageName),
                        ),
                    )
                } else if (!download.endsWith(".apk")) {
                    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(download)))
                } else if (message.value != "Descargando...") {
                    message.value = "Descargando..."
                    scope.launch {
                        val apk = withContext(Dispatchers.IO) { runCatching { downloadApk(context, download) } }
                        apk
                            .onSuccess {
                                message.value = ""
                                install(context, it)
                            }.onFailure { message.value = "No se pudo descargar. Inténtalo de nuevo." }
                    }
                }''')
files[update] += '''
private fun downloadApk(
    context: android.content.Context,
    link: String,
): java.io.File {
    val folder = java.io.File(context.cacheDir, "shared_apks").apply { mkdirs() }
    val file = java.io.File(folder, "hgz-music.apk")
    val connection = URL(link).openConnection() as HttpURLConnection
    connection.connectTimeout = 15_000
    connection.readTimeout = 30_000
    try {
        check(connection.responseCode == 200)
        connection.inputStream.use { input -> file.outputStream().use { input.copyTo(it) } }
    } finally {
        connection.disconnect()
    }
    return file
}

private fun install(
    context: android.content.Context,
    file: java.io.File,
) {
    val uri = androidx.core.content.FileProvider.getUriForFile(context, context.packageName + ".fileprovider", file)
    context.startActivity(
        Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK),
    )
}
'''
for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
print('LISTO')
