package com.wakeproof.app.alarm

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.MediaPlayer
import android.media.RingtoneManager
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import com.wakeproof.app.R
import com.wakeproof.app.RingingActivity
import com.wakeproof.app.data.Alarm
import com.wakeproof.app.data.AlarmRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Stato della sveglia che sta suonando, osservato dalla schermata della sfida. */
data class RingState(
    val alarmId: Int,
    val label: String,
    val required: Int,
    val difficulty: Int,
    val categories: Set<String>,
    val snoozeAllowed: Boolean,
    val snoozeMinutes: Int,
    val snoozesUsed: Int,
    val snoozesLeft: Int,
    val startedAt: Long,
)

class AlarmService : Service() {

    companion object {
        const val ACTION_START = "com.wakeproof.app.action.START"
        const val ACTION_DISMISS = "com.wakeproof.app.action.DISMISS"
        const val ACTION_SNOOZE = "com.wakeproof.app.action.SNOOZE"
        const val ACTION_QUIET = "com.wakeproof.app.action.QUIET"
        private const val CHANNEL_ID = "wakeproof_ringing"
        private const val NOTIF_ID = 4242
        private const val MAX_RING_MS = 60L * 60L * 1000L
        private const val QUIET_MS = 12_000L

        private val _state = MutableStateFlow<RingState?>(null)
        val state: StateFlow<RingState?> = _state

        fun start(ctx: Context, alarmId: Int, snoozes: Int) {
            val i = Intent(ctx, AlarmService::class.java)
                .setAction(ACTION_START)
                .putExtra(AlarmScheduler.EXTRA_ID, alarmId)
                .putExtra(AlarmScheduler.EXTRA_SNOOZES, snoozes)
            ContextCompat.startForegroundService(ctx, i)
        }

        fun send(ctx: Context, action: String) {
            if (_state.value == null) return
            try {
                ctx.startService(Intent(ctx, AlarmService::class.java).setAction(action))
            } catch (_: Exception) {
            }
        }
    }

