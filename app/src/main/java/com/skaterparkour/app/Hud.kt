package com.skaterparkour.app

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.*
import android.view.MotionEvent
import android.view.View
import java.util.concurrent.ConcurrentLinkedQueue
import kotlin.math.*

enum class Btn { SOCO, CHUTE, DEFESA, ESQUIVA, PULAR, AGACHAR, PAUSA, MIRA, ANTERIOR, PROXIMA, VOAR, ESTILO }

/** Estado de entrada compartilhado entre a interface (UI thread) e o jogo (GL thread). */
class Input {
    class Ev(val b: Btn, val down: Boolean, val t: Long)
    val events = ConcurrentLinkedQueue<Ev>()
    @Volatile var stickX = 0f; @Volatile var stickY = 0f   // -1..1 (y para cima = frente)
    @Volatile var camDX = 0f                                // arrasto acumulado da câmera (px)
    @Volatile var camDY = 0f
    val held = BooleanArray(Btn.values().size)
}

/** Dados que o jogo publica para o HUD desenhar (escritos no GL thread, lidos na UI). */
class HudState {
    @Volatile var hpP = 1f; @Volatile var hpE = 1f; @Volatile var groove = 0f; @Volatile var fever = false
    @Volatile var combo = 0; @Volatile var koP = 0; @Volatile var koE = 0
    @Volatile var judge = ""; @Volatile var judgeColor = Color.WHITE; @Volatile var judgeAt = 0L
    @Volatile var finisherReady = false; @Volatile var counterHint = false; @Volatile var lockOn = false
    @Volatile var beatPhase = 0f       // 0..1 dentro da batida
    @Volatile var incoming = -1f       // segundos até o golpe inimigo (−1 = nenhum)
    @Volatile var loading = true; @Volatile var loadMsg = "Carregando…"
    @Volatile var paused = false; @Volatile var title = ""; @Volatile var skinName = ""
    @Volatile var grade = ""
    @Volatile var showPerf = false; @Volatile var perf = ""; @Volatile var perf2 = ""
    @Volatile var skipGlassAlphaForTest = false
    @Volatile var viewer = false; @Volatile var training = false
    @Volatile var vCat = ""; @Volatile var vClip = ""; @Volatile var vInfo = ""; @Volatile var vSpeed = "1x"; @Volatile var vTime = ""
    @Volatile var flash = 0f; @Volatile var flashAt = 0L
    @Volatile var parkour = false; @Volatile var hint = ""; @Volatile var spot = ""
    @Volatile var swim = false; @Volatile var air = 1f; @Volatile var combat = false; @Volatile var voando = false
    @Volatile var wave = 1; @Volatile var left = 0; @Volatile var targetName = ""
    /** editor de mapas 3D: ligado, o que ele publica para a interface e a fila de comandos da interface para ele */
    @Volatile var editing = false; @Volatile var ed: EdSnap? = null
    val edCmds = ConcurrentLinkedQueue<String>()
    fun say(t: String, c: Int) { judge = t; judgeColor = c; judgeAt = System.currentTimeMillis() }
}

