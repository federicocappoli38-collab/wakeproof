package com.wakeproof.app.ui

import android.widget.Toast
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.wakeproof.app.alarm.AlarmService
import com.wakeproof.app.data.Alarm
import com.wakeproof.app.data.Stats
import com.wakeproof.app.quiz.Quiz
import com.wakeproof.app.quiz.QuizBank
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import kotlin.math.roundToInt

/** Configurazione della sfida in modalità allenamento (senza sveglia). */
data class PracticeConfig(val required: Int, val difficulty: Int, val categories: Set<String>)

private enum class Phase { WAKE, QUIZ, DONE }

private const val MAX_REQUIRED = 8

@Composable
fun RingingScreen(practice: PracticeConfig?, onFinish: () -> Unit) {
    val ctx = LocalContext.current
    val ring by AlarmService.state.collectAsState()
    val isPractice = practice != null

    val difficulty = practice?.difficulty ?: ring?.difficulty ?: 2
    val cats = practice?.categories ?: ring?.categories ?: emptySet()

    var phase by remember { mutableStateOf(if (isPractice) Phase.QUIZ else Phase.WAKE) }
    var required by remember { mutableIntStateOf(practice?.required ?: ring?.required ?: 2) }
    var solved by remember { mutableIntStateOf(0) }
    var errors by remember { mutableIntStateOf(0) }
    val usedIds = remember { mutableSetOf<Int>() }
    var quiz by remember { mutableStateOf<Quiz?>(null) }
    var input by remember { mutableStateOf("") }
    var reveal by remember { mutableStateOf<String?>(null) }
    var lastQuiet by remember { mutableLongStateOf(0L) }
    var startedAt by remember { mutableLongStateOf(System.currentTimeMillis()) }
    var elapsed by remember { mutableLongStateOf(0L) }
    val shake = remember { Animatable(0f) }
    val scope = rememberCoroutineScope()

    fun nextQuiz() {
        val q = QuizBank.pick(ctx, difficulty, cats, usedIds)
        usedIds += q.id
        quiz = q
        input = ""
    }

    fun ping() {
        if (isPractice) return
        val now = System.currentTimeMillis()
        if (now - lastQuiet > 3000) {
            lastQuiet = now
            AlarmService.send(ctx, AlarmService.ACTION_QUIET)
        }
    }

    fun answer(correct: Boolean) {
        val q = quiz ?: return
        if (!isPractice) Stats.recordAnswer(ctx, correct)
        if (correct) {
            solved += 1
            if (solved >= required) {
                elapsed = System.currentTimeMillis() - startedAt
                phase = Phase.DONE
                if (!isPractice) {
                    Stats.recordWake(ctx, elapsed, (ring?.snoozesUsed ?: 0) > 0)
                    AlarmService.send(ctx, AlarmService.ACTION_DISMISS)
                }
            } else {
                nextQuiz()
            }
        } else {
            errors += 1
            reveal = if (q.multipleChoice) q.options.first() else q.answerText
            scope.launch {
                for (o in listOf(24f, -20f, 14f, -8f, 0f)) shake.animateTo(o, tween(55))
            }
        }
    }

    LaunchedEffect(phase) {
        if (phase == Phase.QUIZ && quiz == null) {
            startedAt = System.currentTimeMillis()
            nextQuiz()
        }
    }
    LaunchedEffect(reveal) {
        if (reveal != null) {
            delay(3200)
            reveal = null
            nextQuiz()
        }
    }
    // Sveglia posticipata / scaduta da un'altra parte: chiudi.
    LaunchedEffect(ring) {
        if (!isPractice && ring == null && phase != Phase.DONE) onFinish()
    }

    val progress = if (phase == Phase.DONE) 1f else solved.toFloat() / required.coerceAtLeast(1)

    BlueprintBackground(glow = 0.15f + 0.45f * progress, glowColor = if (phase == Phase.DONE) WP.Sun else WP.SunDeep) {
        AnimatedContent(
            targetState = phase,
            transitionSpec = { fadeIn(tween(350)) togetherWith fadeOut(tween(250)) },
            label = "phase"
        ) { ph ->
            when (ph) {
                Phase.WAKE -> WakePhase(
                    label = ring?.label ?: "",
                    required = required,
                    snoozeText = ring?.let { r ->
                        if (r.snoozeAllowed) "Posticipa ${r.snoozeMinutes} min · +1 problema (${r.snoozesLeft} rimasti)" else null
                    },
                    onSolve = { phase = Phase.QUIZ },
                    onSnooze = {
                        val m = ring?.snoozeMinutes ?: 5
                        AlarmService.send(ctx, AlarmService.ACTION_SNOOZE)
                        Toast.makeText(ctx, "Posticipata di $m minuti. Il prossimo giro avrai un problema in più.", Toast.LENGTH_LONG).show()
                    }
                )

                Phase.QUIZ -> Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
                    QuizHeader(solved, required, isPractice, onClose = onFinish)
                    val q = quiz
                    Box(
                        Modifier
                            .weight(1f)
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp)
                            .offset { IntOffset(shake.value.roundToInt(), 0) }
                    ) {
                        if (q != null) QuizCard(q, ctx.let { QuizBank.categoryName(it, q.cat) }, reveal)
                    }
                    if (q != null) {
                        if (q.multipleChoice) {
                            ChoicePad(q, enabled = reveal == null, onPick = { ping(); answer(it) })
                        } else {
                            AnswerBox(input, q.format, reveal != null)
                            NumberPad(
                                enabled = reveal == null,
                                onKey = { k ->
                                    ping()
                                    input = when (k) {
                                        "⌫" -> input.dropLast(1)
                                        "−" -> if (input.startsWith("-")) input.drop(1) else "-$input"
                                        else -> if (input.length < 14) input + k else input
                                    }
                                },
                                onSubmit = {
                                    if (Quiz.parseAnswer(input) != null) answer(q.isCorrect(input))
                                }
                            )
                        }
                        Row(
                            Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Errori: $errors", color = if (errors > 0) WP.Coral else WP.Faint, fontSize = 13.sp, fontFamily = MonoFamily)
                            Text(
                                if (required < MAX_REQUIRED) "Cambia problema (+1)" else "Cambia problema",
                                color = WP.Muted,
                                fontSize = 13.sp,
                                modifier = Modifier
                                    .clip(RoundedCornerShape(8.dp))
                                    .clickable(enabled = reveal == null) {
                                        ping()
                                        required = (required + 1).coerceAtMost(MAX_REQUIRED)
                                        nextQuiz()
                                    }
                                    .padding(8.dp)
                            )
                        }
                    }
                }

                Phase.DONE -> DonePhase(isPractice, elapsed, errors, solved, onFinish)
            }
        }
    }
}