    private val handler = Handler(Looper.getMainLooper())
    private var player: MediaPlayer? = null
    private var vibrator: Vibrator? = null
    private var wakeLock: PowerManager.WakeLock? = null
    private var savedAlarmVolume = -1
    private var currentGain = 1f
    private var crescendoGain = 1f
    private var quiet = false
    private var current: Alarm? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_START -> handleStart(intent)
            ACTION_DISMISS -> stopRinging()
            ACTION_SNOOZE -> handleSnooze()
            ACTION_QUIET -> handleQuiet()
            else -> if (_state.value == null) stopSelf()
        }
        return START_NOT_STICKY
    }

    private fun handleStart(intent: Intent) {
        val id = intent.getIntExtra(AlarmScheduler.EXTRA_ID, -1)
        val snoozes = intent.getIntExtra(AlarmScheduler.EXTRA_SNOOZES, 0)
        val alarm = AlarmRepository.get(this, id)

        val running = _state.value
        if (running != null) {
            // Sta già suonando un'altra sveglia: si resta sulla sfida in corso.
            startInForeground(buildNotification(running))
            return
        }
        if (alarm == null) {
            startInForeground(buildPlaceholder())
            stopRinging()
            return
        }

        val st = RingState(
            alarmId = alarm.id,
            label = alarm.label,
            required = (alarm.quizCount + snoozes).coerceAtMost(8),
            difficulty = alarm.difficulty,
            categories = alarm.categories,
            snoozeAllowed = alarm.snoozeEnabled && snoozes < alarm.snoozeMax,
            snoozeMinutes = alarm.snoozeMinutes,
            snoozesUsed = snoozes,
            snoozesLeft = (alarm.snoozeMax - snoozes).coerceAtLeast(0),
            startedAt = System.currentTimeMillis(),
        )
        current = alarm
        _state.value = st
        startInForeground(buildNotification(st))

        val pm = getSystemService(PowerManager::class.java)
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "WakeProof:ring").apply {
            setReferenceCounted(false)
            acquire(MAX_RING_MS)
        }

        startSound(alarm)
        if (alarm.vibrate) startVibration()
        handler.postDelayed({ stopRinging() }, MAX_RING_MS)

        // Se il telefono è sbloccato e in uso, prova anche ad aprire direttamente la sfida.
        try {
            startActivity(
                Intent(this, RingingActivity::class.java)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_USER_ACTION)
            )
        } catch (_: Exception) {
        }
    }

    private fun handleSnooze() {
        val st = _state.value ?: return
        if (!st.snoozeAllowed) return
        val at = System.currentTimeMillis() + st.snoozeMinutes * 60_000L
        AlarmScheduler.scheduleSnooze(this, st.alarmId, st.snoozesUsed + 1, at)
        stopRinging()
    }

    /** Mentre si digita la risposta il volume si abbassa per qualche secondo, poi risale. */
    private fun handleQuiet() {
        if (_state.value == null) return
        quiet = true
        applyGain()
        handler.removeCallbacks(unquiet)
        handler.postDelayed(unquiet, QUIET_MS)
    }

    private val unquiet = Runnable {
        quiet = false
        applyGain()
    }

    // ------------------------------------------------------------------ audio
    private fun startSound(alarm: Alarm) {
        val audio = getSystemService(AudioManager::class.java)
        try {
            val max = audio.getStreamMaxVolume(AudioManager.STREAM_ALARM)
            savedAlarmVolume = audio.getStreamVolume(AudioManager.STREAM_ALARM)
            val target = (alarm.volume * max).toInt().coerceIn(1, max)
            audio.setStreamVolume(AudioManager.STREAM_ALARM, target, 0)
        } catch (_: Exception) {
            savedAlarmVolume = -1
        }

        val candidates = listOfNotNull(
            alarm.ringtoneUri?.let { Uri.parse(it) },
            RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM),
            RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE),
            RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION),
        )
        for (uri in candidates) {
            val mp = MediaPlayer()
            try {
                mp.setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build()
                )
                mp.setDataSource(this, uri)
                mp.isLooping = true
                mp.prepare()
                player = mp
                break
            } catch (_: Exception) {
                mp.release()
            }
        }

        crescendoGain = if (alarm.crescendo) 0.08f else 1f
        applyGain()
        player?.start()
        if (alarm.crescendo) handler.post(crescendoStep)
    }

    private val crescendoStep = object : Runnable {
        override fun run() {
            if (player == null) return
            crescendoGain = (crescendoGain + 0.03f).coerceAtMost(1f)
            applyGain()
            if (crescendoGain < 1f) handler.postDelayed(this, 1000)
        }
    }

    private fun applyGain() {
        currentGain = crescendoGain * (if (quiet) 0.3f else 1f)
        try {
            player?.setVolume(currentGain, currentGain)
        } catch (_: Exception) {
        }
    }

    @Suppress("DEPRECATION")
    private fun startVibration() {
        val v = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            getSystemService(VibratorManager::class.java).defaultVibrator
        } else {
            getSystemService(Vibrator::class.java)
        }
        vibrator = v
        val effect = VibrationEffect.createWaveform(longArrayOf(0, 700, 500, 700, 1200), 0)
        val attrs = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ALARM)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()
        try {
            v.vibrate(effect, attrs)
        } catch (_: Exception) {
        }
    }

    // ------------------------------------------------------------------ notifica
    private fun ensureChannel() {
        val nm = getSystemService(NotificationManager::class.java)
        if (nm.getNotificationChannel(CHANNEL_ID) != null) return
        val ch = NotificationChannel(CHANNEL_ID, "Sveglia in corso", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Mostra la sfida quando la sveglia suona"
            setSound(null, null)
            enableVibration(false)
            lockscreenVisibility = Notification.VISIBILITY_PUBLIC
            setBypassDnd(true)
        }
        nm.createNotificationChannel(ch)
    }

    private fun buildNotification(st: RingState): Notification {
        ensureChannel()
        val open = Intent(this, RingingActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_USER_ACTION)
        val pi = PendingIntent.getActivity(
            this, 7, open,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val title = st.label.ifBlank { "Sveglia" }
        val text = if (st.required == 1) "Risolvi 1 problema per spegnerla" else "Risolvi ${st.required} problemi per spegnerla"
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_stat_alarm)
            .setContentTitle(title)
            .setContentText(text)
            .setCategory(NotificationCompat.CATEGORY_ALARM)
            .setPriority(NotificationCompat.PRIORITY_MAX)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setOngoing(true)
            .setAutoCancel(false)
            .setSilent(true)
            .setFullScreenIntent(pi, true)
            .setContentIntent(pi)
            .addAction(0, "Risolvi", pi)
            .build()
    }

    private fun buildPlaceholder(): Notification {
        ensureChannel()
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_stat_alarm)
            .setContentTitle("WakeProof")
            .setSilent(true)
            .build()
    }

    private fun startInForeground(n: Notification) {
        val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK
        } else 0
        ServiceCompat.startForeground(this, NOTIF_ID, n, type)
    }

    // ------------------------------------------------------------------ stop
    private fun stopRinging() {
        handler.removeCallbacksAndMessages(null)
        try {
            player?.stop()
        } catch (_: Exception) {
        }
        player?.release()
        player = null
        try {
            vibrator?.cancel()
        } catch (_: Exception) {
        }
        vibrator = null
        if (savedAlarmVolume >= 0) {
            try {
                getSystemService(AudioManager::class.java)
                    .setStreamVolume(AudioManager.STREAM_ALARM, savedAlarmVolume, 0)
            } catch (_: Exception) {
            }
            savedAlarmVolume = -1
        }
        wakeLock?.let { if (it.isHeld) it.release() }
        wakeLock = null
        current = null
        _state.value = null
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() {
        if (_state.value != null) {
            handler.removeCallbacksAndMessages(null)
            player?.release()
            player = null
            vibrator?.cancel()
            _state.value = null
        }
        super.onDestroy()
    }
}
