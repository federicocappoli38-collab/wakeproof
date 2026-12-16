package com.wakeproof.app.data

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import org.json.JSONArray

/** Archivio semplice delle sveglie su SharedPreferences (JSON). */
object AlarmRepository {
    private const val PREFS = "wakeproof"
    private const val KEY_ALARMS = "alarms"
    private const val KEY_NEXT_ID = "next_id"

    /** Incrementato a ogni modifica: la UI lo osserva per ricaricare. */
    val version = MutableStateFlow(0)

    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    @Synchronized
    fun all(ctx: Context): List<Alarm> {
        val raw = prefs(ctx).getString(KEY_ALARMS, null) ?: return emptyList()
        return try {
            val arr = JSONArray(raw)
            (0 until arr.length()).map { Alarm.fromJson(arr.getJSONObject(it)) }
                .sortedWith(compareBy({ it.hour }, { it.minute }))
        } catch (e: Exception) {
            emptyList()
        }
    }

    fun get(ctx: Context, id: Int): Alarm? = all(ctx).firstOrNull { it.id == id }

    @Synchronized
    private fun write(ctx: Context, list: List<Alarm>) {
        val arr = JSONArray()
        list.forEach { arr.put(it.toJson()) }
        prefs(ctx).edit().putString(KEY_ALARMS, arr.toString()).apply()
        version.value = version.value + 1
    }

    @Synchronized
    fun save(ctx: Context, alarm: Alarm) {
        val list = all(ctx).filter { it.id != alarm.id } + alarm
        write(ctx, list)
    }

    @Synchronized
    fun delete(ctx: Context, id: Int) {
        write(ctx, all(ctx).filter { it.id != id })
    }

    @Synchronized
    fun newId(ctx: Context): Int {
        val p = prefs(ctx)
        val id = p.getInt(KEY_NEXT_ID, 1)
        p.edit().putInt(KEY_NEXT_ID, id + 1).apply()
        return id
    }
}

/** Statistiche dei risvegli. */
object Stats {
    private const val PREFS = "wakeproof_stats"
    val version = MutableStateFlow(0)

    data class Snapshot(
        val solved: Int,
        val wrong: Int,
        val wakeUps: Int,
        val bestWakeMs: Long,
        val lastWakeMs: Long,
        val streak: Int,
    )

    private fun prefs(ctx: Context) = ctx.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun get(ctx: Context): Snapshot {
        val p = prefs(ctx)
        return Snapshot(
            solved = p.getInt("solved", 0),
            wrong = p.getInt("wrong", 0),
            wakeUps = p.getInt("wakeups", 0),
            bestWakeMs = p.getLong("best", 0L),
            lastWakeMs = p.getLong("last", 0L),
            streak = p.getInt("streak", 0),
        )
    }

    fun recordAnswer(ctx: Context, correct: Boolean) {
        val p = prefs(ctx)
        val key = if (correct) "solved" else "wrong"
        p.edit().putInt(key, p.getInt(key, 0) + 1).apply()
        version.value = version.value + 1
    }

    /** Sveglia spenta: durata totale della sfida e se nessun posticipo è stato usato. */
    fun recordWake(ctx: Context, durationMs: Long, usedSnooze: Boolean) {
        val p = prefs(ctx)
        val best = p.getLong("best", 0L)
        val today = java.time.LocalDate.now().toEpochDay()
        val lastDay = p.getLong("streak_day", -10L)
        var streak = p.getInt("streak", 0)
        if (usedSnooze) {
            streak = 0
        } else if (lastDay != today) {
            streak = if (lastDay == today - 1) streak + 1 else 1
        }
        p.edit()
            .putInt("wakeups", p.getInt("wakeups", 0) + 1)
            .putLong("last", durationMs)
            .putLong("best", if (best == 0L || durationMs < best) durationMs else best)
            .putInt("streak", streak)
            .putLong("streak_day", today)
            .apply()
        version.value = version.value + 1
    }
}
