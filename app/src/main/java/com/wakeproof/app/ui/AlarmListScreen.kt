package com.wakeproof.app.ui

import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.wakeproof.app.alarm.AlarmScheduler
import com.wakeproof.app.data.Alarm
import com.wakeproof.app.data.AlarmRepository
import com.wakeproof.app.data.Stats
import com.wakeproof.app.quiz.QuizBank
import kotlinx.coroutines.delay
import java.time.Duration
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

data class Warning(val text: String, val action: String, val onClick: () -> Unit)

fun untilText(target: ZonedDateTime, now: ZonedDateTime = ZonedDateTime.now()): String {
    val mins = Duration.between(now, target).toMinutes().coerceAtLeast(0) + 1
    val d = mins / (60 * 24)
    val h = (mins % (60 * 24)) / 60
    val m = mins % 60
    val parts = mutableListOf<String>()
    if (d > 0) parts += "$d g"
    if (h > 0) parts += "$h h"
    if (m > 0 || parts.isEmpty()) parts += "$m min"
    return parts.joinToString(" ")
}

fun formatMs(ms: Long): String {
    if (ms <= 0) return "—"
    val s = ms / 1000
    return if (s < 60) "${s}s" else "${s / 60}m ${s % 60}s"
}

@Composable
fun AlarmListScreen(
    warnings: List<Warning>,
    onAdd: () -> Unit,
    onEdit: (Int) -> Unit,
    onPractice: () -> Unit,
) {
    val ctx = LocalContext.current
    val ver by AlarmRepository.version.collectAsState()
    val statsVer by Stats.version.collectAsState()
    val alarms = remember(ver) { AlarmRepository.all(ctx) }
    val stats = remember(statsVer) { Stats.get(ctx) }
    val total = remember { QuizBank.count(ctx) }
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) {
        while (true) {
            delay(20_000)
            now = System.currentTimeMillis()
        }
    }
    val next = remember(ver, now) {
        alarms.filter { it.enabled }.mapNotNull { a -> a.nextTrigger()?.let { a to it } }.minByOrNull { it.second }
    }

    BlueprintBackground(glow = if (next != null) 0.28f else 0.12f) {
        LazyColumn(
            Modifier.fillMaxSize().statusBarsPadding(),
            contentPadding = PaddingValues(start = 18.dp, end = 18.dp, top = 12.dp, bottom = 120.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("WakeProof", fontFamily = MonoFamily, fontWeight = FontWeight.Bold, fontSize = 24.sp, color = WP.Text)
                        Text("$total problemi pronti a svegliarti", color = WP.Muted, fontSize = 13.sp)
                    }
                }
            }
            item {
                Hero(next)
            }
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    StatTile("Risolti", stats.solved.toString(), WP.Mint, Modifier.weight(1f))
                    StatTile("Serie", if (stats.streak == 1) "1 giorno" else "${stats.streak} giorni", WP.Sun, Modifier.weight(1f))
                    StatTile("Record", formatMs(stats.bestWakeMs), WP.Cyan, Modifier.weight(1f))
                }
            }
            items(warnings) { w -> WarningCard(w) }
            if (alarms.isEmpty()) {
                item {
                    SectionCard {
                        Column(Modifier.padding(22.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                            Text("Nessuna sveglia", color = WP.Text, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                            Spacer(Modifier.height(6.dp))
                            Text("Tocca + per crearne una. Per spegnerla dovrai risolvere dei problemi veri.", color = WP.Muted, fontSize = 14.sp)
                        }
                    }
                }
            }
            items(alarms, key = { it.id }) { a ->
                AlarmCard(
                    alarm = a,
                    onClick = { onEdit(a.id) },
                    onToggle = { on ->
                        var updated = a.copy(enabled = on)
                        if (on && updated.nextTrigger() == null) updated = updated.copy(dateEpochDay = null)
                        AlarmRepository.save(ctx, updated)
                        if (on) {
                            val t = AlarmScheduler.schedule(ctx, updated)
                            if (t != null) Toast.makeText(ctx, "Sveglia tra ${untilText(t)}", Toast.LENGTH_SHORT).show()
                        } else {
                            AlarmScheduler.cancel(ctx, a.id)
                        }
                    }
                )
            }
        }

        Row(
            Modifier
                .align(Alignment.BottomCenter)
                .navigationBarsPadding()
                .padding(18.dp)
                .fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(
                Modifier
                    .weight(1f)
                    .height(60.dp)
                    .clip(RoundedCornerShape(20.dp))
                    .background(WP.CardHi)
                    .border(1.dp, WP.GridMajor, RoundedCornerShape(20.dp))
                    .clickable { onPractice() }
                    .padding(horizontal = 18.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Icon(Icons.Filled.PlayArrow, null, tint = WP.Cyan)
                Spacer(Modifier.width(10.dp))
                Column {
                    Text("Allenati", color = WP.Text, fontWeight = FontWeight.SemiBold)
                    Text("prova la sfida senza sveglia", color = WP.Muted, fontSize = 12.sp)
                }
            }
            Box(
                Modifier
                    .size(60.dp)
                    .clip(RoundedCornerShape(20.dp))
                    .background(WP.Sun)
                    .clickable { onAdd() },
                contentAlignment = Alignment.Center
            ) {
                Icon(Icons.Filled.Add, "Nuova sveglia", tint = WP.Ink, modifier = Modifier.size(30.dp))
            }
        }
    }
}

