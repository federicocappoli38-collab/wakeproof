package com.wakeproof.app.alarm

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.wakeproof.app.data.AlarmRepository
import java.time.ZonedDateTime

class AlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != AlarmScheduler.ACTION_FIRE) return
        val id = intent.getIntExtra(AlarmScheduler.EXTRA_ID, -1)
        val snoozes = intent.getIntExtra(AlarmScheduler.EXTRA_SNOOZES, 0)
        val alarm = AlarmRepository.get(context, id) ?: return

        if (snoozes == 0) {
            if (alarm.days != 0) {
                // Sveglia ripetuta: programma subito la prossima occorrenza.
                AlarmScheduler.schedule(context, alarm, ZonedDateTime.now().plusSeconds(60))
            } else {
                // Sveglia singola: si disattiva dopo aver suonato (come sui Samsung).
                AlarmRepository.save(context, alarm.copy(enabled = false, dateEpochDay = null))
            }
        }
        AlarmService.start(context, id, snoozes)
    }
}

/** Dopo il riavvio o un cambio di ora/fuso, riprogramma tutte le sveglie. */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        AlarmScheduler.scheduleAll(context)
    }
}
