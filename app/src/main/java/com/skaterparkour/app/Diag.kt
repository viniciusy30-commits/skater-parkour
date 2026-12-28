package com.skaterparkour.app

import android.graphics.Canvas
import android.graphics.Paint
import java.util.Locale

/** Diagnóstico de FPS: desliga uma coisa por vez e mede o tempo médio do quadro em cada etapa. */
object Diag {
    const val NADA = 0; const val AGUA = 1; const val ARVORES = 2; const val JARDINS = 3; const val CEU = 4
    const val MUNDO = 5; const val PERSONAGEM = 6; const val RESOLUCAO = 7; const val DE_NOVO = 8
    private val NOMES = arrayOf("Tudo ligado", "Água e peixes", "Árvores e bichos", "Jardins (flores e moitas)", "Céu",
        "Mundo (casa, muros, ilhas, chão)", "Personagem", "Resolução pela metade", "Tudo ligado, de novo")
    private const val DURACAO = 4f
    private const val DESCARTE = 1.2f     // o começo de cada etapa não conta (a placa ainda está se ajustando)

    @Volatile var ativo = false; private set
    @Volatile var pronto = false; private set
    @Volatile var etapa = 0; private set
    /** a tela precisa trocar de resolução (MainActivity liga isto) */
    var aoMudarResolucao: (() -> Unit)? = null
    private var relogio = 0f
    private val soma = FloatArray(9); private val quadros = IntArray(9)
    private var cpu = 0f

    fun desligado(o: Int) = ativo && etapa == o

    fun iniciar() { soma.fill(0f); quadros.fill(0); cpu = 0f; etapa = 0; relogio = 0f; pronto = false; ativo = true }

    fun fechar() {
        val meia = desligado(RESOLUCAO)
        ativo = false; pronto = false
        if (meia) aoMudarResolucao?.invoke()
    }

    /** chamado a cada quadro pelo Renderer: dt em segundos, cpuMs = lógica + desenho */
    fun quadro(dt: Float, cpuMs: Float) {
        if (!ativo) return
        relogio += dt
        if (relogio > DESCARTE) {
            soma[etapa] += dt * 1000f; quadros[etapa]++
            if (etapa == NADA) cpu += cpuMs
        }
        if (relogio < DURACAO) return
        relogio = 0f
        val antes = etapa
        if (etapa == DE_NOVO) { ativo = false; pronto = true; return }
        etapa++
        if (antes == RESOLUCAO || etapa == RESOLUCAO) aoMudarResolucao?.invoke()
    }

    private fun media(i: Int) = if (quadros[i] > 0) soma[i] / quadros[i] else 0f
    private fun n(v: Float) = String.format(Locale("pt", "BR"), "%.1f", v)

    fun desenhar(c: Canvas, w: Float, h: Float, u: Float, p: Paint, t: Paint) {
        if (!ativo && !pronto) return
        val linhas = ArrayList<Pair<String, Int>>()
        val verde = 0xff7dffb0.toInt(); val amarelo = 0xffffd84a.toInt(); val branco = -1
        if (ativo) {
            linhas.add("DIAGNÓSTICO: etapa ${etapa + 1} de 9" to amarelo)
            linhas.add((if (etapa == NADA || etapa == DE_NOVO) "Medindo: ${NOMES[etapa]}" else if (etapa == RESOLUCAO) "Testando: ${NOMES[etapa]}" else "Desligado agora: ${NOMES[etapa]}") to branco)
            linhas.add("Não mexa no personagem nem na câmera. Toque para cancelar." to branco)
        } else {
            val base = (media(NADA) + media(DE_NOVO)) / 2f
            val itens = (AGUA..PERSONAGEM).sortedByDescending { base - media(it) }
            val maior = itens[0]; val ganho = base - media(maior)
            linhas.add((if (ganho < 1f) "NENHUMA COISA SOZINHA PESA MUITO AQUI" else "O QUE MAIS PESA AQUI: ${NOMES[maior].uppercase()}") to amarelo)
            linhas.add("Tudo ligado: ${n(base)} ms por quadro (${n(1000f / base)} FPS)" to branco)
            linhas.add("Quanto cada coisa custa por quadro:" to branco)
            for ((k, i) in itens.withIndex()) {
                val d = (base - media(i)).coerceAtLeast(0f)
                linhas.add("${k + 1}. ${NOMES[i]}: ${n(d)} ms (${(d / base * 100f).toInt()}%) · sem isso: ${n(1000f / media(i))} FPS" to verde)
            }
            val res = base - media(RESOLUCAO)
            linhas.add("Metade da resolução: ${n(1000f / media(RESOLUCAO))} FPS (${if (res > base * .15f) "o limite é PINTAR PIXELS na placa de vídeo" else "pintar pixels NÃO é o limite principal"})" to branco)
            val usoCpu = if (quadros[NADA] > 0) cpu / quadros[NADA] else 0f
            linhas.add("Processador: ${n(usoCpu)} ms de ${n(base)} ms por quadro" to branco)
            if (base < 17.4f) linhas.add("Atenção: a tela já está perto de 60 FPS, o limite dela pode esconder custos." to amarelo)
            if (kotlin.math.abs(media(NADA) - media(DE_NOVO)) > 2f) linhas.add("Atenção: as duas medidas normais diferiram; repita parado no mesmo lugar." to amarelo)
            linhas.add("Tire um print. Toque para fechar." to amarelo)
        }
        val passo = 4.6f * u
        val topo = if (ativo) h * .2f else (h - linhas.size * passo) / 2f
        p.style = Paint.Style.FILL; p.color = 0xe6100820.toInt()
        c.drawRoundRect(w / 2 - 75 * u, topo - 2 * u, w / 2 + 75 * u, topo + linhas.size * passo + 2 * u, 3 * u, 3 * u, p)
        t.textAlign = Paint.Align.CENTER; t.textSize = 3.1f * u
        for ((i, l) in linhas.withIndex()) { t.color = l.second; c.drawText(l.first, w / 2, topo + (i + .75f) * passo, t) }
        t.color = branco
    }
}
