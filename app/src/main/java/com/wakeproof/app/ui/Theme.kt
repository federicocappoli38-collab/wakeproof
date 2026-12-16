package com.wakeproof.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import com.wakeproof.app.R

object WP {
    val Ink = Color(0xFF0A0F1E)
    val Ink2 = Color(0xFF0F172C)
    val Card = Color(0xFF131D38)
    val CardHi = Color(0xFF1A2748)
    val Grid = Color(0xFF16213D)
    val GridMajor = Color(0xFF1E2C52)
    val Sun = Color(0xFFFFB547)
    val SunDeep = Color(0xFFFF7A45)
    val Coral = Color(0xFFFF5D5D)
    val Cyan = Color(0xFF5CE1E6)
    val Mint = Color(0xFF6EE7A8)
    val Text = Color(0xFFEAF0FF)
    val Muted = Color(0xFF8A96B8)
    val Faint = Color(0xFF4A5678)
}

val MonoFamily = FontFamily(
    Font(R.font.dejavu_mono, FontWeight.Normal),
    Font(R.font.dejavu_mono_bold, FontWeight.Bold),
)

private val scheme = darkColorScheme(
    primary = WP.Sun,
    onPrimary = WP.Ink,
    secondary = WP.Cyan,
    onSecondary = WP.Ink,
    tertiary = WP.Coral,
    background = WP.Ink,
    onBackground = WP.Text,
    surface = WP.Card,
    onSurface = WP.Text,
    surfaceVariant = WP.CardHi,
    onSurfaceVariant = WP.Muted,
    surfaceContainerHigh = WP.CardHi,
    surfaceContainerHighest = WP.CardHi,
    surfaceContainer = WP.Card,
    outline = WP.Faint,
    error = WP.Coral,
)

@Composable
fun WakeProofTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = scheme, content = content)
}
