package com.skaterparkour.app

import android.content.Context
import android.graphics.*
import android.view.MotionEvent
import android.view.View
import android.widget.Toast
import kotlin.math.*
import kotlin.random.Random

/** Menu inicial "Home Together": placas de madeira desenhadas em um espaço de 844 x 390. */
class HomeMenu(c: Context, private val hud: HudState, private val acao: (String) -> Unit) : View(c) {
    private class Placa(val id: String, val r: RectF) { var img: Bitmap? = null }
    private val placas = listOf(
        Placa("titulo", RectF(34f, 26f, 318f, 138f)),
        Placa("entrar", RectF(46f, 164f, 306f, 224f)),
        Placa("jogos", RectF(46f, 240f, 170f, 296f)),
        Placa("skin", RectF(182f, 240f, 306f, 296f)),
        Placa("amor", RectF(46f, 312f, 306f, 362f)),
        Placa("ajustes", RectF(744f, 18f, 826f, 60f)))
    private val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val fonte = try { Typeface.createFromAsset(c.assets, "fonts/lora.ttf") } catch (_: Throwable) { Typeface.create(Typeface.SERIF, Typeface.BOLD_ITALIC) }
    private var k = 1f
    private var apertada: Placa? = null
    private val folga = 22f
    private val inicio = System.nanoTime()

    private fun texto(c: Canvas, s: String, x: Float, y: Float, tam: Float, cor: Int) {
        p.shader = null; p.typeface = fonte; p.isFakeBoldText = true; p.textAlign = Paint.Align.CENTER; p.textSize = tam
        p.style = Paint.Style.STROKE; p.strokeWidth = tam * 0.14f; p.color = 0xff3a1c0c.toInt(); c.drawText(s, x, y + 2f, p)
        p.style = Paint.Style.FILL; c.drawText(s, x, y + 2f, p); p.color = cor; c.drawText(s, x, y, p)
    }

    private fun flor(c: Canvas, x: Float, y: Float, r: Float, cor: Int) {
        p.color = cor
        for (i in 0..4) c.drawCircle(x + cos(i * 1.2566f) * r * 0.6f, y + sin(i * 1.2566f) * r * 0.6f, r * 0.52f, p)
        p.color = 0xffffd65a.toInt(); c.drawCircle(x, y, r * 0.32f, p)
    }

    private fun ramo(c: Canvas, x0: Float, y0: Float, dir: Float, n: Int, rs: Random) {
        for (i in 0 until n) {
            val x = x0 + dir * i * 9f; val y = y0 + sin(i * 0.9f) * 4f + i * i * 0.25f
            for (s in intArrayOf(-1, 1)) {
                c.save(); c.translate(x, y); c.rotate(s * 55f + (if (dir > 0) 0f else 180f) + rs.nextInt(-15, 15))
                p.color = intArrayOf(0xff5c8c42.toInt(), 0xff76a64e.toInt(), 0xff4a763a.toInt())[rs.nextInt(3)]
                val f = Path().apply { moveTo(0f, 0f); quadTo(6f, -5f, 13f, 0f); quadTo(6f, 5f, 0f, 0f) }
                c.drawPath(f, p); c.restore()
            }
            if (i % 2 == 0) flor(c, x, y, 4.5f + rs.nextFloat() * 2f, intArrayOf(0xffffa8cc.toInt(), 0xffffcde2.toInt(), 0xffccb0fa.toInt())[rs.nextInt(3)])
        }
    }

