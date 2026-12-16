package com.wakeproof.app.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.snapping.rememberSnapFlingBehavior
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin

/** Sfondo "carta millimetrata" da progetto, con un bagliore d'alba in basso. */
@Composable
fun BlueprintBackground(
    modifier: Modifier = Modifier,
    glow: Float = 0.35f,
    glowColor: Color = WP.SunDeep,
    content: @Composable BoxScope.() -> Unit,
) {
    Box(modifier.fillMaxSize().background(WP.Ink)) {
        Canvas(Modifier.fillMaxSize()) {
            val step = 22.dp.toPx()
            var i = 0
            var xx = 0f
            while (xx < size.width) {
                drawLine(if (i % 5 == 0) WP.GridMajor else WP.Grid, Offset(xx, 0f), Offset(xx, size.height), 1f)
                xx += step; i++
            }
            i = 0
            var yy = 0f
            while (yy < size.height) {
                drawLine(if (i % 5 == 0) WP.GridMajor else WP.Grid, Offset(0f, yy), Offset(size.width, yy), 1f)
                yy += step; i++
            }
            if (glow > 0f) {
                drawRect(
                    Brush.radialGradient(
                        colors = listOf(glowColor.copy(alpha = glow), Color.Transparent),
                        center = Offset(size.width / 2f, size.height * 1.05f),
                        radius = size.width * 1.1f,
                    )
                )
            }
        }
        content()
    }
}

/**
 * Il sole di WakeProof: [progress] da 0 (notte, sotto l'orizzonte, freddo) a 1 (sorto, caldo).
 */
@Composable
fun RisingSun(progress: Float, modifier: Modifier = Modifier, spin: Boolean = true) {
    val p by animateFloatAsState(progress.coerceIn(0f, 1f), tween(900), label = "sun")
    val inf = rememberInfiniteTransition(label = "rays")
    val rot by inf.animateFloat(
        0f, 360f,
        infiniteRepeatable(tween(24_000, easing = LinearEasing), RepeatMode.Restart),
        label = "rot"
    )
    val pulse by inf.animateFloat(
        0.92f, 1.08f,
        infiniteRepeatable(tween(1400), RepeatMode.Reverse),
        label = "pulse"
    )
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        val horizon = h * 0.78f
        val r = w * 0.17f
        val cy = horizon + r * 0.9f - (r * 0.9f + h * 0.30f) * p
        val cx = w / 2f
        val col = lerp(Color(0xFF6C7BD9), WP.Sun, p)
        // alone
        drawCircle(
            Brush.radialGradient(listOf(col.copy(alpha = 0.35f * pulse), Color.Transparent), Offset(cx, cy), r * 2.6f),
            r * 2.6f, Offset(cx, cy)
        )
        // raggi
        rotate(if (spin) rot else 0f, Offset(cx, cy)) {
            for (k in 0 until 12) {
                val a = Math.toRadians(k * 30.0)
                val r1 = r * 1.35f
                val r2 = r * (if (k % 2 == 0) 1.85f else 1.6f) * pulse
                drawLine(
                    col, Offset(cx + r1 * cos(a).toFloat(), cy + r1 * sin(a).toFloat()),
                    Offset(cx + r2 * cos(a).toFloat(), cy + r2 * sin(a).toFloat()),
                    strokeWidth = r * 0.14f, cap = StrokeCap.Round
                )
            }
        }
        drawCircle(col, r, Offset(cx, cy))
        // maschera sotto l'orizzonte
        drawRect(WP.Ink, Offset(0f, horizon), Size(w, h - horizon))
        drawLine(WP.Cyan, Offset(w * 0.08f, horizon), Offset(w * 0.92f, horizon), 3.dp.toPx(), StrokeCap.Round)
        // tacche di quota, stile disegno tecnico
        val tick = 6.dp.toPx()
        var tx = w * 0.12f
        while (tx < w * 0.9f) {
            drawLine(WP.Faint, Offset(tx, horizon + 6.dp.toPx()), Offset(tx, horizon + 6.dp.toPx() + tick), 1.5f)
            tx += w * 0.08f
        }
    }
}

/** Rullo a scorrimento infinito, stile orologio Samsung. */
@Composable
fun WheelPicker(
    count: Int,
    initial: Int,
    onChange: (Int) -> Unit,
    modifier: Modifier = Modifier,
    itemHeight: Dp = 62.dp,
    label: (Int) -> String,
) {
    val visible = 3
    val repeats = 1000
    val total = count * repeats
    val startIndex = remember { (repeats / 2) * count + initial }
    val state = rememberLazyListState(initialFirstVisibleItemIndex = startIndex - visible / 2)
    val fling = rememberSnapFlingBehavior(lazyListState = state)
    val centerIndex by remember {
        derivedStateOf {
            val info = state.layoutInfo
            val vc = (info.viewportStartOffset + info.viewportEndOffset) / 2
            info.visibleItemsInfo.minByOrNull { abs(it.offset + it.size / 2 - vc) }?.index ?: startIndex
        }
    }
    LaunchedEffect(centerIndex) { onChange(centerIndex % count) }

    Box(modifier.height(itemHeight * visible), contentAlignment = Alignment.Center) {
        Box(
            Modifier
                .fillMaxWidth()
                .height(itemHeight)
                .clip(RoundedCornerShape(16.dp))
                .background(WP.Sun.copy(alpha = 0.07f))
        )
        LazyColumn(
            state = state,
            flingBehavior = fling,
            modifier = Modifier.fillMaxSize(),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            items(total) { i ->
                val sel = i == centerIndex
                Box(Modifier.height(itemHeight).fillMaxWidth(), contentAlignment = Alignment.Center) {
                    Text(
                        label(i % count),
                        fontSize = if (sel) 50.sp else 34.sp,
                        fontWeight = if (sel) FontWeight.Light else FontWeight.ExtraLight,
                        color = if (sel) WP.Text else WP.Faint,
                        textAlign = TextAlign.Center,
                    )
                }
            }
        }
    }
}

