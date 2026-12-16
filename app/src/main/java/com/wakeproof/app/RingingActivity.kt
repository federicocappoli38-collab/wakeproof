package com.wakeproof.app

import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.wakeproof.app.alarm.AlarmService
import com.wakeproof.app.ui.PracticeConfig
import com.wakeproof.app.ui.RingingScreen
import com.wakeproof.app.ui.WakeProofTheme

class RingingActivity : ComponentActivity() {

    companion object {
        const val EXTRA_PRACTICE = "practice"
        const val EXTRA_COUNT = "count"
        const val EXTRA_DIFFICULTY = "difficulty"
        const val EXTRA_CATEGORIES = "categories"
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1) {
            setShowWhenLocked(true)
            setTurnScreenOn(true)
        } else {
            @Suppress("DEPRECATION")
            window.addFlags(
                WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED or WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
            )
        }
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        val practice = intent.getBooleanExtra(EXTRA_PRACTICE, false)
        if (!practice && AlarmService.state.value == null) {
            finish()
            return
        }
        val config = if (practice) {
            PracticeConfig(
                required = intent.getIntExtra(EXTRA_COUNT, 2),
                difficulty = intent.getIntExtra(EXTRA_DIFFICULTY, 2),
                categories = intent.getStringArrayListExtra(EXTRA_CATEGORIES)?.toSet() ?: emptySet(),
            )
        } else null

        // Durante una sveglia vera il tasto indietro non serve a scappare.
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(!practice) {
            override fun handleOnBackPressed() {}
        })

        setContent {
            WakeProofTheme {
                RingingScreen(practice = config, onFinish = { finish() })
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        // Se è aperto un allenamento e scatta una sveglia vera, passa alla sveglia.
        val wasPractice = this.intent.getBooleanExtra(EXTRA_PRACTICE, false)
        val isPractice = intent.getBooleanExtra(EXTRA_PRACTICE, false)
        if (wasPractice != isPractice || isPractice) {
            setIntent(intent)
            recreate()
        }
    }
}
