package com.metrolist.android.ui.theme

import androidx.compose.ui.unit.dp
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.BiasAlignment
import androidx.compose.ui.Alignment
import androidx.compose.material3.TextButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.AlertDialog
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.Arrangement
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
    var zoom by mutableFloatStateOf(1f)
    var x by mutableFloatStateOf(0f)
    var y by mutableFloatStateOf(0f)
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
    if (HgzBg.dim < 0f) {
        val saved = preferences(context)
        HgzBg.dim = saved.getFloat("dim", 0.55f)
        HgzBg.zoom = saved.getFloat("zoom", 1f)
        HgzBg.x = saved.getFloat("x", 0f)
        HgzBg.y = saved.getFloat("y", 0f)
    }
    val photo by produceState<Bitmap?>(initialValue = null, key1 = HgzBg.version) {
        value = withContext(Dispatchers.IO) { runCatching { loadPhoto(context) }.getOrNull() }
        HgzBg.active = value != null
    }
    PreguntarNombre()
    CompositionLocalProvider(
        LocalInsideHgzBackground provides true,
        LocalHgzBackgroundSettings provides { HgzBackgroundSettings() },
        com.metrolist.shared.ui.screens.LocalHgzAboutExtra provides { HgzUpdateButton() },
    ) {
        val scheme = MaterialTheme.colorScheme
        val current = photo
        Box(Modifier.fillMaxSize().background(scheme.surface)) {
            if (current != null) {
                val image = remember(current) { current.asImageBitmap() }
                HgzPhoto(image)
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