@Composable
private fun WakePhase(
    label: String,
    required: Int,
    snoozeText: String?,
    onSolve: () -> Unit,
    onSnooze: () -> Unit,
) {
    var now by remember { mutableStateOf(LocalTime.now()) }
    LaunchedEffect(Unit) {
        while (true) {
            now = LocalTime.now()
            delay(1000)
        }
    }
    Column(
        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Spacer(Modifier.height(30.dp))
        Text(
            DateTimeFormatter.ofPattern("HH:mm").format(now),
            color = WP.Text,
            fontSize = 84.sp,
            fontWeight = FontWeight.ExtraLight
        )
        Text(label.ifBlank { "Sveglia" }, color = WP.Sun, fontSize = 18.sp)
        Spacer(Modifier.height(10.dp))
        RisingSun(0.05f, Modifier.fillMaxWidth().height(220.dp))
        Text(
            "Il sole sorge solo se risolvi $required ${if (required == 1) "problema" else "problemi"}.",
            color = WP.Muted,
            fontSize = 15.sp,
            textAlign = TextAlign.Center
        )
        Spacer(Modifier.weight(1f))
        Box(
            Modifier
                .fillMaxWidth()
                .height(64.dp)
                .clip(RoundedCornerShape(22.dp))
                .background(WP.Sun)
                .clickable { onSolve() },
            contentAlignment = Alignment.Center
        ) {
            Text("Risolvi per spegnere", color = WP.Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp)
        }
        if (snoozeText != null) {
            Spacer(Modifier.height(12.dp))
            Box(
                Modifier
                    .fillMaxWidth()
                    .height(54.dp)
                    .clip(RoundedCornerShape(18.dp))
                    .border(1.dp, WP.Faint, RoundedCornerShape(18.dp))
                    .clickable { onSnooze() },
                contentAlignment = Alignment.Center
            ) {
                Text(snoozeText, color = WP.Muted, fontSize = 14.sp)
            }
        }
        Spacer(Modifier.height(12.dp))
    }
}

