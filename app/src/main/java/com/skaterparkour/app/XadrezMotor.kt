package com.skaterparkour.app

import kotlin.math.abs

/**
 * Motor de xadrez completo (roque, en passant, promoção, xeque, mate, afogamento, 50 lances,
 * material insuficiente). Validado com perft nas posições clássicas (start, kiwipete, 3..6).
 *
 * Tabuleiro: 64 casas, índice = linha*8 + coluna; linha 0 = 8ª fileira (pretas em cima).
 * Peças: +brancas / -pretas; 1 peão, 2 cavalo, 3 bispo, 4 torre, 5 dama, 6 rei.
 * Movimento (Int): de | para<<6 | promoção<<12 | flag<<15   (flag 1=duplo, 2=en passant, 3=roque)
 */
class XadrezPilha {
    var a = IntArray(256)
    var n = 0
    fun push(v: Int) { if (n == a.size) a = a.copyOf(n * 2); a[n++] = v }
    fun pop(): Int { n--; return a[n] }
    fun clear() { n = 0 }
}

class XadrezMotor {
    companion object {
        private val CR = IntArray(64) { 15 }
        private val KN = intArrayOf(-2, -1, -2, 1, -1, -2, -1, 2, 1, -2, 1, 2, 2, -1, 2, 1)
        private val KG = intArrayOf(-1, -1, -1, 0, -1, 1, 0, -1, 0, 1, 1, -1, 1, 0, 1, 1)
        private val DG = intArrayOf(-1, -1, -1, 1, 1, -1, 1, 1)
        private val ST = intArrayOf(-1, 0, 1, 0, 0, -1, 0, 1)

        init {
            CR[60] = CR[60] and (1 or 2).inv(); CR[63] = CR[63] and 1.inv(); CR[56] = CR[56] and 2.inv()
            CR[4] = CR[4] and (4 or 8).inv(); CR[7] = CR[7] and 4.inv(); CR[0] = CR[0] and 8.inv()
        }

        fun de(m: Int) = m and 63
        fun para(m: Int) = (m shr 6) and 63
        fun promo(m: Int) = (m shr 12) and 7
        fun flag(m: Int) = (m shr 15) and 7
    }

    val b = IntArray(64)
    var lado = 1          // 1 = brancas, -1 = pretas
    var roque = 15
    var ep = -1
    var meio = 0
    var cheio = 1

    private val sM = XadrezPilha()
    private val sCap = XadrezPilha()
    private val sCas = XadrezPilha()
    private val sEp = XadrezPilha()
    private val sMeio = XadrezPilha()

    private var ng = 0
    private var saida = IntArray(256)

    init { reiniciar() }

    fun reiniciar() {
        b.fill(0)
        val back = intArrayOf(4, 2, 3, 5, 6, 3, 2, 4)
        for (c in 0 until 8) { b[c] = -back[c]; b[8 + c] = -1; b[48 + c] = 1; b[56 + c] = back[c] }
        lado = 1; roque = 15; ep = -1; meio = 0; cheio = 1
        sM.clear(); sCap.clear(); sCas.clear(); sEp.clear(); sMeio.clear()
    }

    fun copiar(): XadrezMotor {
        val o = XadrezMotor()
        for (i in 0 until 64) o.b[i] = b[i]
        o.lado = lado; o.roque = roque; o.ep = ep; o.meio = meio; o.cheio = cheio
        return o
    }

    fun historico(): Int = sM.n
    fun lanceNoHistorico(i: Int): Int = sM.a[i]

