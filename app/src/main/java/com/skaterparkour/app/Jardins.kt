package com.skaterparkour.app

import android.content.Context
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Os dois jardins da plataforma da casa (tools/casa/jardins.py -> assets/g/jardins.bin). Só existem no mapa MINHA CASA. */
object Jardins {
    /** caixas sólidas: x0, x1, z0, z1, teto */
    @Volatile var colisao = FloatArray(0); private set
    /** vértices de 20 bytes (mesmo formato do casa.binz) */
    var malha: ByteBuffer? = null; private set
    var total = 0; private set

    fun carregar(c: Context) {
        if (malha != null) return
        val bytes = c.assets.open("g/jardins.bin").use { it.readBytes() }
        val b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        colisao = FloatArray(b.int * 5) { b.float }
        total = b.int
        val m = ByteBuffer.allocateDirect(total * 20).order(ByteOrder.nativeOrder())
        m.put(bytes, b.position(), total * 20); m.position(0)
        malha = m
    }
}