@Composable
private fun QuizHeader(solved: Int, required: Int, practice: Boolean, onClose: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f)) {
            Text(
                if (practice) "ALLENAMENTO" else "SVEGLIA ATTIVA",
                color = if (practice) WP.Cyan else WP.Coral,
                fontFamily = MonoFamily,
                fontSize = 11.sp,
                letterSpacing = 1.5.sp
            )
            Text("Problema ${(solved + 1).coerceAtMost(required)} di $required", color = WP.Text, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            repeat(required) { i ->
                Box(
                    Modifier
                        .size(12.dp)
                        .clip(CircleShape)
                        .background(if (i < solved) WP.Sun else Color.Transparent)
                        .border(1.5.dp, if (i < solved) WP.Sun else WP.Faint, CircleShape)
                )
            }
        }
        if (practice) {
            Spacer(Modifier.width(10.dp))
            Text(
                "Esci",
                color = WP.Muted,
                modifier = Modifier.clip(RoundedCornerShape(8.dp)).clickable { onClose() }.padding(8.dp)
            )
        }
    }
}

@Composable
private fun QuizCard(q: Quiz, categoryName: String, reveal: String?) {
    Column(
        Modifier
            .fillMaxSize()
            .clip(RoundedCornerShape(24.dp))
            .background(WP.Card.copy(alpha = 0.94f))
            .border(1.dp, if (reveal != null) WP.Coral else WP.GridMajor, RoundedCornerShape(24.dp))
            .verticalScroll(rememberScrollState())
            .padding(18.dp)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                categoryName.uppercase(),
                color = WP.Cyan,
                fontFamily = MonoFamily,
                fontSize = 11.sp,
                letterSpacing = 1.sp,
                modifier = Modifier.weight(1f)
            )
            Text(
                "★".repeat(q.diff) + "☆".repeat(3 - q.diff),
                color = WP.Sun,
                fontSize = 13.sp
            )
        }
        Spacer(Modifier.height(10.dp))
        Text(q.question, color = WP.Text, fontSize = 18.sp, lineHeight = 25.sp)
        if (q.expr != null) {
            Spacer(Modifier.height(14.dp))
            MathBlock(q.expr)
        }
        if (reveal != null) {
            Spacer(Modifier.height(16.dp))
            Column(
                Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(WP.Coral.copy(alpha = 0.14f))
                    .padding(12.dp)
            ) {
                Text("Sbagliato. La risposta era:", color = WP.Coral, fontSize = 13.sp)
                Text(reveal, color = WP.Text, fontFamily = MonoFamily, fontSize = 17.sp)
                if (q.solution != null) Text(q.solution, color = WP.Muted, fontSize = 13.sp)
                Text("Arriva un problema nuovo…", color = WP.Faint, fontSize = 12.sp)
            }
        }
    }
}

/** Formula "pretty-printed" su più righe, in monospazio, ridimensionata per stare nello schermo. */
@Composable
private fun MathBlock(expr: String) {
    val lines = expr.split('\n')
    val maxChars = lines.maxOf { it.length }.coerceAtLeast(1)
    BoxWithConstraints(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(WP.Ink.copy(alpha = 0.7f))
            .padding(vertical = 14.dp, horizontal = 10.dp),
        contentAlignment = Alignment.Center
    ) {
        val density = LocalDensity.current
        val availPx = with(density) { maxWidth.toPx() }
        val maxPx = with(density) { 24.dp.toPx() }
        val fontPx = (availPx / (maxChars * 0.61f)).coerceAtMost(maxPx)
        val fs = with(density) { fontPx.toSp() }
        val lh = with(density) { (fontPx * 1.17f).toSp() }
        Box(Modifier.horizontalScroll(rememberScrollState())) {
            Text(
                expr,
                fontFamily = MonoFamily,
                fontSize = fs,
                lineHeight = lh,
                color = WP.Text,
                softWrap = false,
            )
        }
    }
}

@Composable
private fun AnswerBox(input: String, format: String, locked: Boolean) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp)) {
        Box(
            Modifier
                .fillMaxWidth()
                .height(58.dp)
                .clip(RoundedCornerShape(16.dp))
                .background(WP.Ink2)
                .border(1.5.dp, if (locked) WP.Coral else WP.Sun.copy(alpha = 0.7f), RoundedCornerShape(16.dp)),
            contentAlignment = Alignment.Center
        ) {
            Text(
                if (input.isEmpty()) "?" else input.replace('-', '−'),
                color = if (input.isEmpty()) WP.Faint else WP.Text,
                fontFamily = MonoFamily,
                fontWeight = FontWeight.Bold,
                fontSize = 28.sp
            )
        }
        Text("Formato: $format", color = WP.Faint, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp, start = 4.dp))
    }
}

