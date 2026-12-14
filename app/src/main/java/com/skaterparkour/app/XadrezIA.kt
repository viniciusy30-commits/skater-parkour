package com.skaterparkour.app

import kotlin.math.abs
import kotlin.math.max

/** IA simples (negamax + poda alfa-beta + busca de capturas), roda numa cópia do motor. */
class XadrezIA(private val g: XadrezMotor) {
    private val valor = intArrayOf(0, 100, 320, 330, 500, 900, 0)
    private val buf = Array(64) { IntArray(256) }
    private val sco = Array(64) { IntArray(256) }
    private var nos = 0L
    private var limite = 0L
    private var abortou = false

    private fun avaliar(): Int {
        var s = 0
        val b = g.b
        for (i in 0 until 64) {
            val p = b[i]
            if (p == 0) continue
            val t = abs(p)
            val w = if (p > 0) 1 else -1
            val r = i shr 3
            val c = i and 7
            var v = valor[t]
            val cen = (7 - max(abs(c * 2 - 7), abs(r * 2 - 7))) / 2
            if (t == 1) {
                val adv = if (w == 1) (6 - r) else (r - 1)
                v += adv * 6 + (if (c in 2..5) cen * 3 else 0)
            } else if (t == 2 || t == 3) v += cen * 8
            else if (t == 5) v += cen * 2

            else if (t == 6) v += if (w == 1) (if (r == 7) 10 else -10) else (if (r == 0) 10 else -10)
            s += w * v
        }
        return if (g.lado == 1) s else -s
    }

    private fun pontuar(m: Int): Int {
        val t = XadrezMotor.para(m)
        val p = XadrezMotor.promo(m)
        val fl = XadrezMotor.flag(m)
        var s = 0
        val cap = abs(g.b[t])
        val mover = abs(g.b[XadrezMotor.de(m)])
        if (cap != 0) s += 10000 + valor[cap] * 10 - valor[mover]
        if (p != 0) s += 9000 + p
        if (fl == 2) s += 10000
        return s
    }

    private fun ordenar(a: IntArray, n: Int, ply: Int) {
        val sc = sco[ply]
        for (i in 0 until n) sc[i] = pontuar(a[i])
        for (i in 1 until n) {
            val m = a[i]
            val s = sc[i]
            var j = i - 1
            while (j >= 0 && sc[j] < s) { a[j + 1] = a[j]; sc[j + 1] = sc[j]; j-- }
            a[j + 1] = m
            sc[j + 1] = s
        }
    }


    private fun checaTempo() {
        nos++
        if ((nos and 1023L) == 0L && System.currentTimeMillis() > limite) abortou = true
    }

    private fun quiesc(alpha0: Int, beta: Int, ply: Int): Int {
        checaTempo()
        if (abortou) return 0
        var alpha = alpha0
        val e = avaliar()
        if (ply >= 40) return e
        if (e >= beta) return e
        if (e > alpha) alpha = e
        var best = e
        val a = buf[ply]
        val n = g.pseudo(a, true)
        ordenar(a, n, ply)
        val s = g.lado
        for (i in 0 until n) {
            val m = a[i]
            g.fazer(m)
            val k = g.casaDoRei(s)
            if (k >= 0 && !g.atacada(k, -s)) {
                val v = -quiesc(-beta, -alpha, ply + 1)
                g.desfazer()
                if (abortou) return 0
                if (v > best) {
                    best = v
                    if (v > alpha) { alpha = v; if (v >= beta) break }
                }
            } else g.desfazer()
        }

        return best
    }

    private fun busca(d0: Int, alpha0: Int, beta: Int, ply: Int): Int {
        checaTempo()
        if (abortou) return 0
        if (g.meio >= 100) return 0
        var d = d0
        var alpha = alpha0
        if (d <= 0) {
            if (ply < 30 && g.emXeque()) d = 1 else return quiesc(alpha, beta, ply)
        }
        val a = buf[ply]
        val n = g.pseudo(a, false)
        ordenar(a, n, ply)
        val s = g.lado
        var any = false
        var best = -1000000000
        for (i in 0 until n) {
            val m = a[i]
            g.fazer(m)
            val k = g.casaDoRei(s)
            if (k >= 0 && !g.atacada(k, -s)) {
                any = true
                val v = -busca(d - 1, -beta, -alpha, ply + 1)
                g.desfazer()
                if (abortou) return 0
                if (v > best) {
                    best = v
                    if (v > alpha) { alpha = v; if (v >= beta) break }
                }
            } else g.desfazer()

        }
        if (!any) return if (g.emXeque()) -30000 + ply else 0
        return best
    }

    /** Devolve o melhor lance (ou -1 se não há lances). */
    fun pensar(profMax: Int, ms: Long): Int {
        limite = System.currentTimeMillis() + ms
        abortou = false
        nos = 0L
        val root = g.legais()
        if (root.isEmpty()) return -1
        var melhor = root[0]
        // ordem inicial: capturas primeiro
        val lista = ArrayList<Int>()
        for (m in root) lista.add(m)
        lista.sortByDescending { pontuar(it) }
        for (d in 1..profMax) {
            var bm = -1
            var bv = -1000000000
            var alpha = -1000000000
            for (m in lista) {
                g.fazer(m)
                val v = -busca(d - 1, -1000000000, -alpha, 1)
                g.desfazer()
                if (abortou) break
                if (v > bv) { bv = v; bm = m; alpha = max(alpha, v) }
            }
            if (abortou || bm < 0) break
            melhor = bm
            lista.remove(bm as Int)
            lista.add(0, bm)

            if (bv > 20000) break
        }
        return melhor
    }
}
