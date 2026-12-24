import glob, os, shutil

A = 'androidApp/src/main'
PKG = f'{A}/kotlin/com/metrolist/android/ui/theme'
CONTROLS = 'shared/src/commonMain/kotlin/com/metrolist/shared/ui/settings/SettingsFeatureControls.kt'
THEME = f'{PKG}/Theme.kt'
APP = f'{A}/kotlin/com/metrolist/android/ui/MetrolistApp.kt'

def read(p): return open(p, encoding='utf-8').read()
def change(files, path, old, new):
    s = files.get(path) or read(path)
    if s.count(old) != 1:
        raise SystemExit(f'No se pudo aplicar en {path} (¿ya estaba aplicado?)')
    files[path] = s.replace(old, new)

files = {}
change(files, THEME, 'FocusOutlineProvider(enabled = isTv, content = content)',
       'FocusOutlineProvider(enabled = isTv) { HgzBackground(content) }')
change(files, APP, 'containerColor = if (pureBlack) Color.Black else MaterialTheme.colorScheme.surface,',
       'containerColor =\n                                    if (pureBlack && !com.metrolist.android.ui.theme.HgzBg.active) {\n'
       '                                        Color.Black\n                                    } else {\n'
       '                                        MaterialTheme.colorScheme.surface\n                                    },')
call = 'ColorSliders(selectedColor) { color -> hex.setTextAndPlaceCursorAtEnd(color.toHexRgb()) }\n'
change(files, CONTROLS, call, call + '        LocalHgzBackgroundSettings.current?.invoke()\n')
files[CONTROLS] += '''
val LocalHgzBackgroundSettings =
    androidx.compose.runtime.staticCompositionLocalOf<(@Composable () -> Unit)?> { null }
'''

NEW = '''package com.metrolist.android.ui.theme

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.media.ExifInterface
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import com.metrolist.shared.ui.settings.LocalHgzBackgroundSettings
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

object HgzBg {
    var version by mutableIntStateOf(0)
    var active by mutableStateOf(false)
    var dim by mutableFloatStateOf(-1f)
}

private val LocalInsideHgzBackground = staticCompositionLocalOf { false }

private fun photoFile(context: Context) = File(context.filesDir, "hgz_fondo.jpg")

private fun preferences(context: Context) = context.getSharedPreferences("hgz", Context.MODE_PRIVATE)

private fun loadPhoto(context: Context): Bitmap? {
    val file = photoFile(context)
    return if (file.exists()) BitmapFactory.decodeFile(file.path) else null
}

// Copia la foto reducida y derecha dentro de la app
private fun savePhoto(
    context: Context,
    uri: Uri,
) {
    val resolver = context.contentResolver
    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    resolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
    var sample = 1
    while (maxOf(bounds.outWidth, bounds.outHeight) / sample > 2400) sample *= 2
    val options = BitmapFactory.Options().apply { inSampleSize = sample }
    val bitmap = resolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, options) } ?: return
    val orientation =
        resolver.openInputStream(uri)?.use {
            ExifInterface(it).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)
        }
    val degrees =
        when (orientation) {
            ExifInterface.ORIENTATION_ROTATE_90 -> 90f
            ExifInterface.ORIENTATION_ROTATE_180 -> 180f
            ExifInterface.ORIENTATION_ROTATE_270 -> 270f
            else -> 0f
        }
    val matrix = Matrix().apply { postRotate(degrees) }
    val upright = Bitmap.createBitmap(bitmap, 0, 0, bitmap.width, bitmap.height, matrix, true)
    photoFile(context).outputStream().use { upright.compress(Bitmap.CompressFormat.JPEG, 90, it) }
}

@Composable
fun HgzBackground(content: @Composable () -> Unit) {
    if (LocalInsideHgzBackground.current) {
        content()
        return
    }
    val context = LocalContext.current
    if (HgzBg.dim < 0f) HgzBg.dim = preferences(context).getFloat("dim", 0.55f)
    val photo by produceState<Bitmap?>(initialValue = null, key1 = HgzBg.version) {
        value = withContext(Dispatchers.IO) { runCatching { loadPhoto(context) }.getOrNull() }
        HgzBg.active = value != null
    }
    CompositionLocalProvider(
        LocalInsideHgzBackground provides true,
        LocalHgzBackgroundSettings provides { HgzBackgroundSettings() },
    ) {
        val scheme = MaterialTheme.colorScheme
        val current = photo
        Box(Modifier.fillMaxSize().background(scheme.surface)) {
            if (current != null) {
                val image = remember(current) { current.asImageBitmap() }
                Image(image, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                Box(Modifier.fillMaxSize().background(scheme.surface.copy(alpha = HgzBg.dim)))
            }
            val themed =
                if (current != null) {
                    scheme.copy(
                        background = scheme.background.copy(alpha = 0.01f),
                        surface = scheme.surface.copy(alpha = 0.3f),
                    )
                } else {
                    scheme
                }
            MaterialTheme(colorScheme = themed, content = content)
        }
    }
}

@Composable
private fun HgzBackgroundSettings() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val picker =
        rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
            if (uri != null) {
                scope.launch {
                    withContext(Dispatchers.IO) { runCatching { savePhoto(context, uri) } }
                    HgzBg.version++
                }
            }
        }
    Column {
        Text("Foto de fondo", style = MaterialTheme.typography.titleMedium)
        Button(onClick = { picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }) {
            Text("Elegir foto de fondo")
        }
        if (HgzBg.active) {
            OutlinedButton(onClick = {
                photoFile(context).delete()
                HgzBg.version++
            }) {
                Text("Quitar foto")
            }
            Text("Oscuridad")
            Slider(
                value = HgzBg.dim,
                onValueChange = { HgzBg.dim = it },
                onValueChangeFinished = { preferences(context).edit().putFloat("dim", HgzBg.dim).apply() },
                valueRange = 0.2f..0.9f,
            )
        }
    }
}
'''

for path, text in files.items():
    open(path, 'w', encoding='utf-8').write(text)
open(f'{PKG}/HgzBackground.kt', 'w', encoding='utf-8').write(NEW)

# Icono de notificación
os.remove(f'{A}/res/drawable/ic_notification.xml')
shutil.copy('shared/src/commonMain/composeResources/drawable/logo.png', f'{A}/res/drawable-nodpi/ic_notification.png')
print('LISTO')