    private fun desenharPlaca(pl: Placa, semente: Int): Bitmap {
        val w = pl.r.width(); val h = pl.r.height(); val rs = Random(semente)
        val b = Bitmap.createBitmap(((w + folga * 2) * k).toInt(), ((h + folga * 2) * k).toInt(), Bitmap.Config.ARGB_8888)
        val c = Canvas(b); c.scale(k, k); c.translate(folga, folga)
        fun j() = rs.nextFloat() * 3f
        val forma = Path().apply {
            moveTo(j(), j())
            for (i in 1..6) lineTo(w * i / 6f, j())
            lineTo(w - j() * 2f, h / 2f)
            for (i in 6 downTo 0) lineTo(w * i / 6f, h - j())
            lineTo(j() * 2f, h / 2f); close()
        }
        p.style = Paint.Style.FILL; p.shader = null
        p.color = 0x99100618.toInt(); p.maskFilter = BlurMaskFilter(7f * k, BlurMaskFilter.Blur.NORMAL)
        c.save(); c.translate(3f, 9f); c.drawPath(forma, p); c.restore(); p.maskFilter = null
        p.color = 0xff4a2814.toInt()
        for (i in 5 downTo 1) { c.save(); c.translate(0f, i.toFloat()); c.drawPath(forma, p); c.restore() }
        val escura = pl.id == "amor"
        c.save(); c.clipPath(forma)
        p.color = -1
        p.shader = LinearGradient(0f, 0f, 0f, h, if (escura) 0xff94594c.toInt() else 0xffbf814a.toInt(), if (escura) 0xff5c3230.toInt() else 0xff7a4726.toInt(), Shader.TileMode.CLAMP)
        c.drawRect(0f, 0f, w, h, p); p.shader = null
        // veios e nós
        p.style = Paint.Style.STROKE
        val noX = w * (0.2f + rs.nextFloat() * 0.6f); val noY = h * (0.25f + rs.nextFloat() * 0.5f)
        var y = 2f
        while (y < h) {
            val veio = Path(); val fase = rs.nextFloat() * 6f; var x = 0f
            while (x <= w + 6f) {
                val d = exp(-((x - noX) / 18f).pow(2))
                val yy = y + sin(x / 33f + fase) * 1.6f + (if (y > noY) 6f else -6f) * d * exp(-((y - noY) / 12f).pow(2))
                if (x == 0f) veio.moveTo(x, yy) else veio.lineTo(x, yy); x += 6f
            }
            p.strokeWidth = 0.5f + rs.nextFloat() * 1.3f
            p.color = if (rs.nextInt(3) == 0) 0x40ffd9a0 else 0x503a1a08
            c.drawPath(veio, p); y += 2.5f + rs.nextFloat() * 3f
        }
        p.color = 0x80381c0a.toInt()
        for (i in 1..3) c.drawOval(noX - i * 3.5f, noY - i * 1.6f, noX + i * 3.5f, noY + i * 1.6f, p)
        c.restore()
        p.strokeWidth = 1.4f; p.color = 0x66ffe0b0; c.drawPath(forma, p)
        p.strokeWidth = 2f; p.color = 0xff5a321a.toInt(); c.drawRoundRect(7f, 7f, w - 7f, h - 7f, 7f, 7f, p)
        p.strokeWidth = 0.8f; p.color = 0xffdba86c.toInt(); c.drawRoundRect(8.5f, 8.5f, w - 5.5f, h - 5.5f, 7f, 7f, p)
        p.style = Paint.Style.FILL
        for ((x, yy) in listOf(13f to 13f, w - 13f to 13f, 13f to h - 13f, w - 13f to h - 13f)) {
            p.color = 0xff321e12.toInt(); c.drawCircle(x, yy + 1.2f, 4f, p)
            p.color = 0xffc09048.toInt(); c.drawCircle(x, yy, 3.6f, p)
            p.color = 0xffffe8a8.toInt(); c.drawCircle(x - 1.2f, yy - 1.2f, 1.3f, p)
        }
        val creme = 0xffffeece.toInt(); val cx = w / 2f
        when (pl.id) {
            "titulo" -> { texto(c, "Home", cx - 36f, 52f, 46f, creme); texto(c, "Together", cx + 16f, 94f, 46f, 0xffffbed6.toInt()) }
            "entrar" -> texto(c, "Entrar em casa", cx, h / 2 + 9f, 27f, creme)
            "jogos" -> texto(c, "Minigames", cx, h / 2 + 6f, 19f, creme)
            "skin" -> texto(c, "Personagem", cx, h / 2 + 6f, 19f, creme)
            "amor" -> { texto(c, "Chamar meu amor", cx, h / 2, 19f, creme); texto(c, "em breve", cx, h / 2 + 16f, 11f, 0xffffd6e8.toInt()) }
            else -> texto(c, "Ajustes", cx, h / 2 + 5f, 16f, creme)
        }
        if (pl.id == "titulo" || pl.id == "entrar") { ramo(c, -4f, 2f, 1f, 6, rs); ramo(c, w + 4f, h - 5f, -1f, 5, rs) }
        return b
    }

