package com.wakeproof.app

import android.Manifest
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.wakeproof.app.alarm.AlarmScheduler
import com.wakeproof.app.data.Alarm
import com.wakeproof.app.data.AlarmRepository
import com.wakeproof.app.ui.AlarmListScreen
import com.wakeproof.app.ui.EditAlarmScreen
import com.wakeproof.app.ui.WakeProofTheme
import com.wakeproof.app.ui.Warning
import kotlinx.coroutines.flow.MutableStateFlow

class MainActivity : ComponentActivity() {

    companion object {
        val resumeTick = MutableStateFlow(0)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        AlarmScheduler.scheduleAll(this)
        setContent { WakeProofTheme { App() } }
    }

    override fun onResume() {
        super.onResume()
        resumeTick.value = resumeTick.value + 1
    }
}

private fun openSettings(ctx: Context, intent: Intent) {
    try {
        ctx.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: Exception) {
        try {
            ctx.startActivity(
                Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${ctx.packageName}"))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
        } catch (_: Exception) {
        }
    }
}

private fun computeWarnings(ctx: Context): List<Warning> {
    val out = mutableListOf<Warning>()
    if (!NotificationManagerCompat.from(ctx).areNotificationsEnabled()) {
        out += Warning("Le notifiche sono disattivate: con lo schermo bloccato la sfida potrebbe non comparire.", "Attiva le notifiche") {
            openSettings(ctx, Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, ctx.packageName))
        }
    }
    if (Build.VERSION.SDK_INT >= 34) {
        val nm = ctx.getSystemService(NotificationManager::class.java)
        if (!nm.canUseFullScreenIntent()) {
            out += Warning("Serve il permesso per mostrare la sveglia a schermo intero.", "Concedi permesso") {
                openSettings(ctx, Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, Uri.parse("package:${ctx.packageName}")))
            }
        }
    }
    if (!AlarmScheduler.canScheduleExact(ctx)) {
        out += Warning("Le sveglie potrebbero suonare in ritardo: manca il permesso per gli allarmi esatti.", "Concedi permesso") {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                openSettings(ctx, Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:${ctx.packageName}")))
            }
        }
    }
    return out
}

fun practiceIntent(ctx: Context, required: Int, difficulty: Int, cats: Set<String>): Intent =
    Intent(ctx, RingingActivity::class.java)
        .putExtra(RingingActivity.EXTRA_PRACTICE, true)
        .putExtra(RingingActivity.EXTRA_COUNT, required)
        .putExtra(RingingActivity.EXTRA_DIFFICULTY, difficulty)
        .putStringArrayListExtra(RingingActivity.EXTRA_CATEGORIES, ArrayList(cats))

@Composable
private fun App() {
    val ctx = LocalContext.current
    val tick by MainActivity.resumeTick.collectAsState()
    var editing by remember { mutableStateOf<Pair<Alarm, Boolean>?>(null) }
    var permTick by remember { mutableStateOf(0) }

    val notifLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
        permTick++
    }
    LaunchedEffect(Unit) {
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            notifLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }
    val warnings = remember(tick, permTick) { computeWarnings(ctx) }

    val current = editing
    if (current == null) {
        AlarmListScreen(
            warnings = warnings,
            onAdd = {
                editing = Alarm(id = AlarmRepository.newId(ctx)) to true
            },
            onEdit = { id ->
                AlarmRepository.get(ctx, id)?.let { a ->
                    val fixed = if (a.days == 0 && a.dateEpochDay != null && a.nextTrigger() == null) a.copy(dateEpochDay = null) else a
                    editing = fixed to false
                }
            },
            onPractice = {
                ctx.startActivity(practiceIntent(ctx, 3, 1, emptySet()))
            }
        )
    } else {
        EditAlarmScreen(
            initial = current.first,
            isNew = current.second,
            onDone = { editing = null },
            onTry = { a -> ctx.startActivity(practiceIntent(ctx, a.quizCount, a.difficulty, a.categories)) }
        )
    }
}