    fun atacada(sq: Int, por: Int): Boolean {
        val r = sq shr 3
        val c = sq and 7
        val pr = r + (if (por == 1) 1 else -1)
        if (pr in 0..7) {
            if (c > 0 && b[pr * 8 + c - 1] == por) return true
            if (c < 7 && b[pr * 8 + c + 1] == por) return true
        }
        for (k in 0 until 8) {
            val rr = r + KN[2 * k]; val cc = c + KN[2 * k + 1]
            if (rr in 0..7 && cc in 0..7 && b[rr * 8 + cc] == por * 2) return true
        }
        for (k in 0 until 8) {
            val rr = r + KG[2 * k]; val cc = c + KG[2 * k + 1]
            if (rr in 0..7 && cc in 0..7 && b[rr * 8 + cc] == por * 6) return true
        }
        for (k in 0 until 4) {
            // diagonais: bispo (3) ou dama (5)
            var rr = r + DG[2 * k]; var cc = c + DG[2 * k + 1]
            while (rr in 0..7 && cc in 0..7) {
                val v = b[rr * 8 + cc]
                if (v != 0) { if (v == por * 3 || v == por * 5) return true; break }
                rr += DG[2 * k]; cc += DG[2 * k + 1]
            }
            // retas: torre (4) ou dama (5)
            rr = r + ST[2 * k]; cc = c + ST[2 * k + 1]
            while (rr in 0..7 && cc in 0..7) {
                val v = b[rr * 8 + cc]
                if (v != 0) { if (v == por * 4 || v == por * 5) return true; break }
                rr += ST[2 * k]; cc += ST[2 * k + 1]
            }
        }
        return false
    }

    fun casaDoRei(s: Int): Int {
        val rei = 6 * s
        for (i in 0 until 64) if (b[i] == rei) return i
        return -1
    }

    fun emXeque(): Boolean {
        val k = casaDoRei(lado)
        return k >= 0 && atacada(k, -lado)
    }

    private fun por(de: Int, para: Int, pr: Int, fl: Int) {
        saida[ng++] = de or (para shl 6) or (pr shl 12) or (fl shl 15)
    }

    private fun porPeao(de: Int, para: Int) {
        val r = para shr 3
        if (r == 0 || r == 7) { por(de, para, 5, 0); por(de, para, 4, 0); por(de, para, 3, 0); por(de, para, 2, 0) }
        else por(de, para, 0, 0)
    }

    private fun saltos(q: Int, tab: IntArray, soCap: Boolean) {
        for (k in 0 until 8) {
            val rr = (q shr 3) + tab[2 * k]; val cc = (q and 7) + tab[2 * k + 1]
            if (rr !in 0..7 || cc !in 0..7) continue
            val v = b[rr * 8 + cc] * lado
            if (v < 0 || (v == 0 && !soCap)) por(q, rr * 8 + cc, 0, 0)
        }
    }

    private fun linhas(q: Int, tab: IntArray, soCap: Boolean) {
        for (k in 0 until 4) {
            var rr = (q shr 3) + tab[2 * k]; var cc = (q and 7) + tab[2 * k + 1]
            while (rr in 0..7 && cc in 0..7) {
                val v = b[rr * 8 + cc] * lado
                if (v > 0) break
                if (v < 0 || !soCap) por(q, rr * 8 + cc, 0, 0)
                if (v < 0) break
                rr += tab[2 * k]; cc += tab[2 * k + 1]
            }
        }
    }

    /** Lances pseudo-legais (podem deixar o rei em xeque). Devolve a quantidade escrita em [destino]. */
    fun pseudo(destino: IntArray, soCap: Boolean): Int {
        saida = destino
        ng = 0
        for (q in 0 until 64) {
            if (b[q] * lado <= 0) continue
            val r = q shr 3
            val c = q and 7
            when (abs(b[q])) {
                1 -> {
                    val dr = -lado
                    val nr = r + dr
                    if (nr !in 0..7) continue
                    val frente = nr * 8 + c
                    if (b[frente] == 0 && (!soCap || nr == 0 || nr == 7)) {
                        porPeao(q, frente)
                        val ini = if (lado == 1) 6 else 1
                        if (!soCap && r == ini && b[frente + dr * 8] == 0) por(q, frente + dr * 8, 0, 1)
                    }
                    for (dc in intArrayOf(-1, 1)) {
                        val nc = c + dc
                        if (nc !in 0..7) continue
                        val t = nr * 8 + nc
                        if (b[t] * lado < 0) porPeao(q, t)
                        else if (t == ep) por(q, t, 0, 2)
                    }
                }
                2 -> saltos(q, KN, soCap)
                3 -> linhas(q, DG, soCap)
                4 -> linhas(q, ST, soCap)
                5 -> { linhas(q, DG, soCap); linhas(q, ST, soCap) }
                6 -> { saltos(q, KG, soCap); if (!soCap) roques(q) }
            }
        }
        return ng
    }

