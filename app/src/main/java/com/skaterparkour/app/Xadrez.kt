package com.skaterparkour.app

import android.app.Activity
import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.os.Bundle
import android.view.MotionEvent
import android.view.View
import kotlin.math.*

class XadrezActivity : Activity() {
    override fun onCreate(s: Bundle?) { super.onCreate(s); setContentView(XadrezView(this) { finish() }) }
    override fun onResume() { super.onResume(); telaCheia(this) }
    override fun onWindowFocusChanged(f: Boolean) { super.onWindowFocusChanged(f); if (f) telaCheia(this) }
}

class XadrezView(c: Context, private val sair: () -> Unit) : View(c) {
    private val g = Partida.g
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private var sel = -1
    private var pensando = false
    private var lado = 0f; private var x0 = 0f; private var y0 = 0f

    init { pcJoga() }

    private fun pcJoga() {
        if (!Partida.contraPc || g.lado != -1 || pensando || g.estado() != 0) return
        pensando = true
        val copia = g.copiar()
        Thread {
            val m = XadrezIA(copia).pensar(5, 1500)
            post { pensando = false; if (m >= 0) g.fazer(m); invalidate() }
        }.start()
    }

    override fun onTouchEvent(e: MotionEvent): Boolean {
        if (e.actionMasked != MotionEvent.ACTION_DOWN) return true
        val bx = x0 + lado * 8 + lado * 0.3f
        if (e.x > bx) {
            val i = ((e.y - height * 0.32f) / (height * 0.16f)).toInt()
            if (e.y < height * 0.32f) return true
            if (i == 3) sair()
            if (pensando) return true
            when (i) {
                0 -> g.reiniciar()
                1 -> { if (g.historico() > 0) g.desfazer(); if (Partida.contraPc && g.lado == -1 && g.historico() > 0) g.desfazer() }
                2 -> { Partida.contraPc = !Partida.contraPc; pcJoga() }
            }
            sel = -1
        } else if (!pensando && e.x >= x0 && e.y >= y0) {
            val col = ((e.x - x0) / lado).toInt(); val lin = ((e.y - y0) / lado).toInt()
            if (col in 0..7 && lin in 0..7) {
                val q = lin * 8 + col
                val m = g.legais().filter { XadrezMotor.de(it) == sel && XadrezMotor.para(it) == q }.maxByOrNull { XadrezMotor.promo(it) }
                if (m != null) { g.fazer(m); sel = -1; pcJoga() }
                else sel = if (g.b[q] * g.lado > 0) q else -1
            }
        }
        invalidate()
        return true
    }

    private fun peca(c: Canvas, t: Int, branca: Boolean, cx: Float, base: Float) {
        val e = lado / 100f
        val caminho = Path()
        val f = XadrezForma.perfil[t]; val n = f.size / 2
        for (i in 0 until n) { val x = cx - f[i * 2] * e; val y = base - f[i * 2 + 1] * e; if (i == 0) caminho.moveTo(x, y) else caminho.lineTo(x, y) }
        for (i in n - 1 downTo 0) caminho.lineTo(cx + f[i * 2] * e, base - f[i * 2 + 1] * e)
        caminho.close()
        val o = XadrezForma.circulos[t]
        for (i in o.indices step 3) caminho.addCircle(cx + o[i] * e, base - o[i + 1] * e, o[i + 2] * e, Path.Direction.CW)
        val r = XadrezForma.retangulos[t]
        for (i in r.indices step 4) caminho.addRect(cx + r[i] * e, base - r[i + 3] * e, cx + r[i + 2] * e, base - r[i + 1] * e, Path.Direction.CW)
        if (t == 2) {
            val h = XadrezForma.cavalo
            caminho.moveTo(cx + h[0] * e, base - h[1] * e)
            for (i in 2 until h.size step 2) caminho.lineTo(cx + h[i] * e, base - h[i + 1] * e)
            caminho.close()
        }
        p.style = Paint.Style.STROKE; p.strokeWidth = e * 5; p.color = if (branca) 0xFF3A2C55.toInt() else 0xFFE9DDB8.toInt()
        c.drawPath(caminho, p)
        p.style = Paint.Style.FILL; p.color = if (branca) 0xFFFFF8E8.toInt() else 0xFF2B2440.toInt()
        c.drawPath(caminho, p)
    }

    override fun onDraw(c: Canvas) {
        c.drawColor(0xFF15102E.toInt())
        lado = min(height * 0.94f / 8, width * 0.62f / 8)
        x0 = (width - lado * 8) * 0.22f; y0 = (height - lado * 8) / 2
        p.style = Paint.Style.FILL; p.color = 0xFFD9B46A.toInt()
        c.drawRect(x0 - 8, y0 - 8, x0 + lado * 8 + 8, y0 + lado * 8 + 8, p)
        val alvos = if (sel >= 0) g.legais().filter { XadrezMotor.de(it) == sel }.map { XadrezMotor.para(it) }.toSet() else emptySet()
        val ult = if (g.historico() > 0) g.lanceNoHistorico(g.historico() - 1) else -1
        for (q in 0 until 64) {
            val x = x0 + (q % 8) * lado; val y = y0 + (q / 8) * lado
            p.color = if ((q % 8 + q / 8) % 2 == 0) 0xFFF0E4CC.toInt() else 0xFF8467A8.toInt()
            c.drawRect(x, y, x + lado, y + lado, p)
            if (ult >= 0 && (q == XadrezMotor.de(ult) || q == XadrezMotor.para(ult))) { p.color = 0x66FFD54A; c.drawRect(x, y, x + lado, y + lado, p) }
            if (q == sel) { p.color = 0xAA4FD6FF.toInt(); c.drawRect(x, y, x + lado, y + lado, p) }
            val v = g.b[q]
            if (v != 0) peca(c, abs(v), v > 0, x + lado / 2, y + lado * 0.94f)
            if (q in alvos) { p.style = Paint.Style.FILL; p.color = 0x9922C58B.toInt(); c.drawCircle(x + lado / 2, y + lado / 2, lado * 0.17f, p) }
        }
        val meio = (x0 + lado * 8 + lado * 0.3f + width) / 2
        val vez = if (g.lado == 1) "brancas" else "pretas"
        val texto = when (g.estado()) {
            1 -> "Xeque-mate!"
            2 -> "Empate (afogamento)"
            3 -> "Empate (50 lances)"
            4 -> "Empate (sem material)"
            else -> if (pensando) "Pensando…" else if (g.emXeque()) "Xeque nas $vez!" else "Vez das $vez"
        }
        p.style = Paint.Style.FILL; p.textAlign = Paint.Align.CENTER; p.color = -1; p.textSize = height * 0.065f
        c.drawText(texto, meio, height * 0.18f, p)
        val botoes = arrayOf("Novo jogo", "Desfazer", if (Partida.contraPc) "Contra: computador" else "Contra: 2 jogadores", "Levantar")
        val meia = min(width * 0.15f, (width - x0 - lado * 8) * 0.42f)
        p.textSize = min(height * 0.05f, meia * 0.19f)
        for ((i, t) in botoes.withIndex()) {
            val y = height * (0.32f + 0.16f * i)
            p.color = 0xFF3B2D6B.toInt()
            c.drawRoundRect(meio - meia, y, meio + meia, y + height * 0.12f, 30f, 30f, p)
            p.color = -1
            c.drawText(t, meio, y + height * 0.078f, p)
        }
    }
}
