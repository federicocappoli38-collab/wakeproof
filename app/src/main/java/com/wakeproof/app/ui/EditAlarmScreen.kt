package com.wakeproof.app.ui

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.media.RingtoneManager
import android.net.Uri
import android.provider.OpenableColumns
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.SelectableDates
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.IntentCompat
import com.wakeproof.app.alarm.AlarmScheduler
import com.wakeproof.app.data.Alarm
import com.wakeproof.app.data.AlarmRepository
import com.wakeproof.app.quiz.QuizBank
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale

private fun displayName(ctx: Context, uri: Uri): String? = try {
    ctx.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
        if (c.moveToFirst()) c.getString(0)?.substringBeforeLast('.') else null
    }
} catch (_: Exception) {
    null
}

private fun whenText(a: Alarm): String {
    if (a.days != 0) return "Ogni settimana: ${a.repeatSummary()}"
    val t = a.nextTrigger() ?: return "Data e ora già passate"
    val d = t.toLocalDate()
    val today = LocalDate.now()
    val prefix = when (d) {
        today -> "Oggi"
        today.plusDays(1) -> "Domani"
        else -> null
    }
    val f = DateTimeFormatter.ofPattern("EEE d MMM", Locale.ITALIAN).format(d)
    return if (prefix != null) "$prefix · $f" else f.replaceFirstChar { it.uppercase() }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun EditAlarmScreen(
    initial: Alarm,
    isNew: Boolean,
    onDone: () -> Unit,
    onTry: (Alarm) -> Unit,
) {
    val ctx = LocalContext.current
    var draft by remember { mutableStateOf(initial) }
    var showRingtone by remember { mutableStateOf(false) }
    var showSnooze by remember { mutableStateOf(false) }
    var showDate by remember { mutableStateOf(false) }
    var showDelete by remember { mutableStateOf(false) }
    var previewing by remember { mutableStateOf(false) }
    val previewPlayer = remember { arrayOfNulls<MediaPlayer>(1) }
    val categories = remember { QuizBank.categories(ctx) }

    fun stopPreview() {
        previewPlayer[0]?.let { try { it.stop() } catch (_: Exception) {}; it.release() }
        previewPlayer[0] = null
        previewing = false
    }

    fun startPreview() {
        stopPreview()
        val uri = draft.ringtoneUri?.let { Uri.parse(it) }
            ?: RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM)
            ?: return
        val mp = MediaPlayer()
        try {
            mp.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).build())
            mp.setDataSource(ctx, uri)
            mp.isLooping = true
            mp.prepare()
            mp.setVolume(draft.volume, draft.volume)
            mp.start()
            previewPlayer[0] = mp
            previewing = true
        } catch (_: Exception) {
            mp.release()
            Toast.makeText(ctx, "Impossibile riprodurre questo file", Toast.LENGTH_SHORT).show()
        }
    }

    DisposableEffect(Unit) { onDispose { stopPreview() } }
    BackHandler { stopPreview(); onDone() }

    val audioPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            try {
                ctx.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            } catch (_: Exception) {
            }
            draft = draft.copy(ringtoneUri = uri.toString(), ringtoneName = displayName(ctx, uri) ?: "File audio")
        }
    }
    val systemPicker = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { res ->
        val data = res.data
        if (res.resultCode == Activity.RESULT_OK && data != null) {
            val uri = IntentCompat.getParcelableExtra(data, RingtoneManager.EXTRA_RINGTONE_PICKED_URI, Uri::class.java)
            if (uri != null) {
                val name = try {
                    RingtoneManager.getRingtone(ctx, uri)?.getTitle(ctx)
                } catch (_: Exception) {
                    null
                }
                draft = draft.copy(ringtoneUri = uri.toString(), ringtoneName = name ?: "Suoneria di sistema")
            }
        }
    }

    fun save() {
        stopPreview()
        var a = draft.copy(enabled = true)
        if (a.days != 0) a = a.copy(dateEpochDay = null)
        if (a.nextTrigger() == null) {
            Toast.makeText(ctx, "Data e ora sono già passate", Toast.LENGTH_SHORT).show()
            return
        }
        AlarmRepository.save(ctx, a)
        val t = AlarmScheduler.schedule(ctx, a)
        if (t != null) Toast.makeText(ctx, "Sveglia tra ${untilText(t)}", Toast.LENGTH_LONG).show()
        onDone()
    }

    BlueprintBackground(glow = 0.18f) {
        Column(
            Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
                .imePadding()
        ) {
            // barra superiore
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                TextButton(onClick = { stopPreview(); onDone() }) { Text("Annulla", color = WP.Muted, fontSize = 16.sp) }
                Text(
                    if (isNew) "Nuova sveglia" else "Modifica sveglia",
                    Modifier.weight(1f),
                    color = WP.Text,
                    fontWeight = FontWeight.SemiBold,
                    fontSize = 17.sp,
                    textAlign = androidx.compose.ui.text.style.TextAlign.Center
                )
                TextButton(onClick = { save() }) { Text("Salva", color = WP.Sun, fontWeight = FontWeight.Bold, fontSize = 16.sp) }
            }

            Column(
                Modifier
                    .fillMaxSize()
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                // rulli ora : minuti
                Row(
                    Modifier.fillMaxWidth().padding(vertical = 8.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    WheelPicker(24, initial.hour, { draft = draft.copy(hour = it) }, Modifier.width(110.dp)) {
                        String.format(Locale.ITALY, "%02d", it)
                    }
                    Text(":", color = WP.Sun, fontSize = 44.sp, fontWeight = FontWeight.Light, modifier = Modifier.padding(horizontal = 6.dp))
                    WheelPicker(60, initial.minute, { draft = draft.copy(minute = it) }, Modifier.width(110.dp)) {
                        String.format(Locale.ITALY, "%02d", it)
                    }
                }

                // quando
                SectionCard {
                    Row(Modifier.padding(start = 18.dp, end = 6.dp, top = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(whenText(draft), color = WP.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
                        IconButton(onClick = { showDate = true }) {
                            Icon(Icons.Filled.DateRange, "Scegli data", tint = WP.Sun)
                        }
                    }
                    DayToggles(
                        draft.days,
                        { draft = draft.copy(days = it, dateEpochDay = if (it != 0) null else draft.dateEpochDay) },
                        Modifier.padding(horizontal = 18.dp, vertical = 10.dp)
                    )
                }

                // nome
                SectionCard {
                    OutlinedTextField(
                        value = draft.label,
                        onValueChange = { draft = draft.copy(label = it.take(40)) },
                        placeholder = { Text("Nome sveglia (es. Esame di Analisi)", color = WP.Faint) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = WP.Sun,
                            unfocusedBorderColor = WP.GridMajor,
                            cursorColor = WP.Sun,
                            focusedTextColor = WP.Text,
                            unfocusedTextColor = WP.Text,
                        )
                    )
                }

                // suono
                SectionCard {
                    SettingRow(
                        "Suoneria",
                        draft.ringtoneName,
                        onClick = { showRingtone = true },
                        trailing = {
                            IconButton(onClick = { if (previewing) stopPreview() else startPreview() }) {
                                Icon(
                                    if (previewing) Icons.Filled.Close else Icons.Filled.PlayArrow,
                                    "Anteprima",
                                    tint = WP.Cyan
                                )
                            }
                        }
                    )
                    Row(Modifier.padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text("Volume", color = WP.Muted, fontSize = 13.sp, modifier = Modifier.width(64.dp))
                        Slider(
                            value = draft.volume,
                            onValueChange = {
                                draft = draft.copy(volume = it)
                                previewPlayer[0]?.setVolume(it, it)
                            },
                            valueRange = 0.1f..1f,
                            modifier = Modifier.weight(1f),
                            colors = SliderDefaults.colors(
                                thumbColor = WP.Sun,
                                activeTrackColor = WP.Sun,
                                inactiveTrackColor = WP.GridMajor
                            )
                        )
                        Text("${(draft.volume * 100).toInt()}%", color = WP.Sun, fontFamily = MonoFamily, fontSize = 13.sp, modifier = Modifier.width(48.dp))
                    }
                    WPDivider()
                    SettingRow("Volume crescente", if (draft.crescendo) "Parte piano e sale in 30 secondi" else "Subito al massimo", checked = draft.crescendo, onCheckedChange = { draft = draft.copy(crescendo = it) })
                    WPDivider()
                    SettingRow("Vibrazione", if (draft.vibrate) "Attiva" else "Disattivata", checked = draft.vibrate, onCheckedChange = { draft = draft.copy(vibrate = it) })
                    WPDivider()
                    SettingRow(
                        "Posticipa",
                        if (draft.snoozeEnabled) "${draft.snoozeMinutes} minuti, max ${draft.snoozeMax} volte · +1 problema ogni volta" else "Disattivato",
                        checked = draft.snoozeEnabled,
                        onCheckedChange = { draft = draft.copy(snoozeEnabled = it) },
                        onClick = { showSnooze = true }
                    )
                }

                // sfida
                SectionCard {
                    Column(Modifier.padding(horizontal = 18.dp, vertical = 10.dp)) {
                        Text("SFIDA PER SPEGNERLA", color = WP.Cyan, fontFamily = MonoFamily, fontSize = 12.sp, letterSpacing = 1.sp)
                        Spacer(Modifier.height(10.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Numero di problemi", color = WP.Text, fontSize = 16.sp, modifier = Modifier.weight(1f))
                            StepButton("−") { draft = draft.copy(quizCount = (draft.quizCount - 1).coerceAtLeast(1)) }
                            Text(
                                draft.quizCount.toString(),
                                color = WP.Sun,
                                fontFamily = MonoFamily,
                                fontWeight = FontWeight.Bold,
                                fontSize = 22.sp,
                                modifier = Modifier.padding(horizontal = 14.dp)
                            )
                            StepButton("+") { draft = draft.copy(quizCount = (draft.quizCount + 1).coerceAtMost(6)) }
                        }
                        Spacer(Modifier.height(14.dp))
                        Text("Difficoltà", color = WP.Muted, fontSize = 13.sp)
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            listOf(1, 2, 3, 0).forEach { d ->
                                Chip(Alarm.DIFFICULTY_NAMES[d], draft.difficulty == d, { draft = draft.copy(difficulty = d) })
                            }
                        }
                        Spacer(Modifier.height(14.dp))
                        Text("Argomenti", color = WP.Muted, fontSize = 13.sp)
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Chip("Tutti", draft.categories.isEmpty(), { draft = draft.copy(categories = emptySet()) }, accent = WP.Cyan)
                            categories.forEach { c ->
                                val sel = c.id in draft.categories
                                Chip(c.name, sel, {
                                    draft = draft.copy(categories = if (sel) draft.categories - c.id else draft.categories + c.id)
                                }, accent = WP.Cyan)
                            }
                        }
                        Spacer(Modifier.height(10.dp))
                        val n = remember(draft.difficulty, draft.categories) { QuizBank.countFor(ctx, draft.difficulty, draft.categories) }
                        Text("$n problemi disponibili con queste scelte", color = WP.Faint, fontSize = 12.sp)
                        Spacer(Modifier.height(12.dp))
                        Box(
                            Modifier
                                .fillMaxWidth()
                                .height(48.dp)
                                .clip(RoundedCornerShape(14.dp))
                                .border(1.dp, WP.Cyan, RoundedCornerShape(14.dp))
                                .clickable { stopPreview(); onTry(draft) },
                            contentAlignment = Alignment.Center
                        ) {
                            Text("Prova la sfida adesso", color = WP.Cyan, fontWeight = FontWeight.SemiBold)
                        }
                    }
                }

                if (!isNew) {
                    TextButton(onClick = { showDelete = true }, modifier = Modifier.fillMaxWidth()) {
                        Text("Elimina sveglia", color = WP.Coral, fontSize = 16.sp)
                    }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }

    if (showRingtone) {
        AlertDialog(
            onDismissRequest = { showRingtone = false },
            containerColor = WP.Card,
            title = { Text("Suoneria", color = WP.Text) },
            text = {
                Column {
                    DialogOption("File audio dal telefono", "MP3, M4A, OGG… dalla memoria o dalla cartella Musica") {
                        showRingtone = false
                        audioPicker.launch(arrayOf("audio/*"))
                    }
                    DialogOption("Suonerie di sistema", "Le sveglie e suonerie già presenti sul telefono") {
                        showRingtone = false
                        val i = Intent(RingtoneManager.ACTION_RINGTONE_PICKER)
                            .putExtra(RingtoneManager.EXTRA_RINGTONE_TYPE, RingtoneManager.TYPE_ALARM or RingtoneManager.TYPE_RINGTONE)
                            .putExtra(RingtoneManager.EXTRA_RINGTONE_SHOW_SILENT, false)
                            .putExtra(RingtoneManager.EXTRA_RINGTONE_SHOW_DEFAULT, true)
                            .putExtra(RingtoneManager.EXTRA_RINGTONE_TITLE, "Suoneria sveglia")
                        try {
                            systemPicker.launch(i)
                        } catch (_: Exception) {
                            Toast.makeText(ctx, "Selettore non disponibile", Toast.LENGTH_SHORT).show()
                        }
                    }
                    DialogOption("Suoneria predefinita", "Quella impostata nel telefono per le sveglie") {
                        showRingtone = false
                        draft = draft.copy(ringtoneUri = null, ringtoneName = "Suoneria predefinita")
                    }
                }
            },
            confirmButton = { TextButton(onClick = { showRingtone = false }) { Text("Chiudi", color = WP.Muted) } }
        )
    }

    if (showSnooze) {
        AlertDialog(
            onDismissRequest = { showSnooze = false },
            containerColor = WP.Card,
            title = { Text("Posticipa", color = WP.Text) },
            text = {
                Column {
                    Text("Intervallo", color = WP.Muted, fontSize = 13.sp)
                    Spacer(Modifier.height(6.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(3, 5, 10, 15, 30).forEach { m ->
                            Chip("$m min", draft.snoozeMinutes == m, { draft = draft.copy(snoozeMinutes = m, snoozeEnabled = true) })
                        }
                    }
                    Spacer(Modifier.height(14.dp))
                    Text("Ripetizioni massime", color = WP.Muted, fontSize = 13.sp)
                    Spacer(Modifier.height(6.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf(1, 2, 3, 5).forEach { r ->
                            Chip("$r", draft.snoozeMax == r, { draft = draft.copy(snoozeMax = r, snoozeEnabled = true) })
                        }
                    }
                    Spacer(Modifier.height(12.dp))
                    Text("Ogni posticipo aggiunge un problema in più alla sfida.", color = WP.Faint, fontSize = 12.sp)
                }
            },
            confirmButton = { TextButton(onClick = { showSnooze = false }) { Text("OK", color = WP.Sun) } }
        )
    }

    if (showDate) {
        val todayUtc = LocalDate.now().atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli()
        val init = draft.dateEpochDay?.let { LocalDate.ofEpochDay(it).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli() } ?: todayUtc
        val dpState = rememberDatePickerState(
            initialSelectedDateMillis = init,
            selectableDates = object : SelectableDates {
                override fun isSelectableDate(utcTimeMillis: Long): Boolean = utcTimeMillis >= todayUtc
            }
        )
        DatePickerDialog(
            onDismissRequest = { showDate = false },
            confirmButton = {
                TextButton(onClick = {
                    dpState.selectedDateMillis?.let { ms ->
                        val day = Instant.ofEpochMilli(ms).atZone(ZoneOffset.UTC).toLocalDate().toEpochDay()
                        draft = draft.copy(dateEpochDay = day, days = 0)
                    }
                    showDate = false
                }) { Text("OK", color = WP.Sun) }
            },
            dismissButton = { TextButton(onClick = { showDate = false }) { Text("Annulla", color = WP.Muted) } }
        ) {
            DatePicker(state = dpState)
        }
    }

    if (showDelete) {
        AlertDialog(
            onDismissRequest = { showDelete = false },
            containerColor = WP.Card,
            title = { Text("Eliminare la sveglia?", color = WP.Text) },
            confirmButton = {
                TextButton(onClick = {
                    AlarmScheduler.cancel(ctx, initial.id)
                    AlarmRepository.delete(ctx, initial.id)
                    showDelete = false
                    stopPreview()
                    onDone()
                }) { Text("Elimina", color = WP.Coral) }
            },
            dismissButton = { TextButton(onClick = { showDelete = false }) { Text("Annulla", color = WP.Muted) } }
        )
    }
}

@Composable
private fun StepButton(label: String, onClick: () -> Unit) {
    Box(
        Modifier
            .size(38.dp)
            .clip(CircleShape)
            .background(WP.CardHi)
            .border(1.dp, WP.Faint, CircleShape)
            .clickable { onClick() },
        contentAlignment = Alignment.Center
    ) {
        Text(label, color = WP.Text, fontSize = 20.sp)
    }
}

@Composable
private fun DialogOption(title: String, subtitle: String, onClick: () -> Unit) {
    Column(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .clickable { onClick() }
            .padding(vertical = 10.dp, horizontal = 4.dp)
    ) {
        Text(title, color = WP.Text, fontSize = 16.sp)
        Text(subtitle, color = WP.Muted, fontSize = 13.sp)
    }
}