    override fun onSizeChanged(w: Int, h: Int, ow: Int, oh: Int) {
        if (w == 0 || h == 0) return
        k = min(w / 844f, h / 390f)
        placas.forEachIndexed { i, pl -> pl.img = desenharPlaca(pl, 11 + i) }
    }

    /** as placas da direita acompanham a borda da tela */
    private fun dx(pl: Placa) = if (pl.id == "ajustes") width / k - 844f else 0f

    override fun onDraw(c: Canvas) {
        val w = width.toFloat(); val h = height.toFloat()
        val seg = (System.nanoTime() - inicio) / 1e9f
        p.shader = null; p.style = Paint.Style.FILL
        if (hud.loading) {
            c.drawColor(0xff1d1640.toInt()); c.save(); c.scale(k, k)
            texto(c, "Home Together", w / k / 2, h / k / 2, 40f, 0xffffbed6.toInt())
            texto(c, hud.loadMsg, w / k / 2, h / k / 2 + 36f, 14f, -1); c.restore()
        } else if (Abertura.fase == 1) {
            c.save(); c.scale(k, k)
            // cordas que penduram o título
            p.style = Paint.Style.STROKE; p.strokeWidth = 4f; p.color = 0xffc49c62.toInt()
            c.drawLine(80f, 0f, 80f, 30f, p); c.drawLine(272f, 0f, 272f, 30f, p); p.style = Paint.Style.FILL
            for (pl in placas) {
                val img = pl.img ?: continue
                val s = if (pl === apertada) 0.96f else 1f
                c.save(); c.translate(pl.r.centerX() + dx(pl), pl.r.centerY() + if (pl === apertada) 4f else 0f); c.scale(s / k, s / k)
                p.color = -1; c.drawBitmap(img, -img.width / 2f, -img.height / 2f, p); c.restore()
            }
            c.restore()
        }
        if (!hud.loading) {
            // pétalas caindo
            p.style = Paint.Style.FILL
            for (i in 0 until 26) {
                val x = (i * 353 + seg * (30 + i % 5 * 7)) % 880f - 20f
                val y = (i * 197 + seg * (35 + i % 7 * 5)) % 420f - 15f
                c.save(); c.translate(x * w / 844f, y * h / 390f); c.rotate(seg * 90f + i * 47f)
                p.color = if (i % 3 == 0) 0xd0d4beff.toInt() else 0xd0ffbeda.toInt()
                c.drawOval(-5f * k, -2.5f * k, 5f * k, 2.5f * k, p); c.restore()
                if (Abertura.fase != 1) break
            }
            if (Abertura.flash > 0f) c.drawColor(Color.argb((Abertura.flash * 255).toInt(), 255, 240, 205))
            if (Abertura.fase == 0) { visibility = GONE; acao("entrou") }
        }
        if (visibility == VISIBLE) postInvalidateOnAnimation()
    }

    override fun onTouchEvent(e: MotionEvent): Boolean {
        if (hud.loading || Abertura.fase != 1) return true
        val x = e.x / k; val y = e.y / k
        val alvo = placas.firstOrNull { it.id != "titulo" && it.r.contains(x - dx(it), y) }
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> apertada = alvo
            MotionEvent.ACTION_CANCEL -> apertada = null
            MotionEvent.ACTION_UP -> {
                val a = apertada; apertada = null
                if (a != null && a === alvo) when (a.id) {
                    "entrar" -> { acao("resume"); Abertura.entrar() }
                    "jogos" -> aviso("Os minigames ficam na casa: entre e chegue perto deles")
                    "skin" -> { acao("skin"); aviso("Visual trocado") }
                    "amor" -> aviso("Jogar juntos chega em breve")
                    "ajustes" -> acao("ajustes")
                }
            }
        }
        return true
    }

    private fun aviso(s: String) = Toast.makeText(context, s, Toast.LENGTH_SHORT).show()
}
