package com.skaterparkour.app

import kotlin.math.*

/** Lago da Ilha da Casa. Mesmo contorno de tools/casa/lago.py: chão, nado e recorte do gramado saem daqui. */
object Lago {
    const val NIVEL = 8.7f
    private const val FUNDO = 2.8f
    const val MORRO_X = -1.7f
    const val MORRO_Z = -18.2f
    const val X0 = -2f; const val X1 = 34f; const val Z0 = -22.5f; const val Z1 = 13f
    /** x, z, raio */
    private val CADEIA = floatArrayOf(3f,7.8f,2.6f, 8f,7.6f,3.5f, 13.5f,5.8f,4.2f, 19f,3f,4.8f, 21f,-3f,4.6f, 19f,-9f,4.4f, 16.5f,-14.5f,3.8f, 12f,-17.6f,3.4f, 6f,-18.6f,3f, 1f,-17.8f,2.2f)
    private val CAMINHO = floatArrayOf(-1.7f,5.45f, -1.5f,5.5f, 3f,6.6f, 6.5f,6.25f, 10.5f,4.75f, 14f,3.5f, 17f,3.9f, 22f,6.25f, 24f,7.4f)

    /** distância até a margem; negativa dentro do lago */
    fun dist(x: Float, z: Float): Float {
        var d = 99f
        var i = 0
        while (i + 5 < CADEIA.size) {
            val ax = CADEIA[i]; val az = CADEIA[i + 1]; val ar = CADEIA[i + 2]
            val vx = CADEIA[i + 3] - ax; val vz = CADEIA[i + 4] - az
            val t = (((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)).coerceIn(0f, 1f)
            d = min(d, hypot(x - ax - vx * t, z - az - vz * t) - (ar + (CADEIA[i + 5] - ar) * t))
            i += 3
        }
        // canal até a borda dos fundos, de onde cai a cachoeira
        val t = (((x - 20f) * 14f - (z + 3f)) / 197f).coerceIn(0f, 1f)
        d = min(d, hypot(x - 20f - 14f * t, z + 3f + t) - (3.6f - 0.4f * t))
        d += 0.35f * sin(1.3f * x + 0.7f * z) + 0.22f * sin(2.1f * z - 0.9f * x)
        // o lago começa na linha marcada: do lado do caminho é só gramado
        if (z > -2f) d = max(d, 5.35f - 0.144f * (z - 4f) - x + 0.12f * sin(2.3f * z))
        return d
    }

    fun chao(x: Float, z: Float): Float {
        if (x < X0 || x > X1 || z < Z0 || z > Z1) return Casa.BASE
        val k = (-dist(x, z) / 2.4f).coerceIn(0f, 1f)
        var f = FUNDO * k * k * (3f - 2f * k)
        if (x > 23f) f = min(f, 0.45f + max(0f, 29f - x) * 0.5f)   // raso no lábio da cachoeira
        return Casa.BASE - f
    }

    fun piscina(): Pool {
        val cel = 0.2f; val nx = ((X1 - X0) / cel).toInt(); val nz = ((Z1 - Z0) / cel).toInt()
        val bits = BooleanArray(nx * nz) { i -> val x = X0 + (i % nx + 0.5f) * cel; val z = Z0 + (i / nx + 0.5f) * cel
            chao(x, z) < NIVEL - 0.02f && PlataformaCasa.dentro(x, z) }
        return Pool("lago", X0, X1, Z0, Z1, floatArrayOf(0f, FUNDO, 1f, FUNDO), NIVEL, top = Casa.BASE,
            respawnX = -2f, respawnZ = 9f, mask = WaterMask(X0, Z0, cel, nx, nz, bits), fundo = { x, z -> chao(x, z) })
    }

    /** trecho de shader: some com o gramado/enfeites dentro do lago e com o antigo caminho leste */
    fun glsl(): String {
        val s = StringBuilder("if(T.x>-2.&&T.x<34.&&T.z>-22.5&&T.z<13.&&T.y>5.5&&T.y<10.2){float ld=99.,cd=99.,h;vec2 a,v,w=T.xz;")
        var i = 0
        while (i + 5 < CADEIA.size) {
            val vx = CADEIA[i + 3] - CADEIA[i]; val vz = CADEIA[i + 4] - CADEIA[i + 1]
            s.append("a=vec2(${CADEIA[i]},${CADEIA[i + 1]});v=vec2($vx,$vz);h=clamp(dot(w-a,v)/dot(v,v),0.,1.);")
            s.append("ld=min(ld,length(w-a-v*h)-mix(${CADEIA[i + 2]},${CADEIA[i + 5]},h));")
            i += 3
        }
        s.append("h=clamp(((w.x-20.)*14.-(w.y+3.))/197.,0.,1.);ld=min(ld,length(w-vec2(20.+14.*h,-3.-h))-(3.6-.4*h));")
        s.append("ld+=.35*sin(1.3*w.x+.7*w.y)+.22*sin(2.1*w.y-.9*w.x);if(w.y>-2.)ld=max(ld,5.35-.144*(w.y-4.)-w.x+.12*sin(2.3*w.y));if(ld<0.)discard;")
        s.append("if(T.y>8.99&&T.y<9.45&&w.x>-1.8&&w.y>.5){")
        var k = 0
        while (k + 3 < CAMINHO.size) {
            val vx = CAMINHO[k + 2] - CAMINHO[k]; val vz = CAMINHO[k + 3] - CAMINHO[k + 1]
            s.append("a=vec2(${CAMINHO[k]},${CAMINHO[k + 1]});v=vec2($vx,$vz);h=clamp(dot(w-a,v)/dot(v,v),0.,1.);cd=min(cd,length(w-a-v*h));")
            k += 2
        }
        // o caminho da escada até a casa fica inteiro: td = distância até o eixo dele nesse trecho
        s.append("float td=99.;")
        val tronco = floatArrayOf(-3.3f,12f, -3.3f,7f, -3.25f,3.6f, -2.75f,1.4f, -3.6f,-.5f)
        var j = 0
        while (j + 3 < tronco.size) {
            val vx = tronco[j + 2] - tronco[j]; val vz = tronco[j + 3] - tronco[j + 1]
            s.append("a=vec2(${tronco[j]},${tronco[j + 1]});v=vec2($vx,$vz);h=clamp(dot(w-a,v)/dot(v,v),0.,1.);td=min(td,length(w-a-v*h));")
            j += 2
        }
        s.append("if(cd<3.6&&td>1.85)discard;}}")
        return s.toString()
    }
}
