package com.wakeproof.app.quiz

import android.content.Context
import org.json.JSONObject
import kotlin.math.abs

data class Category(val id: String, val name: String)

data class Quiz(
    val id: Int,
    val cat: String,
    val diff: Int,
    val multipleChoice: Boolean,
    val question: String,
    val expr: String?,
    val answer: Double,
    val answerText: String,
    val tolerance: Double,
    val format: String,
    /** Per i quiz a scelta multipla: la prima opzione è quella corretta. */
    val options: List<String>,
    val solution: String?,
) {
    fun isCorrect(input: String): Boolean {
        val v = parseAnswer(input) ?: return false
        return abs(v - answer) <= tolerance + 1e-9
    }

    companion object {
        fun parseAnswer(raw: String): Double? {
            val t = raw.trim().replace(',', '.').replace('−', '-')
            if (t.isEmpty()) return null
            val parts = t.split('/')
            return when (parts.size) {
                1 -> parts[0].toDoubleOrNull()
                2 -> {
                    val a = parts[0].toDoubleOrNull()
                    val b = parts[1].toDoubleOrNull()
                    if (a == null || b == null || b == 0.0) null else a / b
                }
                else -> null
            }
        }
    }
}

object QuizBank {
    @Volatile
    private var loaded: Pair<List<Category>, List<Quiz>>? = null

    private fun load(ctx: Context): Pair<List<Category>, List<Quiz>> {
        loaded?.let { return it }
        synchronized(this) {
            loaded?.let { return it }
            val text = ctx.assets.open("quiz.json").bufferedReader(Charsets.UTF_8).use { it.readText() }
            val root = JSONObject(text)
            val cats = root.getJSONArray("categories").let { arr ->
                (0 until arr.length()).map {
                    val o = arr.getJSONObject(it)
                    Category(o.getString("id"), o.getString("name"))
                }
            }
            val qs = root.getJSONArray("quizzes")
            val list = ArrayList<Quiz>(qs.length())
            for (i in 0 until qs.length()) {
                val o = qs.getJSONObject(i)
                val opts = o.optJSONArray("o")
                list.add(
                    Quiz(
                        id = o.getInt("id"),
                        cat = o.getString("c"),
                        diff = o.getInt("d"),
                        multipleChoice = o.getString("t") == "m",
                        question = o.getString("q"),
                        expr = if (o.has("e")) o.getString("e") else null,
                        answer = o.optDouble("a", 0.0),
                        answerText = o.optString("as", ""),
                        tolerance = o.optDouble("tol", 1e-6),
                        format = o.optString("f", ""),
                        options = if (opts == null) emptyList() else (0 until opts.length()).map { opts.getString(it) },
                        solution = if (o.has("s")) o.getString("s") else null,
                    )
                )
            }
            val res = cats to list
            loaded = res
            return res
        }
    }

    fun categories(ctx: Context): List<Category> = load(ctx).first

    fun count(ctx: Context): Int = load(ctx).second.size

    fun countFor(ctx: Context, difficulty: Int, cats: Set<String>): Int = pool(ctx, difficulty, cats).size

    fun categoryName(ctx: Context, id: String): String =
        categories(ctx).firstOrNull { it.id == id }?.name ?: id

    private fun pool(ctx: Context, difficulty: Int, cats: Set<String>): List<Quiz> {
        val all = load(ctx).second
        val byCat = if (cats.isEmpty()) all else all.filter { it.cat in cats }
        val byDiff = if (difficulty == 0) byCat else byCat.filter { it.diff == difficulty }
        return when {
            byDiff.isNotEmpty() -> byDiff
            byCat.isNotEmpty() -> byCat
            else -> all
        }
    }

    /** Sceglie un quiz non ancora visto (ricorda gli id usati per evitare ripetizioni). */
    fun pick(ctx: Context, difficulty: Int, cats: Set<String>, exclude: Set<Int> = emptySet()): Quiz {
        val p = pool(ctx, difficulty, cats)
        val prefs = ctx.applicationContext.getSharedPreferences("wakeproof_seen", Context.MODE_PRIVATE)
        val seen = prefs.getStringSet("seen", emptySet())!!.mapNotNull { it.toIntOrNull() }.toMutableSet()
        var candidates = p.filter { it.id !in seen && it.id !in exclude }
        if (candidates.isEmpty()) {
            // Tutto il gruppo è già uscito: si ricomincia per questo gruppo.
            seen.removeAll(p.map { it.id }.toSet())
            candidates = p.filter { it.id !in exclude }
            if (candidates.isEmpty()) candidates = p
        }
        val q = candidates.random()
        seen.add(q.id)
        prefs.edit().putStringSet("seen", seen.map { it.toString() }.toSet()).apply()
        return q
    }
}
