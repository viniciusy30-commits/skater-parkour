package com.skaterparkour.app

import android.opengl.GLSurfaceView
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

class MainActivity : AppCompatActivity() {
    private lateinit var glView: GLSurfaceView
    private lateinit var renderer: Renderer
    private lateinit var hudView: HudView
    private lateinit var edView: EdView
    private lateinit var home: HomeMenu
    private lateinit var salaHud: View
    private lateinit var guarda: GuardaRoupa
    private var antesDoGuarda: List<Pair<View, Int>> = emptyList()
    private val input = Input()
    private val hud = HudState()
    private val audio = Audio()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        Config.carregar(this)
        glView = GLSurfaceView(this)
        glView.setEGLContextClientVersion(3)
        glView.setEGLConfigChooser(8, 8, 8, 8, 24, 0)   // sem MSAA (serrilhado, mas bem mais leve)
        glView.preserveEGLContextOnPause = true
        renderer = Renderer(this, input, hud, audio)
        glView.holder.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(h: SurfaceHolder) {}
            override fun surfaceDestroyed(h: SurfaceHolder) {}
            // avisa a tela do FPS escolhido: um valor firme é mais liso que uma taxa que oscila
            override fun surfaceChanged(h: SurfaceHolder, f: Int, w: Int, hh: Int) {
                if (Build.VERSION.SDK_INT >= 30) try { h.surface.setFrameRate(Config.fps.toFloat(), Surface.FRAME_RATE_COMPATIBILITY_DEFAULT) } catch (_: Throwable) {}
            }
        })
        glView.setRenderer(renderer)
        // a resolução do 3D depende do nível de gráficos; botões e textos continuam na resolução cheia
        glView.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> aplicarResolucao() }
        glView.renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
        hudView = HudView(this, input, hud) { a -> menu(a) }
        val root = FrameLayout(this)
        root.addView(glView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        root.addView(hudView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        salaHud = SalaHud(this, { if (hud.paused) null else renderer.sala }, hudView)
        root.addView(salaHud, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        edView = EdView(this, input, hud)
        root.addView(edView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        home = HomeMenu(this, hud) { a -> menu(a) }
        root.addView(home, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        guarda = GuardaRoupa(this, renderer) { fecharGuarda() }
        guarda.visibility = View.GONE
        root.addView(guarda, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        mostrarInicio()
        setContentView(root)
        hud.title = "Home Together v" + Updater.installedVersion(this)
        immersive()
        Updater.autoCheck(this)
    }

    private fun immersive() {
        val c = WindowInsetsControllerCompat(window, window.decorView)
        c.hide(WindowInsetsCompat.Type.systemBars())
        c.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
    }

    private fun aplicarResolucao() {
        val lw = glView.width; val lh = glView.height; val menor = minOf(lw, lh)
        if (menor <= 0) return
        val e = if (Config.linhas == 0) 1f else minOf(1f, Config.linhas.toFloat() / menor)
        val f = if (Diag.desligado(Diag.RESOLUCAO)) e * .5f else e
        renderer.escalaImagem = (f * 100f + .5f).toInt()
        if (f < 1f) glView.holder.setFixedSize((lw * f + .5f).toInt(), (lh * f + .5f).toInt())
        else glView.holder.setSizeFromLayout()
    }

    private fun setPaused(p: Boolean) {
        hud.paused = p; renderer.paused = p; audio.paused = p
        if (::glView.isInitialized) {
            glView.renderMode = if (p) GLSurfaceView.RENDERMODE_WHEN_DIRTY else GLSurfaceView.RENDERMODE_CONTINUOUSLY
            if (p) glView.requestRender()
        }
    }

    private fun mostrarInicio() {
        Abertura.menu(); hudView.visibility = View.INVISIBLE; salaHud.visibility = View.INVISIBLE
        home.visibility = View.VISIBLE; home.invalidate()
    }

    private fun abrirGuarda() {
        if (hud.loading || guarda.visibility == View.VISIBLE) return
        antesDoGuarda = listOf(hudView, salaHud, edView, home).map { it to it.visibility }
        antesDoGuarda.forEach { it.first.visibility = View.INVISIBLE }
        renderer.provaGiro = 0f; renderer.provaZoom = false; renderer.provador = true
        guarda.visibility = View.VISIBLE; guarda.invalidate()
        glView.renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
    }

    private fun fecharGuarda() {
        renderer.provador = false; guarda.visibility = View.GONE
        antesDoGuarda.forEach { it.first.visibility = it.second; it.first.invalidate() }
        setPaused(hud.paused)
    }

    private fun sairDoInicio() { hudView.visibility = View.VISIBLE; salaHud.visibility = View.VISIBLE }

    private fun menu(a: String) {
        when (a) {
            "entrou" -> sairDoInicio()
            "ajustes" -> { Abertura.fase = 0; home.visibility = View.GONE; sairDoInicio(); setPaused(true) }
            "inicio" -> { setPaused(false); renderer.action("sala"); mostrarInicio() }
            "pause" -> setPaused(true)
            "resume" -> setPaused(false)
            "restart" -> { renderer.action("restart"); setPaused(false) }
            "dance" -> { renderer.action("dance"); setPaused(false) }
            "custom" -> { renderer.action("custom"); setPaused(false) }
            "editor" -> { renderer.action("editor"); setPaused(false) }
            "skin" -> abrirGuarda()
            "perf" -> hud.showPerf = !hud.showPerf
            "diag" -> {
                Diag.aoMudarResolucao = { glView.post { aplicarResolucao() } }
                hud.showPerf = true; Diag.iniciar(); setPaused(false)
            }
            "fps30", "fps45", "fps60" -> {
                Config.mudarFps(this, a.removePrefix("fps").toInt())
                if (Build.VERSION.SDK_INT >= 30) try { glView.holder.surface.setFrameRate(Config.fps.toFloat(), Surface.FRAME_RATE_COMPATIBILITY_DEFAULT) } catch (_: Throwable) {}
                hudView.invalidate()
            }
            "graf0", "graf1", "graf2" -> { Config.mudarGraficos(this, a.removePrefix("graf").toInt()); aplicarResolucao(); hudView.invalidate() }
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
        super.onResume(); glView.onResume(); glView.requestRender(); if (home.visibility == View.VISIBLE) setPaused(false); if (!hud.paused) audio.paused = false
        if (guarda.visibility == View.VISIBLE) glView.renderMode = GLSurfaceView.RENDERMODE_CONTINUOUSLY
        if (LevelStore.playNow) { LevelStore.playNow = false; renderer.action("custom"); setPaused(false) }
    }
    override fun onDestroy() { audio.stop(); super.onDestroy() }
    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (guarda.visibility == View.VISIBLE) fecharGuarda()
        else if (home.visibility == View.VISIBLE) moveTaskToBack(true)
        else if (hud.editing && !hud.paused) hud.edCmds.add("back")
        else if (!hud.paused && renderer.sala?.torre?.dentro == true) renderer.sala?.let { s -> s.cmds.add { s.torre.sair() } }
        else if (!hud.paused && renderer.sala?.noTelescopio == true) renderer.sala?.let { s -> s.cmds.add { s.sairTelescopio() } }
        else if (hud.paused) setPaused(false) else setPaused(true)
    }
}
