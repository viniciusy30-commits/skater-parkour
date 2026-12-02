package com.skaterparkour.app

import android.opengl.GLSurfaceView
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

class MainActivity : AppCompatActivity() {
    private lateinit var glView: GLSurfaceView
    private lateinit var renderer: Renderer
    private lateinit var hudView: HudView
    private val input = Input()
    private val hud = HudState()
    private val audio = Audio()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        glView = GLSurfaceView(this)
        glView.setEGLContextClientVersion(3)
        glView.setEGLConfigChooser(8, 8, 8, 8, 24, 0)
        glView.preserveEGLContextOnPause = true
        renderer = Renderer(this, input, hud, audio)
        glView.setRenderer(renderer)
        glView.renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
        hudView = HudView(this, input, hud) { a -> menu(a) }
        val root = FrameLayout(this)
        root.addView(glView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        root.addView(hudView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        setContentView(root)
        hud.title = "Neon Drift v" + Updater.installedVersion(this)
        immersive()
        Updater.autoCheck(this)
    }

    private fun immersive() {
        val c = WindowInsetsControllerCompat(window, window.decorView)
        c.hide(WindowInsetsCompat.Type.systemBars())
        c.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
    }

    private fun setPaused(p: Boolean) {
        hud.paused = p; renderer.paused = p; audio.paused = p
    }

    private fun menu(a: String) {
        when (a) {
            "pause" -> setPaused(true)
            "resume" -> setPaused(false)
            "restart" -> { renderer.action("restart"); setPaused(false) }
            "dance" -> { renderer.action("dance"); setPaused(false) }
            "update" -> Updater.checkManual(this) { msg -> Toast.makeText(this, msg, Toast.LENGTH_SHORT).show() }
            "fight", "train", "train2", "viewer", "parkour", "city", "roofs" -> { renderer.action(a); setPaused(false) }
            else -> if (a.startsWith("v:")) renderer.action(a)
        }
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) { super.onWindowFocusChanged(hasFocus); if (hasFocus) immersive() }
    override fun onPause() { super.onPause(); glView.onPause(); if (!hud.loading) setPaused(true); audio.paused = true }
    override fun onResume() { super.onResume(); glView.onResume(); if (!hud.paused) audio.paused = false }
    override fun onDestroy() { audio.stop(); super.onDestroy() }
    @Deprecated("Deprecated in Java")
    override fun onBackPressed() { if (hud.paused) setPaused(false) else setPaused(true) }
}