@Composable
private fun NumberPad(enabled: Boolean, onKey: (String) -> Unit, onSubmit: () -> Unit) {
    val rows = listOf(
        listOf("7", "8", "9", "⌫"),
        listOf("4", "5", "6", "/"),
        listOf("1", "2", "3", "−"),
    )
    Column(Modifier.fillMaxWidth().padding(horizontal = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        rows.forEach { r ->
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                r.forEach { k ->
                    val special = k == "⌫" || k == "/" || k == "−"
                    PadKey(k, if (special) WP.Cyan else WP.Text, if (special) WP.Ink2 else WP.CardHi, enabled) { onKey(k) }
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            PadKey(".", WP.Cyan, WP.Ink2, enabled) { onKey(".") }
            PadKey("0", WP.Text, WP.CardHi, enabled) { onKey("0") }
            PadKey("✓", WP.Ink, WP.Sun, enabled, weight = 2f) { onSubmit() }
        }
    }
}

@Composable
private fun RowScope.PadKey(
    label: String,
    fg: Color,
    bg: Color,
    enabled: Boolean,
    weight: Float = 1f,
    onClick: () -> Unit,
) {
    Box(
        Modifier
            .weight(weight)
            .height(56.dp)
            .clip(RoundedCornerShape(16.dp))
            .background(bg)
            .clickable(enabled = enabled) { onClick() },
        contentAlignment = Alignment.Center
    ) {
        Text(label, color = fg, fontSize = 24.sp, fontWeight = FontWeight.Medium, fontFamily = MonoFamily)
    }
}

@Composable
private fun ChoicePad(q: Quiz, enabled: Boolean, onPick: (Boolean) -> Unit) {
    val order = remember(q.id) { q.options.indices.shuffled() }
    Column(
        Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        order.forEachIndexed { pos, idx ->
            Row(
                Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(16.dp))
                    .background(WP.CardHi)
                    .border(1.dp, WP.GridMajor, RoundedCornerShape(16.dp))
                    .clickable(enabled = enabled) { onPick(idx == 0) }
                    .padding(horizontal = 14.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    "ABCD"[pos].toString(),
                    color = WP.Sun,
                    fontFamily = MonoFamily,
                    fontWeight = FontWeight.Bold,
                    modifier = Modifier.width(26.dp)
                )
                Text(q.options[idx], color = WP.Text, fontFamily = MonoFamily, fontSize = 15.sp)
            }
        }
    }
}

@Composable
private fun DonePhase(practice: Boolean, elapsed: Long, errors: Int, solved: Int, onFinish: () -> Unit) {
    Column(
        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Spacer(Modifier.height(20.dp))
        RisingSun(1f, Modifier.fillMaxWidth().height(260.dp))
        Text(
            if (practice) "Allenamento completato" else "Sveglia spenta!",
            color = WP.Sun,
            fontSize = 30.sp,
            fontWeight = FontWeight.Bold
        )
        Text(
            if (practice) "Il cervello è caldo." else "Buongiorno, ingegnere.",
            color = WP.Muted,
            fontSize = 16.sp
        )
        Spacer(Modifier.height(24.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            DoneStat("Tempo", formatMs(elapsed), Modifier.weight(1f))
            DoneStat("Risolti", solved.toString(), Modifier.weight(1f))
            DoneStat("Errori", errors.toString(), Modifier.weight(1f))
        }
        Spacer(Modifier.weight(1f))
        Box(
            Modifier
                .fillMaxWidth()
                .height(60.dp)
                .clip(RoundedCornerShape(20.dp))
                .background(WP.Sun)
                .clickable { onFinish() },
            contentAlignment = Alignment.Center
        ) {
            Text(if (practice) "Chiudi" else "Buona giornata", color = WP.Ink, fontWeight = FontWeight.Bold, fontSize = 17.sp)
        }
    }
}

@Composable
private fun DoneStat(label: String, value: String, modifier: Modifier) {
    Column(
        modifier
            .clip(RoundedCornerShape(16.dp))
            .background(WP.Card)
            .border(1.dp, WP.GridMajor, RoundedCornerShape(16.dp))
            .padding(12.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(label.uppercase(), color = WP.Muted, fontSize = 11.sp, letterSpacing = 1.sp)
        Text(value, color = WP.Text, fontFamily = MonoFamily, fontWeight = FontWeight.Bold, fontSize = 18.sp)
    }
}

@Suppress("unused")
private fun difficultyName(d: Int) = Alarm.DIFFICULTY_NAMES.getOrElse(d) { "" }