@SuppressLint("ViewConstructor")
class HudView(ctx: Context, val input: Input, val hud: HudState, val onMenu: (String) -> Unit) : View(ctx) {
    private val dp = resources.displayMetrics.density
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private val tp = Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD); textAlign = Paint.Align.CENTER }
    private class B(val b: Btn, var cx: Float = 0f, var cy: Float = 0f, var r: Float = 0f, val label: String, val col: Int)
    private val buttons = listOf(
        B(Btn.SOCO, label = "SOCO", col = 0xffff3df0.toInt()),
        B(Btn.CHUTE, label = "CHUTE", col = 0xff9d6bff.toInt()),
        B(Btn.DEFESA, label = "DEFESA", col = 0xff2de2ff.toInt()),
        B(Btn.ESQUIVA, label = "ESQUIVA", col = 0xff5cf2b0.toInt()),
        B(Btn.AGACHAR, label = "AGACHAR", col = 0xffb8b0d8.toInt()),
        B(Btn.PULAR, label = "PULAR", col = 0xffffd23d.toInt()),
        B(Btn.PAUSA, label = "II", col = 0xffffffff.toInt()),
        B(Btn.MIRA, label = "MIRA", col = 0xff2de2ff.toInt()),
        B(Btn.ANTERIOR, label = "◀", col = 0xff2de2ff.toInt()),
        B(Btn.PROXIMA, label = "▶", col = 0xff2de2ff.toInt()),
        B(Btn.VOAR, label = "VOAR", col = 0xff2de2ff.toInt()),
        B(Btn.ESTILO, label = "ESTILO", col = 0xffffd23d.toInt())
    )
    /** na pista de parkour só aparecem os botões de movimento */
    private var layoutKey = 0
    private fun key() = (if (hud.parkour) 1 else 0) + (if (hud.combat) 2 else 0) + (if (hud.voando) 4 else 0)
    private fun shown(b: Btn) = if (b == Btn.ESTILO) hud.voando else if (hud.parkour) (hud.voando && b == Btn.ESQUIVA) || b == Btn.PULAR || b == Btn.AGACHAR || b == Btn.ANTERIOR || b == Btn.PROXIMA || b == Btn.PAUSA || b == Btn.VOAR || (hud.combat && (b == Btn.SOCO || b == Btn.CHUTE || b == Btn.DEFESA || b == Btn.ESQUIVA || b == Btn.MIRA))
        else b != Btn.ANTERIOR && b != Btn.PROXIMA && b != Btn.VOAR
    private val ptrBtn = HashMap<Int, Btn>()
    private var stickId = -1; private var stickOX = 0f; private var stickOY = 0f; private var stickPX = 0f; private var stickPY = 0f
    private var camId = -1; private var camLX = 0f; private var camLY = 0f
    private val menuRects = ArrayList<Pair<RectF, String>>()

    init { isClickable = true }

    override fun onSizeChanged(w: Int, h: Int, ow: Int, oh: Int) = place(w, h)
    private fun place(w: Int, h: Int) {
        val u = min(w, h) / 100f
        val bx = w - 15 * u; val by = h - 17 * u
        fun set(b: Btn, x: Float, y: Float, r: Float) { buttons.first { it.b == b }.apply { cx = x; cy = y; this.r = r } }
        set(Btn.SOCO, bx, by, 10 * u)
        set(Btn.CHUTE, bx - 21 * u, by + 4 * u, 8.5f * u)
        set(Btn.DEFESA, bx - 4 * u, by - 21 * u, 8.5f * u)
        set(Btn.ESQUIVA, bx - 24 * u, by - 15 * u, 7.5f * u)
        set(Btn.AGACHAR, bx - 41 * u, by + 7 * u, 6f * u)
        set(Btn.PULAR, bx - 43 * u, by - 10 * u, 6.5f * u)
        set(Btn.PAUSA, w - 7 * u, 7 * u, 4.5f * u)
        set(Btn.MIRA, bx + 4 * u, by - 39 * u, 6.5f * u)
        set(Btn.ANTERIOR, w / 2f - 40 * u, 7 * u, 4.5f * u)
        set(Btn.PROXIMA, w / 2f + 40 * u, 7 * u, 4.5f * u)
        set(Btn.VOAR, bx - 1 * u, by - 26 * u, 8f * u)
        if (hud.parkour && !hud.combat) {
            set(Btn.PULAR, bx, by, 10.5f * u)
            set(Btn.AGACHAR, bx - 23 * u, by + 3 * u, 8.5f * u)
            set(Btn.VOAR, bx - 1 * u, by - 26 * u, 8.5f * u)
        }
        set(Btn.ESTILO, bx - 17 * u, by - 34 * u, 6f * u)
        if (hud.voando && !hud.combat) set(Btn.ESQUIVA, bx - 20 * u, by - 17 * u, 7.5f * u)
        layoutKey = key()
    }

    private fun hitBtn(x: Float, y: Float): Btn? = buttons.firstOrNull { shown(it.b) && hypot(x - it.cx, y - it.cy) < it.r * 1.15f }?.b

    @SuppressLint("ClickableViewAccessibility")
    override fun onTouchEvent(e: MotionEvent): Boolean {
        val i = e.actionIndex; val id = e.getPointerId(i); val x = e.getX(i); val y = e.getY(i)
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
                if (hud.paused) { menuRects.firstOrNull { it.first.contains(x, y) }?.let { onMenu(it.second) }; return true }
                if (Diag.ativo || Diag.pronto) { Diag.fechar(); return true }
                if (hud.viewer) {
                    val v = vRects.firstOrNull { it.first.contains(x, y) }
                    if (v != null) { onMenu(v.second); return true }
                    if (camId < 0) { camId = id; camLX = x; camLY = y }
                    return true
                }
                val b = hitBtn(x, y)
                if (b != null) {
                    if (b == Btn.PAUSA) { onMenu("pause"); return true }
                    ptrBtn[id] = b; input.held[b.ordinal] = true; input.events.add(Input.Ev(b, true, System.nanoTime()))
                } else if (x < width * 0.45f && stickId < 0) {
                    stickId = id; stickOX = x; stickOY = y; stickPX = x; stickPY = y
                } else if (camId < 0) { camId = id; camLX = x; camLY = y }
            }
            MotionEvent.ACTION_MOVE -> {
                for (k in 0 until e.pointerCount) {
                    val pid = e.getPointerId(k); val px = e.getX(k); val py = e.getY(k)
                    if (pid == stickId) {
                        val rad = min(width, height) * 0.13f
                        var dx = px - stickOX; var dy = py - stickOY; val l = hypot(dx, dy)
                        if (l > rad) { // a base acompanha o dedo
                            stickOX += dx * (1 - rad / l); stickOY += dy * (1 - rad / l); dx = px - stickOX; dy = py - stickOY
                        }
                        stickPX = px; stickPY = py
                        input.stickX = dx / rad; input.stickY = -dy / rad
                    } else if (pid == camId) {
                        input.camDX += px - camLX; input.camDY += py - camLY; camLX = px; camLY = py
                    }
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP, MotionEvent.ACTION_CANCEL -> {
                if (e.actionMasked == MotionEvent.ACTION_CANCEL) { ptrBtn.keys.toList().forEach { release(it) }; stickId = -1; camId = -1; input.stickX = 0f; input.stickY = 0f; return true }
                release(id)
                if (id == stickId) { stickId = -1; input.stickX = 0f; input.stickY = 0f }
                if (id == camId) camId = -1
            }
        }
        return true
    }
    private fun release(id: Int) { val b = ptrBtn.remove(id) ?: return; input.held[b.ordinal] = false; input.events.add(Input.Ev(b, false, System.nanoTime())) }

    private val tick = object : Runnable { override fun run() { invalidate(); postOnAnimation(this) } }
    override fun onAttachedToWindow() { super.onAttachedToWindow(); postOnAnimation(tick) }
    override fun onDetachedFromWindow() { removeCallbacks(tick); super.onDetachedFromWindow() }

    override fun onDraw(c: Canvas) {
        val w = width.toFloat(); val h = height.toFloat(); val u = min(w, h) / 100f
        if (hud.loading) {
            p.color = 0xff07050f.toInt(); c.drawRect(0f, 0f, w, h, p)
            tp.color = Color.WHITE; tp.textSize = 6 * u; c.drawText("HOME TOGETHER", w / 2, h / 2 - 4 * u, tp)
            tp.textSize = 3.2f * u; tp.color = 0xffb8b0d8.toInt(); c.drawText(hud.loadMsg, w / 2, h / 2 + 5 * u, tp)
            return
        }
        if (hud.editing && !hud.paused) return
        if (hud.showPerf && !hud.paused) {
            tp.textAlign = Paint.Align.LEFT; tp.textSize = 2.3f * u; tp.color = 0xff7dffb0.toInt()
            c.drawText(hud.perf, 4 * u, 13.5f * u, tp); c.drawText(hud.perf2, 4 * u, 16.5f * u, tp); tp.textAlign = Paint.Align.CENTER; tp.color = Color.WHITE
        }
        if (!hud.paused) Diag.desenhar(c, w, h, u, p, tp)
        if (hud.viewer) { drawViewer(c, w, h, u); if (hud.paused) drawMenu(c, w, h, u); return }
        // clarão de impacto
        val fa = hud.flash * (1f - (System.currentTimeMillis() - hud.flashAt) / 140f)
        if (fa > 0f) { p.color = Color.argb((fa * 255).toInt().coerceIn(0, 255), 255, 255, 255); c.drawRect(0f, 0f, w, h, p) }
        if (layoutKey != key()) place(width, height)
        if (hud.parkour && hud.swim && hud.air < 0.995f) {   // fôlego debaixo d'água
            val bw = w * 0.3f; val bx = (w - bw) / 2f; val by = 4.5f * u; val low = hud.air < 0.3f
            val col = if (low && (System.currentTimeMillis() / 220) % 2 == 0L) 0xffff4060.toInt() else if (low) 0xffff9a5a.toInt() else 0xff4fd8ff.toInt()
            bar(c, bx, by, bw, 2f * u, hud.air, col, false)
            tp.textAlign = Paint.Align.CENTER; tp.textSize = 2f * u; tp.color = 0xffd8f4ff.toInt(); c.drawText("AR", w / 2, by - 0.8f * u, tp); tp.color = Color.WHITE
        }
        if (!hud.parkour || hud.combat) {
        // barras de vida
        bar(c, 4 * u, 4 * u, w * 0.36f, 2.6f * u, hud.hpP, 0xffff3df0.toInt(), false)
        bar(c, w - 4 * u - w * 0.36f - 10 * u, 4 * u, w * 0.36f, 2.6f * u, hud.hpE, 0xff2de2ff.toInt(), true)
        tp.textSize = 2.6f * u; tp.color = Color.WHITE; tp.textAlign = Paint.Align.LEFT
        c.drawText("NEON DRIFT", 4 * u, 3.2f * u, tp); tp.textAlign = Paint.Align.RIGHT
        c.drawText(hud.targetName, w - 14 * u, 3.2f * u, tp); tp.textAlign = Paint.Align.CENTER
        tp.textSize = 4.2f * u; c.drawText(if (hud.training) "TREINO" else "ONDA ${hud.wave}", w / 2 - 5 * u, 6.5f * u, tp)
        tp.textSize = 2.4f * u; tp.color = 0xffb8b0d8.toInt(); c.drawText(if (hud.left == 1) "1 inimigo" else "${hud.left} inimigos", w / 2 - 5 * u, 9.6f * u, tp); tp.color = Color.WHITE
        // groove
        val gw = w * 0.36f
        p.color = 0x40ffffff; c.drawRoundRect(4 * u, 8.2f * u, 4 * u + gw, 9.6f * u, u, u, p)
        p.color = if (hud.fever) 0xffffd23d.toInt() else 0xffb070ff.toInt()
        c.drawRoundRect(4 * u, 8.2f * u, 4 * u + gw * hud.groove, 9.6f * u, u, u, p)
        tp.textAlign = Paint.Align.LEFT; tp.textSize = 2.2f * u; tp.color = if (hud.fever) 0xffffd23d.toInt() else 0xffd0c0ff.toInt()
        c.drawText(if (hud.fever) "FEVER!" else "GROOVE", 4 * u, 12.4f * u, tp); tp.textAlign = Paint.Align.CENTER
        if (hud.combo > 1) {
            tp.textSize = 9 * u; tp.color = Color.WHITE; tp.textAlign = Paint.Align.LEFT
            c.drawText("${hud.combo}", 4 * u, h * 0.42f, tp); tp.textSize = 2.6f * u; c.drawText("COMBO", 4 * u, h * 0.42f + 3.4f * u, tp); tp.textAlign = Paint.Align.CENTER
        }
        // mensagem
        val age = (System.currentTimeMillis() - hud.judgeAt) / 1000f
        if (age < 0.9f && hud.judge.isNotEmpty()) {
            val a = (1f - max(0f, age - 0.5f) / 0.4f).coerceIn(0f, 1f); val s = 1f + max(0f, 0.15f - age) * 2
            tp.textSize = 7 * u * s; tp.color = hud.judgeColor; tp.alpha = (a * 255).toInt()
            tp.setShadowLayer(3 * u, 0f, 0f, hud.judgeColor); c.drawText(hud.judge, w / 2, h * 0.24f, tp); tp.clearShadowLayer(); tp.alpha = 255
        }
        // pista de batidas
        val ty = h - 6 * u; val cx = w / 2
        p.style = Paint.Style.STROKE; p.strokeWidth = 0.5f * u; p.color = 0xccffffff.toInt(); c.drawCircle(cx, ty, 3 * u, p); p.style = Paint.Style.FILL
        for (k in 0..3) {
            val off = (k + 1 - hud.beatPhase) / 4f
            for (dir in intArrayOf(-1, 1)) { p.color = Color.argb((255 * (1.2f - off)).toInt().coerceIn(0, 255), 255, 255, 255); c.drawRoundRect(cx + dir * off * 22 * u - 0.4f * u, ty - 1.8f * u, cx + dir * off * 22 * u + 0.4f * u, ty + 1.8f * u, 0.4f * u, 0.4f * u, p) }
        }
        if (hud.incoming >= 0f && hud.incoming < 2.2f) {
            val off = hud.incoming / 2.2f; p.color = 0xffff3b5c.toInt()
            c.drawCircle(cx + off * 22 * u, ty, 1.6f * u, p)
        }
        } else {
            tp.textAlign = Paint.Align.CENTER
            tp.textSize = 3.6f * u; tp.color = Color.WHITE; c.drawText(hud.spot, w / 2, 8.3f * u, tp)
            if (hud.hint.isNotEmpty()) { tp.textSize = 2.5f * u; tp.color = 0xffd0c8f0.toInt(); c.drawText(hud.hint, w / 2, 15.5f * u, tp) }
        }
        // analógico
        if (stickId >= 0) {
            p.color = 0x30ffffff; c.drawCircle(stickOX, stickOY, min(w, h) * 0.13f, p)
            p.color = 0x90ffffff.toInt(); c.drawCircle(stickPX, stickPY, min(w, h) * 0.055f, p)
        } else { p.color = 0x18ffffff; c.drawCircle(18 * u, h - 20 * u, min(w, h) * 0.13f, p); tp.textSize = 2.4f * u; tp.color = 0x80ffffff.toInt(); c.drawText("mover", 18 * u, h - 19 * u, tp) }
        // botões
        for (b in buttons) {
            if (!shown(b.b)) continue
            val held = input.held[b.b.ordinal]
            var col = b.col; var label = b.label
            if (hud.voando) { if (b.b == Btn.PULAR) label = "SUBIR"; if (b.b == Btn.AGACHAR) label = "DESCER"; if (b.b == Btn.VOAR) label = "POUSAR" }
            if (b.b == Btn.SOCO && hud.finisherReady) { col = 0xffffd23d.toInt(); label = "FINALIZAR" }
            if (b.b == Btn.DEFESA && hud.counterHint) col = 0xffffffff.toInt()
            if (b.b == Btn.MIRA) { label = if (hud.lockOn) "TRAVADA" else "LIVRE"; if (!hud.lockOn) col = 0xff8a84a8.toInt() }
            p.color = Color.argb(if (held) 140 else 70, Color.red(col), Color.green(col), Color.blue(col)); c.drawCircle(b.cx, b.cy, b.r, p)
            p.style = Paint.Style.STROKE; p.strokeWidth = 0.45f * u; p.color = col; c.drawCircle(b.cx, b.cy, b.r, p); p.style = Paint.Style.FILL
            tp.textSize = (if (label.length > 6) 1.9f else 2.4f) * u; tp.color = Color.WHITE; c.drawText(label, b.cx, b.cy + 0.9f * u, tp)
        }
        if (hud.grade.isNotEmpty()) { tp.textSize = 4 * u; tp.color = 0xffffd23d.toInt(); c.drawText(hud.grade, w / 2, 16 * u, tp) }
        if (hud.paused) drawMenu(c, w, h, u)
    }

    private fun bar(c: Canvas, x: Float, y: Float, bw: Float, bh: Float, v: Float, col: Int, right: Boolean) {
        p.color = 0x40ffffff; c.drawRoundRect(x, y, x + bw, y + bh, bh / 2, bh / 2, p)
        p.color = col; val fw = bw * v.coerceIn(0f, 1f)
        if (right) c.drawRoundRect(x + bw - fw, y, x + bw, y + bh, bh / 2, bh / 2, p) else c.drawRoundRect(x, y, x + fw, y + bh, bh / 2, bh / 2, p)
    }

    private val vRects = ArrayList<Pair<RectF, String>>()
    private fun vBtn(c: Canvas, r: RectF, label: String, act: String, u: Float) {
        p.color = 0x902a1450.toInt(); c.drawRoundRect(r, 2 * u, 2 * u, p)
        p.style = Paint.Style.STROKE; p.strokeWidth = 0.4f * u; p.color = 0xff2de2ff.toInt(); c.drawRoundRect(r, 2 * u, 2 * u, p); p.style = Paint.Style.FILL
        tp.textSize = 3.4f * u; tp.color = Color.WHITE; c.drawText(label, r.centerX(), r.centerY() + 1.2f * u, tp)
        vRects.add(r to act)
    }
    private fun drawViewer(c: Canvas, w: Float, h: Float, u: Float) {
        vRects.clear()
        tp.textAlign = Paint.Align.CENTER
        tp.textSize = 3f * u; tp.color = 0xffb8b0d8.toInt(); c.drawText("VISUALIZADOR  •  arraste para girar a câmera", w / 2, 4.5f * u, tp)
        // categoria
        vBtn(c, RectF(w / 2 - 46 * u, 7 * u, w / 2 - 36 * u, 15 * u), "◀", "v:c-", u)
        vBtn(c, RectF(w / 2 + 36 * u, 7 * u, w / 2 + 46 * u, 15 * u), "▶", "v:c+", u)
        tp.textSize = 3.6f * u; tp.color = 0xffff3df0.toInt(); c.drawText(hud.vCat, w / 2, 12.4f * u, tp)
        // animação
        vBtn(c, RectF(w / 2 - 46 * u, h - 20 * u, w / 2 - 34 * u, h - 8 * u), "◀", "v:a-", u)
        vBtn(c, RectF(w / 2 + 34 * u, h - 20 * u, w / 2 + 46 * u, h - 8 * u), "▶", "v:a+", u)
        vBtn(c, RectF(w / 2 - 60 * u, h - 20 * u, w / 2 - 48 * u, h - 8 * u), "-10", "v:a-10", u)
        vBtn(c, RectF(w / 2 + 48 * u, h - 20 * u, w / 2 + 60 * u, h - 8 * u), "+10", "v:a+10", u)
        tp.textSize = 4f * u; tp.color = Color.WHITE; c.drawText(hud.vClip, w / 2, h - 14.5f * u, tp)
        tp.textSize = 2.8f * u; tp.color = 0xffb8b0d8.toInt(); c.drawText("${hud.vInfo}   ${hud.vTime}", w / 2, h - 9.5f * u, tp)
        vBtn(c, RectF(w - 26 * u, h - 20 * u, w - 4 * u, h - 8 * u), "Vel. ${hud.vSpeed}", "v:spd", u)
        vBtn(c, RectF(4 * u, h - 20 * u, 26 * u, h - 8 * u), "Sair", "v:exit", u)
        vBtn(c, RectF(w - 13 * u, 3 * u, w - 3 * u, 11 * u), "II", "pause", u)
    }

    private fun drawMenu(c: Canvas, w: Float, h: Float, u: Float) {
        p.color = 0xc0070510.toInt(); c.drawRect(0f, 0f, w, h, p)
        tp.textSize = 6 * u; tp.color = Color.WHITE; c.drawText("PAUSA", w / 2, h * 0.13f, tp)
        menuRects.clear()
        val items = listOf("Continuar" to "resume", "MINHA CASA" to "sala", "ILHA FLUTUANTE (NOVO)" to "ilha_casa", "PISTA DE PARKOUR" to "parkour", "NEON ROOFTOP DISTRICT" to "neon", "JOGAR MEU MAPA" to "custom", "EDITOR DE MAPAS" to "editor", "Luta em ondas" to "fight", "Treino: boneco parado" to "train", "Treino: boneco ataca" to "train2",
            "Visualizador de animações" to "viewer", "Dançar" to "dance", "Personagem" to "skin", "Reiniciar" to "restart", "Medidor de desempenho: ${if (hud.showPerf) "ligado" else "desligado"}" to "perf", "DIAGNÓSTICO DE FPS (35 s)" to "diag", "Verificar atualização" to "update", "Menu inicial" to "inicio")
            .filter { MOSTRAR_OUTROS_MAPAS || it.second !in MODOS_OCULTOS }
        val debugItems: List<Pair<String, String>> = if (hud.showPerf) listOf(
            "Vidro alpha (casa): ${if (hud.skipGlassAlphaForTest) "OFF" else "ON"}" to "glass"
        ) else emptyList()
        (items + debugItems).forEachIndexed { i, (label, act) ->
            val col = i % 2; val row = i / 2
            val r = RectF(w / 2 - 62 * u + col * 64 * u, h * 0.16f + row * 8.3f * u, w / 2 - 2 * u + col * 64 * u, h * 0.16f + row * 8.3f * u + 7.3f * u)
            p.color = 0x402a1450; c.drawRoundRect(r, 2 * u, 2 * u, p)
            p.style = Paint.Style.STROKE; p.strokeWidth = 0.4f * u; p.color = 0xffff3df0.toInt(); c.drawRoundRect(r, 2 * u, 2 * u, p); p.style = Paint.Style.FILL
            tp.textSize = 3.6f * u; tp.color = Color.WHITE; c.drawText(label, r.centerX(), r.centerY() + 1.2f * u, tp)
            menuRects.add(r to act)
        }
        // ajustes de desempenho: toque na opção; a escolhida fica acesa
        fun escolha(titulo: String, y: Float, opcoes: List<Triple<String, String, Boolean>>) {
            tp.textSize = 3.4f * u; tp.color = 0xffb8b0d8.toInt(); c.drawText(titulo, w / 2 - 50 * u, y + 5f * u, tp)
            opcoes.forEachIndexed { i, (rotulo, act, ligada) ->
                val x = w / 2 - 35 * u + i * 33 * u
                val r = RectF(x, y, x + 31 * u, y + 7.6f * u)
                p.color = if (ligada) 0xffff3df0.toInt() else 0x402a1450; c.drawRoundRect(r, 2 * u, 2 * u, p)
                p.style = Paint.Style.STROKE; p.strokeWidth = 0.4f * u; p.color = 0xffff3df0.toInt(); c.drawRoundRect(r, 2 * u, 2 * u, p); p.style = Paint.Style.FILL
                tp.textSize = 3.6f * u; tp.color = Color.WHITE; c.drawText(rotulo, r.centerX(), r.centerY() + 1.2f * u, tp)
                menuRects.add(r to act)
            }
        }
        val base = maxOf(h * 0.16f + ((items + debugItems).size + 1) / 2 * 8.3f * u + 2 * u, h * 0.63f)
        escolha("FPS", base, Config.OPCOES_FPS.map { Triple("$it", "fps$it", Config.fps == it) })
        escolha("Gráficos", base + 10 * u, Config.NOMES_GRAFICOS.mapIndexed { i, nome -> Triple(nome, "graf$i", Config.graficos == i) })
        if (hud.title.isNotEmpty()) { tp.textSize = 2.6f * u; tp.color = 0xffb8b0d8.toInt(); c.drawText(hud.title, w / 2, h - 4 * u, tp) }
    }
}
