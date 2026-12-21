package com.skaterparkour.app

import android.opengl.GLSurfaceView
import javax.microedition.khronos.egl.EGL10
import javax.microedition.khronos.egl.EGLConfig
import javax.microedition.khronos.egl.EGLDisplay
import android.os.Build
import android.os.Bundle
import android.view.Surface
import android.view.SurfaceHolder
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/** usa antialiasing 2x; sem suporte, cai para a configuração comum, evitando o custo fixo de 4x */
private class MsaaChooser : GLSurfaceView.EGLConfigChooser {
    override fun chooseConfig(egl: EGL10, display: EGLDisplay): EGLConfig {
        for (samples in intArrayOf(2, 0)) {
            val a = ArrayList<Int>()
            a.addAll(listOf(EGL10.EGL_RED_SIZE, 8, EGL10.EGL_GREEN_SIZE, 8, EGL10.EGL_BLUE_SIZE, 8, EGL10.EGL_ALPHA_SIZE, 8, EGL10.EGL_DEPTH_SIZE, 24, EGL10.EGL_RENDERABLE_TYPE, 4))
            if (samples > 0) a.addAll(listOf(EGL10.EGL_SAMPLE_BUFFERS, 1, EGL10.EGL_SAMPLES, samples))
            a.add(EGL10.EGL_NONE)
            val attrs = a.toIntArray(); val n = IntArray(1)
            if (!egl.eglChooseConfig(display, attrs, null, 0, n) || n[0] <= 0) continue
            val cfgs = arrayOfNulls<EGLConfig>(n[0])
            if (egl.eglChooseConfig(display, attrs, cfgs, n[0], n) && cfgs[0] != null) return cfgs[0]!!
        }
        throw IllegalStateException("sem configuração EGL")
    }
}

class MainActivity : AppCompatActivity() {
    private lateinit var glView: GLSurfaceView
    private lateinit var renderer: Renderer
    private lateinit var hudView: HudView
    private lateinit var edView: EdView
    private val input = Input()
    private val hud = HudState()
    private val audio = Audio()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        glView = GLSurfaceView(this)
        glView.setEGLContextClientVersion(3)
        glView.setEGLConfigChooser(MsaaChooser())
        glView.preserveEGLContextOnPause = true
        renderer = Renderer(this, input, hud, audio)
        renderer.onResize = { tw, th -> runOnUiThread { glView.holder.setFixedSize(tw, th) } }
        glView.holder.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(h: SurfaceHolder) {}
            override fun surfaceDestroyed(h: SurfaceHolder) {}
            // em telas de 90/120 Hz, trava em 60: um 60 firme é mais liso que uma taxa que oscila
            override fun surfaceChanged(h: SurfaceHolder, f: Int, w: Int, hh: Int) {
                if (Build.VERSION.SDK_INT >= 30) try { h.surface.setFrameRate(60f, Surface.FRAME_RATE_COMPATIBILITY_DEFAULT) } catch (_: Throwable) {}
            }
        })
        glView.setRenderer(renderer)
        glView.renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
        hudView = HudView(this, input, hud) { a -> menu(a) }
        val root = FrameLayout(this)
        root.addView(glView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        root.addView(hudView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        root.addView(SalaHud(this, { if (hud.paused) null else renderer.sala }, hudView), FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        edView = EdView(this, input, hud)
        root.addView(edView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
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
        if (::glView.isInitialized) {
            glView.renderMode = if (p) GLSurfaceView.RENDERMODE_WHEN_DIRTY else GLSurfaceView.RENDERMODE_CONTINUOUSLY
            if (p) glView.requestRender()
        }
    }

    private fun menu(a: String) {
        when (a) {
            "pause" -> setPaused(true)
            "resume" -> setPaused(false)
            "restart" -> { renderer.action("restart"); setPaused(false) }
            "dance" -> { renderer.action("dance"); setPaused(false) }
            "custom" -> { renderer.action("custom"); setPaused(false) }
            "editor" -> { renderer.action("editor"); setPaused(false) }
            "skin" -> renderer.action("skin")
            "perf" -> hud.showPerf = !hud.showPerf
            "glass" -> hud.skipGlassAlphaForTest = !hud.skipGlassAlphaForTest
            "update" -> Updater.checkManual(this) { msg -> Toast.makeText(this, msg, Toast.LENGTH_SHORT).show() }
            "fight", "train", "train2", "viewer", "parkour", "neon", "sala", "ilha_casa" -> { renderer.action(a); setPaused(false) }
            else -> if (a.startsWith("v:")) renderer.action(a)
        }
        if (hud.paused && a != "pause") glView.requestRender()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) { super.onWindowFocusChanged(hasFocus); if (hasFocus) immersive() }
    override fun onPause() { super.onPause(); glView.onPause(); if (!hud.loading) setPaused(true); audio.paused = true }
    override fun onResume() {
        super.onResume(); glView.onResume(); glView.requestRender(); if (!hud.paused) audio.paused = false
        if (LevelStore.playNow) { LevelStore.playNow = false; renderer.action("custom"); setPaused(false) }
    }
    override fun onDestroy() { audio.stop(); super.onDestroy() }
    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (hud.editing && !hud.paused) hud.edCmds.add("back")
        else if (hud.paused) setPaused(false) else setPaused(true)
    }
}
