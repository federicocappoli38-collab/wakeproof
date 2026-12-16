package com.wakeproof.app.alarm

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.os.Build
import com.wakeproof.app.MainActivity
import com.wakeproof.app.data.Alarm
import com.wakeproof.app.data.AlarmRepository
import java.time.ZonedDateTime

object AlarmScheduler {
    const val ACTION_FIRE = "com.wakeproof.app.action.FIRE"
    const val EXTRA_ID = "alarm_id"
    const val EXTRA_SNOOZES = "snoozes"
    private const val SNOOZE_OFFSET = 1_000_000

    private fun am(ctx: Context) = ctx.getSystemService(AlarmManager::class.java)

    fun canScheduleExact(ctx: Context): Boolean =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) am(ctx).canScheduleExactAlarms() else true

    fun scheduleAll(ctx: Context) {
        AlarmRepository.all(ctx).forEach { if (it.enabled) schedule(ctx, it) else cancel(ctx, it.id) }
    }

    /** Programma la prossima occorrenza. Restituisce l'istante, o null se non c'è. */
    fun schedule(ctx: Context, alarm: Alarm, from: ZonedDateTime = ZonedDateTime.now()): ZonedDateTime? {
        cancelMain(ctx, alarm.id)
        if (!alarm.enabled) return null
        val t = alarm.nextTrigger(from) ?: return null
        setAlarm(ctx, t.toInstant().toEpochMilli(), firePi(ctx, alarm.id, alarm.id, 0))
        return t
    }

    fun scheduleSnooze(ctx: Context, alarmId: Int, snoozes: Int, atMillis: Long) {
        setAlarm(ctx, atMillis, firePi(ctx, alarmId + SNOOZE_OFFSET, alarmId, snoozes))
    }

    fun cancel(ctx: Context, alarmId: Int) {
        cancelMain(ctx, alarmId)
        val pi = firePi(ctx, alarmId + SNOOZE_OFFSET, alarmId, 0)
        am(ctx).cancel(pi)
        pi.cancel()
    }

    private fun cancelMain(ctx: Context, alarmId: Int) {
        val pi = firePi(ctx, alarmId, alarmId, 0)
        am(ctx).cancel(pi)
    }

    private fun firePi(ctx: Context, requestCode: Int, alarmId: Int, snoozes: Int): PendingIntent {
        val i = Intent(ctx, AlarmReceiver::class.java)
            .setAction(ACTION_FIRE)
            .putExtra(EXTRA_ID, alarmId)
            .putExtra(EXTRA_SNOOZES, snoozes)
        return PendingIntent.getBroadcast(
            ctx, requestCode, i,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
    }

    private fun setAlarm(ctx: Context, atMillis: Long, pi: PendingIntent) {
        val show = PendingIntent.getActivity(
            ctx, 0, Intent(ctx, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val manager = am(ctx)
        try {
            // setAlarmClock: massima priorità, ignora Doze, mostra l'icona sveglia nella status bar.
            manager.setAlarmClock(AlarmManager.AlarmClockInfo(atMillis, show), pi)
        } catch (e: SecurityException) {
            manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, atMillis, pi)
        }
    }
}