/** Cerchietti dei giorni della settimana. */
@Composable
fun DayToggles(days: Int, onChange: (Int) -> Unit, modifier: Modifier = Modifier) {
    Row(modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        com.wakeproof.app.data.Alarm.DAY_LETTERS.forEachIndexed { idx, letter ->
            val on = days and (1 shl idx) != 0
            val weekendColor = if (idx == 6) WP.Coral else if (idx == 5) WP.Cyan else WP.Text
            Box(
                Modifier
                    .size(40.dp)
                    .clip(CircleShape)
                    .background(if (on) WP.Sun.copy(alpha = 0.18f) else Color.Transparent)
                    .border(1.5.dp, if (on) WP.Sun else WP.Faint, CircleShape)
                    .clickable { onChange(days xor (1 shl idx)) },
                contentAlignment = Alignment.Center
            ) {
                Text(letter, color = if (on) WP.Sun else weekendColor.copy(alpha = 0.8f), fontWeight = FontWeight.SemiBold)
            }
        }
    }
}

/** Lettere dei giorni nella lista (quelli attivi evidenziati). */
@Composable
fun DayStrip(days: Int, enabled: Boolean) {
    Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
        com.wakeproof.app.data.Alarm.DAY_LETTERS.forEachIndexed { idx, l ->
            val on = days and (1 shl idx) != 0
            Text(
                l,
                fontSize = 12.sp,
                fontWeight = if (on) FontWeight.Bold else FontWeight.Normal,
                color = when {
                    !on -> WP.Faint
                    !enabled -> WP.Muted
                    else -> WP.Sun
                }
            )
        }
    }
}

@Composable
fun SectionCard(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Column(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(22.dp))
            .background(WP.Card.copy(alpha = 0.92f))
            .border(1.dp, WP.GridMajor, RoundedCornerShape(22.dp))
            .padding(vertical = 6.dp)
    ) { content() }
}

@Composable
fun SettingRow(
    title: String,
    subtitle: String? = null,
    checked: Boolean? = null,
    onCheckedChange: ((Boolean) -> Unit)? = null,
    onClick: (() -> Unit)? = null,
    trailing: (@Composable () -> Unit)? = null,
) {
    Row(
        Modifier
            .fillMaxWidth()
            .then(if (onClick != null) Modifier.clickable { onClick() } else Modifier)
            .padding(horizontal = 18.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, color = WP.Text, fontSize = 16.sp)
            if (subtitle != null) Text(subtitle, color = if (checked == false) WP.Muted else WP.Sun, fontSize = 13.sp)
        }
        if (trailing != null) trailing()
        if (checked != null) {
            WPSwitch(checked, onCheckedChange ?: {})
        }
    }
}

@Composable
fun WPSwitch(checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Switch(
        checked = checked,
        onCheckedChange = onCheckedChange,
        colors = SwitchDefaults.colors(
            checkedThumbColor = WP.Ink,
            checkedTrackColor = WP.Sun,
            uncheckedThumbColor = WP.Muted,
            uncheckedTrackColor = WP.Ink2,
            uncheckedBorderColor = WP.Faint,
        )
    )
}

@Composable
fun Chip(text: String, selected: Boolean, onClick: () -> Unit, accent: Color = WP.Sun) {
    Box(
        Modifier
            .clip(RoundedCornerShape(50))
            .background(if (selected) accent.copy(alpha = 0.18f) else Color.Transparent)
            .border(1.dp, if (selected) accent else WP.Faint, RoundedCornerShape(50))
            .clickable { onClick() }
            .padding(horizontal = 14.dp, vertical = 8.dp)
    ) {
        Text(text, color = if (selected) accent else WP.Muted, fontSize = 14.sp)
    }
}

@Composable
fun WPDivider() {
    Box(Modifier.fillMaxWidth().padding(horizontal = 18.dp).height(1.dp).background(WP.GridMajor))
}

/** Piccolo arco decorativo stile goniometro (non usato per i dati). */
@Composable
fun ArcMark(modifier: Modifier = Modifier, color: Color = WP.Cyan) {
    Canvas(modifier) {
        drawArc(color, 200f, 140f, false, style = Stroke(2.dp.toPx(), cap = StrokeCap.Round))
    }
}