    private fun roques(q: Int) {
        val base = if (lado == 1) 56 else 0
        if (q != base + 4 || atacada(q, -lado)) return
        val curto = if (lado == 1) 1 else 4
        val longo = if (lado == 1) 2 else 8
        if (roque and curto != 0 && b[base + 7] == 4 * lado && b[base + 5] == 0 && b[base + 6] == 0 &&
            !atacada(base + 5, -lado) && !atacada(base + 6, -lado)) por(q, base + 6, 0, 3)
        if (roque and longo != 0 && b[base] == 4 * lado && b[base + 1] == 0 && b[base + 2] == 0 && b[base + 3] == 0 &&
            !atacada(base + 3, -lado) && !atacada(base + 2, -lado)) por(q, base + 2, 0, 3)
    }

    fun fazer(m: Int) {
        val o = de(m); val t = para(m); val pr = promo(m); val fl = flag(m)
        val peca = b[o]
        var cap = b[t]
        if (fl == 2) { cap = b[t + 8 * lado]; b[t + 8 * lado] = 0 }
        sM.push(m); sCap.push(cap); sCas.push(roque); sEp.push(ep); sMeio.push(meio)
        b[t] = if (pr != 0) pr * lado else peca
        b[o] = 0
        if (fl == 3) {
            if (t > o) { b[o + 1] = b[o + 3]; b[o + 3] = 0 }
            else { b[o - 1] = b[o - 4]; b[o - 4] = 0 }
        }
        roque = roque and CR[o] and CR[t]
        ep = if (fl == 1) (o + t) / 2 else -1
        meio = if (abs(peca) == 1 || cap != 0) 0 else meio + 1
        if (lado == -1) cheio++
        lado = -lado
    }

    fun desfazer() {
        if (sM.n == 0) return
        val m = sM.pop()
        val cap = sCap.pop()
        roque = sCas.pop(); ep = sEp.pop(); meio = sMeio.pop()
        lado = -lado
        if (lado == -1) cheio--
        val o = de(m); val t = para(m); val fl = flag(m)
        b[o] = if (promo(m) != 0) lado else b[t]
        b[t] = cap
        if (fl == 2) { b[t] = 0; b[t + 8 * lado] = cap }
        if (fl == 3) {
            if (t > o) { b[o + 3] = b[o + 1]; b[o + 1] = 0 }
            else { b[o - 4] = b[o - 1]; b[o - 1] = 0 }
        }
    }

    fun legais(): IntArray {
        val a = IntArray(256)
        val n = pseudo(a, false)
        val s = lado
        var j = 0
        for (i in 0 until n) {
            val m = a[i]
            fazer(m)
            val k = casaDoRei(s)
            if (k >= 0 && !atacada(k, -s)) a[j++] = m
            desfazer()
        }
        return a.copyOf(j)
    }

    private fun semMaterial(): Boolean {
        var menores = 0
        var cavalos = 0
        var corClara = 0
        var corEscura = 0
        for (i in 0 until 64) {
            when (abs(b[i])) {
                1, 4, 5 -> return false
                2 -> { menores++; cavalos++ }
                3 -> { menores++; if (((i shr 3) + (i and 7)) % 2 == 0) corClara++ else corEscura++ }
            }
        }
        return menores <= 1 || (cavalos == 0 && (corClara == 0 || corEscura == 0))
    }

    /** 0 = em jogo, 1 = xeque-mate, 2 = afogamento, 3 = 50 lances, 4 = material insuficiente. */
    fun estado(): Int {
        if (legais().isEmpty()) return if (emXeque()) 1 else 2
        if (meio >= 100) return 3
        if (semMaterial()) return 4
        return 0
    }
}