@Composable
private fun Hero(next: Pair<Alarm, ZonedDateTime>?) {
    SectionCard {
        Box(Modifier.fillMaxWidth().height(150.dp)) {
            RisingSun(
                progress = if (next == null) 0.15f else 0.55f,
                modifier = Modifier.fillMaxWidth().height(150.dp)
            )
        }
        Column(Modifier.padding(start = 20.dp, end = 20.dp, bottom = 16.dp)) {
            if (next == null) {
                Text("Nessuna sveglia attiva", color = WP.Text, fontSize = 22.sp, fontWeight = FontWeight.Light)
                Text("Dormi pure, per ora.", color = WP.Muted, fontSize = 14.sp)
            } else {
                Text("Sveglia tra ${untilText(next.second)}", color = WP.Text, fontSize = 22.sp, fontWeight = FontWeight.Light)
                val f = DateTimeFormatter.ofPattern("EEEE d MMMM, HH:mm", Locale.ITALIAN).format(next.second)
                Text(f.replaceFirstChar { it.uppercase() }, color = WP.Sun, fontSize = 14.sp)
            }
        }
    }
}

@Composable
private fun StatTile(label: String, value: String, accent: Color, modifier: Modifier) {
    Column(
        modifier
            .clip(RoundedCornerShape(18.dp))
            .background(WP.Card.copy(alpha = 0.92f))
            .border(1.dp, WP.GridMajor, RoundedCornerShape(18.dp))
            .padding(horizontal = 14.dp, vertical = 12.dp)
    ) {
        Text(label.uppercase(), color = WP.Muted, fontSize = 11.sp, letterSpacing = 1.sp)
        Text(value, color = accent, fontFamily = MonoFamily, fontWeight = FontWeight.Bold, fontSize = 18.sp)
    }
}

@Composable
private fun WarningCard(w: Warning) {
    Row(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(18.dp))
            .background(WP.Coral.copy(alpha = 0.12f))
            .border(1.dp, WP.Coral.copy(alpha = 0.5f), RoundedCornerShape(18.dp))
            .clickable { w.onClick() }
            .padding(14.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Icon(Icons.Filled.Warning, null, tint = WP.Coral)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(w.text, color = WP.Text, fontSize = 14.sp)
            Text(w.action, color = WP.Coral, fontWeight = FontWeight.SemiBold, fontSize = 13.sp)
        }
    }
}

@Composable
private fun AlarmCard(alarm: Alarm, onClick: () -> Unit, onToggle: (Boolean) -> Unit) {
    val dim = if (alarm.enabled) 1f else 0.45f
    SectionCard(Modifier.clickable { onClick() }) {
        Row(Modifier.padding(horizontal = 20.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                if (alarm.label.isNotBlank()) {
                    Text(alarm.label, color = WP.Muted.copy(alpha = dim), fontSize = 13.sp)
                }
                Text(
                    alarm.timeText(),
                    color = WP.Text.copy(alpha = dim),
                    fontSize = 46.sp,
                    fontWeight = FontWeight.Light,
                )
                if (alarm.days != 0 && alarm.days != 0x7F) {
                    DayStrip(alarm.days, alarm.enabled)
                } else {
                    Text(alarm.repeatSummary(), color = (if (alarm.enabled) WP.Sun else WP.Muted), fontSize = 13.sp)
                }
                Spacer(Modifier.height(6.dp))
                Text(
                    "∫ ${alarm.quizCount} × ${Alarm.DIFFICULTY_NAMES[alarm.difficulty]}",
                    color = WP.Cyan.copy(alpha = dim),
                    fontFamily = MonoFamily,
                    fontSize = 12.sp
                )
            }
            WPSwitch(alarm.enabled, onToggle)
        }
    }
}
