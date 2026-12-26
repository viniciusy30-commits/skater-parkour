package com.skaterparkour.app

import android.content.Context

/** Ajustes escolhidos no menu: limite de FPS e nível dos gráficos. Ficam salvos no aparelho. */
object Config {
    val OPCOES_FPS = intArrayOf(30, 45, 60)
    val NOMES_GRAFICOS = arrayOf("Mínimo", "Médio", "Máximo")
    @Volatile var fps = 60; private set
    /** 0 = mínimo, 1 = médio, 2 = máximo */
    @Volatile var graficos = 1; private set

    /** linhas do lado menor da imagem 3D (0 = resolução cheia da tela) */
    val linhas get() = intArrayOf(640, 900, 0)[graficos]
    /** multiplica as distâncias em que entram os modelos mais simples */
    val distancia get() = floatArrayOf(0.6f, 0.9f, 1.3f)[graficos]
    /** quantas árvores podem usar o modelo completo e o intermediário */
    val arvoresPerto get() = intArrayOf(2, 6, 10)[graficos]
    val arvoresMeio get() = intArrayOf(14, 26, 36)[graficos]
    /** até onde os bichos aparecem e a partir de onde ficam simples (metros) */
    val bichosAte get() = floatArrayOf(18f, 26f, 30f)[graficos]
    val bichosSimples get() = floatArrayOf(8f, 13f, 20f)[graficos]

    fun carregar(c: Context) {
        val p = c.getSharedPreferences("config", 0)
        fps = p.getInt("fps", 60).takeIf { it in OPCOES_FPS } ?: 60
        graficos = p.getInt("graficos", 1).coerceIn(0, 2)
    }

    fun mudarFps(c: Context, v: Int) {
        if (v !in OPCOES_FPS) return
        fps = v; c.getSharedPreferences("config", 0).edit().putInt("fps", v).apply()
    }

    fun mudarGraficos(c: Context, v: Int) {
        graficos = v.coerceIn(0, 2); c.getSharedPreferences("config", 0).edit().putInt("graficos", graficos).apply()
    }
}
