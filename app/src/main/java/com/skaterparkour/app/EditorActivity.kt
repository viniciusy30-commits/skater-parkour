package com.skaterparkour.app

import android.os.Bundle
import android.view.WindowManager
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/** Editor de mapas: o mapa visto de cima, onde se monta peças, checkpoints, ondas de inimigos e a chegada. */
class EditorActivity : AppCompatActivity() {
    private lateinit var view: EditorView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        view = EditorView(this)
        setContentView(view)
        ViewCompat.setOnApplyWindowInsetsListener(view) { _, ins ->
            val c = ins.getInsets(WindowInsetsCompat.Type.displayCutout())
            view.insL = c.left.toFloat(); view.insR = c.right.toFloat(); view.invalidate()
            ins
        }
        val c = WindowInsetsControllerCompat(window, window.decorView)
        c.hide(WindowInsetsCompat.Type.systemBars())
        c.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
    }

    override fun onPause() { super.onPause(); view.saveNow() }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() { view.saveNow(); finish() }

    /** salva e volta ao jogo já no mapa novo */
    fun play() { view.saveNow(); LevelStore.playNow = true; finish() }
    fun leave() { view.saveNow(); finish() }
}
