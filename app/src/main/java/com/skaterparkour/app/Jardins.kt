package com.skaterparkour.app

import android.content.Context
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Os dois jardins da plataforma da casa, só plantas e flores (tools/casa/jardins.py -> assets/g/jardins.bin).
 *  Só aparecem no mapa MINHA CASA e não têm colisão. */
object Jardins {
    /** vértices de 20 bytes (mesmo formato do casa.binz) */
    var malha: ByteBuffer? = null; private set
    var total = 0; private set

    fun carregar(c: Context) {
        if (malha != null) return
        val bytes = c.assets.open("g/jardins.bin").use { it.readBytes() }
        total = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).int
        val m = ByteBuffer.allocateDirect(total * 20).order(ByteOrder.nativeOrder())
        m.put(bytes, 4, total * 20); m.position(0)
        malha = m
    }
}
