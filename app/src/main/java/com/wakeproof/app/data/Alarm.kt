package com.wakeproof.app.data

import org.json.JSONArray
import org.json.JSONObject
import java.time.LocalDate
import java.time.LocalTime
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

/**
 * Una sveglia.
 * days: bitmask, bit0 = lunedì … bit6 = domenica. 0 = non ripetuta.
 * dateEpochDay: data specifica (solo se days == 0).
 * difficulty: 0 = misto, 1 = facile, 2 = medio, 3 = impegnativo.
 */
data class Alarm(
    val id: Int,
    val hour: Int = 7,
    val minute: Int = 0,
    val days: Int = 0,
    val dateEpochDay: Long? = null,
    val enabled: Boolean = true,
    val label: String = "",
    val ringtoneUri: String? = null,
    val ringtoneName: String = "Suoneria predefinita",
    val vibrate: Boolean = true,
    val volume: Float = 0.8f,
    val crescendo: Boolean = true,
    val snoozeEnabled: Boolean = true,
    val snoozeMinutes: Int = 5,
    val snoozeMax: Int = 3,
    val quizCount: Int = 2,
    val difficulty: Int = 1,
    val categories: Set<String> = emptySet(),
) {
    fun toJson(): JSONObject = JSONObject().apply {
        put("id", id)
        put("hour", hour)
        put("minute", minute)
        put("days", days)
        if (dateEpochDay != null) put("date", dateEpochDay)
        put("enabled", enabled)
        put("label", label)
        if (ringtoneUri != null) put("ringtoneUri", ringtoneUri)
        put("ringtoneName", ringtoneName)
        put("vibrate", vibrate)
        put("volume", volume.toDouble())
        put("crescendo", crescendo)
        put("snoozeEnabled", snoozeEnabled)
        put("snoozeMinutes", snoozeMinutes)
        put("snoozeMax", snoozeMax)
        put("quizCount", quizCount)
        put("difficulty", difficulty)
        put("categories", JSONArray(categories.toList()))
    }

    /** Prossimo istante in cui deve suonare, a partire da [from]. null se non suonerà più. */
    fun nextTrigger(from: ZonedDateTime = ZonedDateTime.now()): ZonedDateTime? {
        val time = LocalTime.of(hour, minute)
        if (days != 0) {
            for (i in 0..7) {
                val d = from.toLocalDate().plusDays(i.toLong())
                val bit = d.dayOfWeek.value - 1
                if (days and (1 shl bit) != 0) {
                    val t = ZonedDateTime.of(d, time, from.zone)
                    if (t.isAfter(from)) return t
                }
            }
            return null
        }
        if (dateEpochDay != null) {
            val t = ZonedDateTime.of(LocalDate.ofEpochDay(dateEpochDay), time, from.zone)
            return if (t.isAfter(from)) t else null
        }
        var t = ZonedDateTime.of(from.toLocalDate(), time, from.zone)
        if (!t.isAfter(from)) t = t.plusDays(1)
        return t
    }

    fun timeText(): String = String.format(Locale.ITALY, "%02d:%02d", hour, minute)

    fun repeatSummary(): String {
        if (days == 0x7F) return "Tutti i giorni"
        if (days == 0x1F) return "Lun – Ven"
        if (days == 0x60) return "Weekend"
        if (days != 0) {
            return DAY_SHORT.indices.filter { days and (1 shl it) != 0 }.joinToString(", ") { DAY_SHORT[it] }
        }
        val next = nextTrigger() ?: return "Data passata"
        val today = LocalDate.now()
        val d = next.toLocalDate()
        val prefix = when (d) {
            today -> "Oggi"
            today.plusDays(1) -> "Domani"
            else -> null
        }
        val f = DateTimeFormatter.ofPattern("EEE d MMM", Locale.ITALIAN).format(d)
        return if (prefix != null) "$prefix · $f" else f.replaceFirstChar { it.uppercase() }
    }

    companion object {
        val DAY_LETTERS = listOf("L", "M", "M", "G", "V", "S", "D")
        val DAY_SHORT = listOf("Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom")
        val DIFFICULTY_NAMES = listOf("Misto", "Facile", "Medio", "Impegnativo")

        fun fromJson(o: JSONObject): Alarm {
            val cats = mutableSetOf<String>()
            o.optJSONArray("categories")?.let { arr ->
                for (i in 0 until arr.length()) cats.add(arr.getString(i))
            }
            return Alarm(
                id = o.getInt("id"),
                hour = o.optInt("hour", 7),
                minute = o.optInt("minute", 0),
                days = o.optInt("days", 0),
                dateEpochDay = if (o.has("date")) o.getLong("date") else null,
                enabled = o.optBoolean("enabled", true),
                label = o.optString("label", ""),
                ringtoneUri = if (o.has("ringtoneUri")) o.getString("ringtoneUri") else null,
                ringtoneName = o.optString("ringtoneName", "Suoneria predefinita"),
                vibrate = o.optBoolean("vibrate", true),
                volume = o.optDouble("volume", 0.8).toFloat(),
                crescendo = o.optBoolean("crescendo", true),
                snoozeEnabled = o.optBoolean("snoozeEnabled", true),
                snoozeMinutes = o.optInt("snoozeMinutes", 5),
                snoozeMax = o.optInt("snoozeMax", 3),
                quizCount = o.optInt("quizCount", 2),
                difficulty = o.optInt("difficulty", 1),
                categories = cats,
            )
        }
    }
}
