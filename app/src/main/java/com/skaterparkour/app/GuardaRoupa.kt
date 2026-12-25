package com.skaterparkour.app

import android.content.Context
import android.graphics.*
import android.view.MotionEvent
import android.view.View
import kotlin.math.min

/** Tela de personalização: o personagem 3D aparece à esquerda (desenhado pelo Renderer) e as peças à direita. */
class GuardaRoupa(c: Context, private val renderer: Renderer, private val fechar: () -> Unit) : View(c) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private val fonte = try { Typeface.createFromAsset(c.assets, "fonts/lora.ttf") } catch (_: Throwable) { Typeface.SERIF }
    private val botoes = ArrayList<Pair<RectF, () -> Unit>>()
    private var k = 1f
    private var apertado: RectF? = null
    private var girando = false
    private var ultimoX = 0f

    private fun texto(c: Canvas, s: String, x: Float, y: Float, tam: Float, cor: Int, alinhar: Paint.Align = Paint.Align.CENTER) {
        p.typeface = fonte; p.isFakeBoldText = true; p.textAlign = alinhar; p.textSize = tam
        p.style = Paint.Style.FILL; p.color = cor; c.drawText(s, x, y, p)
    }

    private fun botao(c: Canvas, r: RectF, rotulo: String, acao: () -> Unit) {
        p.style = Paint.Style.FILL; p.color = 0xff7a4726.toInt(); c.drawRoundRect(r, 9f, 9f, p)
        p.style = Paint.Style.STROKE; p.strokeWidth = 1.5f; p.color = 0xffdba86c.toInt(); c.drawRoundRect(r, 9f, 9f, p)
        texto(c, rotulo, r.centerX(), r.centerY() + 5f, 14f, 0xffffeece.toInt())
        botoes.add(r to acao)
    }

    override fun onDraw(c: Canvas) {
        if (width == 0 || height == 0) return
        k = min(width / 844f, height / 390f)
        val largura = width / k
        botoes.clear()
        c.save(); c.scale(k, k); c.translate(0f, (height / k - 390f) / 2f)
        val x0 = largura - 396f; val x1 = largura - 16f
        p.style = Paint.Style.FILL; p.color = 0xe62a1826.toInt()
        c.drawRoundRect(RectF(x0, 10f, x1, 380f), 16f, 16f, p)
        texto(c, "Personagem", (x0 + x1) / 2f, 42f, 24f, 0xffffbed6.toInt())
        val look = renderer.look
        for (i in 0 until Pecas.TOTAL) {
            val y = 56f + i * 47f
            texto(c, Pecas.PARTES[i], x0 + 16f, y + 26f, 15f, 0xffffeece.toInt(), Paint.Align.LEFT)
            val n = Pecas.OPCOES[i].size
            botao(c, RectF(x0 + 92f, y, x0 + 134f, y + 40f), "‹") { trocar(i, (look[i] + n - 1) % n) }
            texto(c, Pecas.OPCOES[i][look[i]], (x0 + 134f + x1 - 58f) / 2f, y + 25f, 14f, -1)
            botao(c, RectF(x1 - 58f, y, x1 - 16f, y + 40f), "›") { trocar(i, (look[i] + 1) % n) }
        }
        val meio = (x0 + x1) / 2f
        botao(c, RectF(x0 + 16f, 294f, meio - 4f, 330f), "Tudo da Clássica") { renderer.vestir(IntArray(Pecas.TOTAL)) }
        botao(c, RectF(meio + 4f, 294f, x1 - 16f, 330f), "Tudo da Rebel") { renderer.vestir(IntArray(Pecas.TOTAL) { 1 }) }
        botao(c, RectF(x0 + 16f, 336f, meio - 4f, 372f), if (renderer.provaZoom) "Corpo inteiro" else "Ver o rosto") { renderer.provaZoom = !renderer.provaZoom }
        botao(c, RectF(meio + 4f, 336f, x1 - 16f, 372f), "Pronto") { fechar() }
        texto(c, "arraste o personagem para girar", x0 / 2f, 374f, 13f, 0xccffffff.toInt())
        c.restore()
    }

    private fun trocar(parte: Int, opcao: Int) {
        val novo = renderer.look.clone(); novo[parte] = opcao; renderer.vestir(novo)
    }

    override fun onTouchEvent(e: MotionEvent): Boolean {
        val x = e.x / k; val y = e.y / k - (height / k - 390f) / 2f
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                apertado = botoes.firstOrNull { it.first.contains(x, y) }?.first
                girando = apertado == null && x < width / k - 396f
                ultimoX = e.x
            }
            MotionEvent.ACTION_MOVE -> if (girando) { renderer.provaGiro += (e.x - ultimoX) / width * 7f; ultimoX = e.x }
            MotionEvent.ACTION_UP -> {
                val a = apertado; apertado = null; girando = false
                if (a != null && a.contains(x, y)) { botoes.firstOrNull { it.first === a }?.second?.invoke(); invalidate() }
            }
            MotionEvent.ACTION_CANCEL -> { apertado = null; girando = false }
        }
        return true
    }
}
