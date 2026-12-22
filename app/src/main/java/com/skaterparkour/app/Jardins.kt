package com.skaterparkour.app

import android.content.Context
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Os jardins da plataforma da casa (tools/casa/jardins.py e jardins_volta.py -> assets/g/jardins.bin). Só existem no mapa MINHA CASA. */
object Jardins {
    /** caixas sólidas: x0, x1, z0, z1, teto */
    @Volatile var colisao = FloatArray(0); private set
    /** vértices de 20 bytes (mesmo formato do casa.binz) */
    var malha: ByteBuffer? = null; private set
    var total = 0; private set
    /** um quadrado do chão: caixa (x0, y0, z0, x1, y1, z1) e o trecho da malha que fica dentro dele */
    class Pedaco(val caixa: FloatArray, val primeiro: Int, val quantos: Int)
    var pedacos: List<Pedaco> = emptyList(); private set

    fun carregar(c: Context) {
        if (malha != null) return
        val bytes = c.assets.open("g/jardins.bin").use { it.readBytes() }
        val b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        colisao = FloatArray(b.int * 5) { b.float }
        pedacos = List(b.int) {
            val x0 = b.float; val y0 = b.float; val z0 = b.float
            val x1 = b.float; val y1 = b.float; val z1 = b.float
            // folga para o vento, as folhas que caem até o chão e o sobe-e-desce da ilha
            Pedaco(floatArrayOf(x0 - 1f, minOf(y0, 9f) - .4f, z0 - 1f, x1 + 1f, y1 + .4f, z1 + 1f), b.int, b.int)
        }
        total = b.int
        val m = ByteBuffer.allocateDirect(total * 20).order(ByteOrder.nativeOrder())
        m.put(bytes, b.position(), total * 20); m.position(0)
        malha = m
    }
}
