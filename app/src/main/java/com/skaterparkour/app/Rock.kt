package com.skaterparkour.app

import kotlin.math.*

/**
 * Malha da parede de rocha (só desenho; a colisão continua sendo a dos blocos). Cada vértice: posição, normal e cor.
 *
 * A rocha é feita de blocos irregulares com fendas e, nas faces escaláveis, de saliências naturais na altura
 * das passadas ([ClimbWall.ROW]), que é onde a animação põe as mãos e os pés.
 */
object Rock {
    const val STRIDE = 9
    private const val NONE = -1f        // linha sem saliência: usa a rocha
    private const val LIP0 = 0.59f        // alto da primeira saliência (onde a mão apoia)
    private const val H = ClimbWall.H

    /** uma face vertical: de (x0, z0) a (x1, z1), com a normal para fora; [inA]/[inB] = a ponta encosta numa quina de dentro */
    private class Face(val x0: Float, val z0: Float, val x1: Float, val z1: Float, val nx: Float, val nz: Float,
                       val inA: Boolean = false, val inB: Boolean = false, val climbA: Float = 0f, val climbB: Float = 0f,
                       val grip: Float = 0f)   // onde cai a passada 0 (as outras a cada [ClimbWall.HC])

    private class Out {
        var data = FloatArray(1 shl 16); var n = 0
        fun add(v: FloatArray) { if (n + v.size > data.size) data = data.copyOf(data.size * 2); v.copyInto(data, n); n += v.size }
    }

    fun build(w: ClimbWall): FloatArray {
        val a = w.x - ClimbWall.EDGE_R; val b = w.x + ClimbWall.EDGE_L; val z = w.z
        val o = Out()
        val faces = listOf(
            Face(a, z, b, z, 0f, -1f, inA = true, climbB = b - a, grip = ClimbWall.EDGE_R),                 // frente
            Face(b, z, b, z + 5f, 1f, 0f, climbB = 3.7f, grip = ClimbWall.OUT),                           // lateral escalável
            Face(b, z + 5f, a - 1.6f, z + 5f, 0f, 1f),                              // fundo
            Face(a - 1.6f, z + 5f, a - 1.6f, z - 3.4f, -1f, 0f),
            Face(a - 1.6f, z - 3.4f, a, z - 3.4f, 0f, -1f),
            Face(a, z - 3.4f, a, z, 1f, 0f, inB = true, climbB = 3.4f, grip = 3.4f - ClimbWall.IN))             // parede que avança
        for ((i, f) in faces.withIndex()) face(o, f, i + 1)
        cap(o, a, b, z, z + 5f, H)
        cap(o, a - 1.6f, a, z - 3.4f, z + 5f, H - 0.002f)
        return o.data.copyOf(o.n)
    }

    // ---------- ruído ----------
    private fun hash(x: Int, y: Int, s: Int): Float {
        var h = x * 374761393 + y * 668265263 + s * 1442695041
        h = (h xor (h ushr 13)) * 1274126177
        return ((h xor (h ushr 16)) and 0xffffff) / 16777216f
    }
    private fun noise(x: Float, y: Float, s: Int): Float {
        val ix = floor(x).toInt(); val iy = floor(y).toInt()
        var fx = x - ix; var fy = y - iy
        fx = fx * fx * (3f - 2f * fx); fy = fy * fy * (3f - 2f * fy)
        val a = hash(ix, iy, s) + (hash(ix + 1, iy, s) - hash(ix, iy, s)) * fx
        val b = hash(ix, iy + 1, s) + (hash(ix + 1, iy + 1, s) - hash(ix, iy + 1, s)) * fx
        return a + (b - a) * fy
    }
    private fun smooth(t: Float): Float { val c = t.coerceIn(0f, 1f); return c * c * (3f - 2f * c) }
    private fun mix(a: Float, b: Float, t: Float) = a + (b - a) * t

    /** blocos de pedra: devolve (altura do bloco 0..1, quão perto de uma fenda 0..1) */
    private fun blocks(u: Float, v: Float, s: Int, out: FloatArray) {
        // a distorção deixa as fendas tortas em vez de retas
        val x = u / 0.62f + (noise(u * 2.1f, v * 2.1f, s + 7) - 0.5f) * 0.7f
        val y = v / 0.44f + (noise(u * 2.4f, v * 2.4f, s + 9) - 0.5f) * 0.7f + u * 0.22f
        val ix = floor(x).toInt(); val iy = floor(y).toInt()
        var d1 = 9f; var d2 = 9f; var r = 0f; var sx = 0f; var sy = 0f
        for (j in -1..1) for (i in -1..1) {
            val cx = ix + i + hash(ix + i, iy + j, s); val cy = iy + j + hash(ix + i, iy + j, s + 1)
            val d = hypot(x - cx, y - cy)
            if (d < d1) { d2 = d1; d1 = d; r = hash(ix + i, iy + j, s + 2); sx = x - cx; sy = y - cy } else if (d < d2) d2 = d
        }
        // cada bloco é levemente inclinado, como uma lasca
        out[0] = (r + sx * (hash((r * 997f).toInt(), 1, s) - 0.5f) * 0.9f + sy * (hash((r * 991f).toInt(), 2, s) - 0.5f) * 0.9f).coerceIn(0f, 1f)
        out[1] = 1f - smooth((d2 - d1) / 0.16f)
        out[2] = r
    }

    /** perfil da quina (só depende da altura, então as duas faces que se encontram nela encaixam sem fresta) */
    private fun corner(y: Float): Float {
        var bump = 0f
        for (j in 0..7) {
            val lip = lipBase(j); val v = y - lip
            if (v <= 0f && v > -0.1f) bump = max(bump, 1f + v / 0.1f * 0.6f)
        }
        return 0.045f + 0.075f * bump + (noise(y * 5f, 0.3f, 91) - 0.5f) * 0.025f * (1f - bump)
    }
    private fun lipBase(j: Int) = if (j >= 7) H else LIP0 + j * ClimbWall.ROW

    /** uma linha da malha: altura, quanto sai, de que parte da saliência é (0 rocha, 1 por baixo, 2 frente, 3 em cima) e quão cheia está ali */
    private class Row(val y: Float, val ledge: Float, val kind: Int, val jit: Float, val full: Float = 0f)

    /**
     * Cada saliência é uma sequência de pedras soltas de tamanhos diferentes: as emendas caem entre uma passada e
     * outra (às vezes duas passadas dividem a mesma pedra). Devolve em [out]: quão longe da emenda (0..1) e o número da pedra.
     */
    private fun stonesAt(u: Float, grip: Float, j: Int, seed: Int, out: FloatArray) {
        val x = (u - grip - 0.01f) / ClimbWall.HC
        val k = floor(x).toInt()
        var near = 9f; var id = k - 3
        for (i in k - 3..k + 3) {
            if (hash(i, j, seed + 30) < 0.16f) continue            // sem emenda aqui: pedra comprida
            val cut = (i + 0.5f + (hash(i, j, seed + 31) - 0.5f) * 0.18f) * ClimbWall.HC
            val d = abs(x * ClimbWall.HC - cut)
            if (d < near) near = d
            if (cut <= x * ClimbWall.HC) id = max(id, i)
        }
        out[0] = smooth((near - 0.05f) / 0.1f); out[1] = id.toFloat()
    }

    private val st = FloatArray(2)
    private fun rows(u: Float, w: Float, f: Face, seed: Int, climb: Boolean, out: ArrayList<Row>) {
        out.clear()
        var from = 0f
        for (j in 0..7) {
            val top = j == 7
            stonesAt(u, f.grip, j, seed, st)
            val e = if (top) 1f else mix(1f, st[0], w); val id = st[1].toInt()
            val r1 = hash(id, j, seed + 32); val r2 = hash(id, j, seed + 33); val r3 = hash(id, j, seed + 34)
            val along = (u - f.grip) / ClimbWall.HC - id
            val slant = (r1 - 0.5f) * 0.03f * (along - 1f).coerceIn(-1f, 1f)
            val wob = (noise(u * 4.3f, j * 3.7f, seed + 20) - 0.5f) * 0.026f + slant + (r2 - 0.5f) * (if (climb) 0.045f else 0.24f)
            // nas emendas a linha some: sobe ou desce ao acaso
            val lost = (noise(u * 8f, j * 2.1f, seed + 25) - 0.5f) * 0.2f * (1f - e)
            val lip = if (top) H else lipBase(j) + (wob + lost - (1f - e) * 0.03f) * w
            val th = if (top) 0.1f else mix(0.1f, (0.05f + 0.2f * r3 * r3 + 0.05f * noise(u * 5f, j * 5.3f, seed + 21)) * (0.35f + 0.65f * e), w)
            var depth = if (climb) 0.1f + 0.05f * r1 + 0.035f * (noise(u * 5f, j * 2.9f, seed + 22) - 0.5f)
                else if (r1 < 0.45f) 0.01f else 0.04f + 0.13f * r2
            depth = if (top) 0.12f else mix(if (climb) -0.03f else 0f, depth, e)
            val root = lip - th
            for (k in (if (j == 0) 0 else 1)..4) { val y = mix(from, root, k / 5f); out.add(Row(y, NONE, 0, if (k == 0) 0f else 0.04f)) }
            out.add(Row(root, NONE, 1, mix(0.05f, 0.012f, e), e))
            out.add(Row(lip - th * 0.55f, depth * (0.62f + 0.3f * r2), 1, 0.014f, e))
            out.add(Row(lip - 0.025f - 0.02f * r3, depth, 2, 0.006f, e))
            out.add(Row(lip, depth * 0.9f, 2, mix(0.03f, 0f, e), e))
            if (!top) {
                out.add(Row(lip + 0.006f, NONE, 3, 0f, e))
                from = lip + 0.035f
                out.add(Row(from, NONE, 0, 0.008f))
            }
        }
    }

    private class V(val x: Float, val y: Float, val z: Float, val r: Float, val g: Float, val b: Float) {
        var nx = 0f; var ny = 0f; var nz = 0f   // normal suave (zero = só a da faceta)
    }

    private fun face(o: Out, f: Face, seed: Int) {
        val len = hypot(f.x1 - f.x0, f.z1 - f.z0)
        val tx = (f.x1 - f.x0) / len; val tz = (f.z1 - f.z0) / len
        val fine = f.climbB > f.climbA
        val cols = ceil(len / if (fine) 0.085f else 0.17f).toInt()
        val grid = ArrayList<Array<V>>(cols + 1)
        val list = ArrayList<Row>(); val bl = FloatArray(3)
        for (i in 0..cols) {
            val edge = i == 0 || i == cols
            val t = if (edge) i / cols.toFloat() else (i + (hash(i, 3, seed) - 0.5f) * 0.55f) / cols
            val s = t * len
            // perto das pontas tudo converge para o perfil comum da quina
            val w = smooth(min(s, len - s) / 0.32f)
            val climb = s >= f.climbA - 0.05f && s <= f.climbB + 0.05f && f.climbB > f.climbA
            rows(s, w, f, seed * 31, climb, list)
            val col = Array(list.size) { k ->
                val row = list[k]
                val y = (row.y + (hash(i, k, seed + 5) - 0.5f) * 2f * row.jit * w).coerceIn(0f, H)
                blocks(s, y, seed * 17, bl)
                // bojos grandes e rachaduras verticais quebram o ritmo das passadas
                val bulge = (noise(s * 1.15f, y * 0.85f, seed + 3) - 0.42f) * (if (climb) 0.13f else 0.2f) +
                    (noise(s * 2.7f, y * 2.5f, seed + 4) - 0.5f) * 0.07f
                val cr = crack(s, y, seed)
                val raw = 0.016f + bl[0] * 0.095f + bulge + (noise(s * 7f, y * 7f, seed) - 0.5f) * 0.03f - bl[1] * 0.05f - cr * 0.07f
                // na face escalável a rocha fica recuada: só as pegas saem onde o corpo passa
                val rock = if (climb) (raw - 0.055f).coerceIn(-0.075f, 0.035f) else max(0.004f, raw)
                val d = if (row.ledge < -0.9f) rock + (if (row.kind == 3) 0.012f else 0f) else max(row.ledge - cr * 0.03f * (1f - row.full), rock)
                val depth = mix(corner(y), d, w)
                // as pontas avançam (quina de fora) ou recuam (quina de dentro) junto com a profundidade
                val cd = corner(y)
                val s0 = if (f.inA) cd else -cd; val s1 = len + if (f.inB) -cd else cd
                val sp = if (i == 0) s0 else if (i == cols) s1 else mix(s0, s1, t)
                val c = color(f.x0 + tx * sp, y, f.z0 + tz * sp, bl, row.kind, climb, w, row.full, cr * w)
                V(f.x0 + tx * sp + f.nx * depth, y, f.z0 + tz * sp + f.nz * depth, c[0], c[1], c[2])
            }
            grid.add(col)
        }
        // normais suaves: dão volume à pedra sem apagar as lascas
        for (i in 0..cols) for (k in grid[i].indices) {
            val v = grid[i][k]
            val a = grid[max(i - 1, 0)][k]; val b = grid[min(i + 1, cols)][k]
            val c = grid[i][max(k - 1, 0)]; val d = grid[i][min(k + 1, grid[i].size - 1)]
            val ux = b.x - a.x; val uy = b.y - a.y; val uz = b.z - a.z
            val vx = d.x - c.x; val vy = d.y - c.y; val vz = d.z - c.z
            var nx = uy * vz - uz * vy; var ny = uz * vx - ux * vz; var nz = ux * vy - uy * vx
            val l = sqrt(nx * nx + ny * ny + nz * nz); if (l < 1e-9f) continue
            if (nx * f.nx + nz * f.nz < 0f) { nx = -nx; ny = -ny; nz = -nz }
            v.nx = nx / l; v.ny = ny / l; v.nz = nz / l
        }
        for (i in 0 until cols) {
            val p = grid[i]; val q = grid[i + 1]
            for (k in 0 until p.size - 1) {
                // a diagonal alterna ao acaso para as facetas não formarem um padrão
                if (hash(i, k, seed + 11) < 0.5f) { tri(o, p[k], q[k], q[k + 1], f.nx, 0f, f.nz, seed + k * 2 + i * 131); tri(o, p[k], q[k + 1], p[k + 1], f.nx, 0f, f.nz, seed + k * 2 + 1 + i * 131) }
                else { tri(o, p[k], q[k], p[k + 1], f.nx, 0f, f.nz, seed + k * 2 + i * 131); tri(o, q[k], q[k + 1], p[k + 1], f.nx, 0f, f.nz, seed + k * 2 + 1 + i * 131) }
            }
            // a borda de cima: fecha a rocha até a linha do topo
            val k = p.size - 1
            fun inner(v: V): V {
                val s = ((v.x - f.x0) * tx + (v.z - f.z0) * tz).coerceIn(0f, len)
                val x = f.x0 + tx * s; val z = f.z0 + tz * s; val c = topColor(x, z)
                return V(x, H, z, c[0], c[1], c[2])
            }
            val a = inner(p[k]); val b = inner(q[k])
            tri(o, p[k], q[k], b, 0f, 1f, 0f, i); tri(o, p[k], b, a, 0f, 1f, 0f, i + 1)
        }
    }

    /** 0..1: quão dentro de uma das fendas verticais (tortas) */
    private fun crack(s: Float, y: Float, seed: Int): Float {
        val x = (s + (noise(y * 1.3f, s * 0.3f, seed + 13) - 0.5f) * 0.9f + (noise(y * 5f, 0.5f, seed + 14) - 0.5f) * 0.16f) / 1.7f
        val i = floor(x).toInt()
        val d = abs(x - i - 0.5f) * 1.7f
        val here = smooth((noise(y * 0.75f + i * 5.1f, i * 2.3f, seed + 15) - 0.35f) / 0.2f)
        return (1f - smooth(d / 0.11f)) * here
    }

    private val tmp = FloatArray(3)
    private fun color(x: Float, y: Float, z: Float, bl: FloatArray, kind: Int, climb: Boolean, w: Float, full: Float, cr: Float): FloatArray {
        val u = x + z
        // camadas de sedimento: cinza quente, cinza frio e ocre
        val band = noise(u * 0.35f, y * 1.9f + noise(u * 1.1f, y * 0.7f, 41) * 1.6f, 40)
        val warm = smooth((band - 0.45f) / 0.3f); val cool = smooth((0.5f - band) / 0.28f)
        var r = 0.43f; var g = 0.37f; var b = 0.32f
        r = mix(r, 0.56f, warm); g = mix(g, 0.43f, warm); b = mix(b, 0.31f, warm)
        r = mix(r, 0.31f, cool); g = mix(g, 0.30f, cool); b = mix(b, 0.33f, cool)
        var k = 0.84f + 0.3f * bl[2] + (noise(u * 4.5f, y * 4.5f, 43) - 0.5f) * 0.28f
        k *= 1f - bl[1] * 0.42f * w                     // fendas escuras
        k *= 1f - cr * 0.5f
        k *= 0.8f + 0.2f * smooth(y / 1.4f)             // pé da parede mais sujo
        if (kind == 1) k *= 1f - 0.22f * full
        if (kind >= 2) {
            // saliências gastas: mais claras onde se escala
            val worn = (if (climb) 0.5f else 0.15f) * full * (0.4f + 1.2f * noise(u * 2.2f, y * 6f, 44))
            k *= 1f + 0.3f * worn * (if (kind == 3) 1f else 0.75f)
            if (climb) { r = mix(r, 0.66f, 0.16f * full); g = mix(g, 0.58f, 0.16f * full); b = mix(b, 0.47f, 0.16f * full) }
        }
        r *= k; g *= k; b *= k
        // musgo em manchas, mais no pé e sobre as saliências
        val moss = smooth((noise(u * 1.7f, y * 2.3f, 47) + (if (kind == 3) 0.1f * full else 0f) + (if (y < 0.5f) 0.16f else 0f) - 0.7f) / 0.14f)
        tmp[0] = mix(r, 0.23f * k, moss); tmp[1] = mix(g, 0.34f * k, moss); tmp[2] = mix(b, 0.17f * k, moss)
        return tmp
    }
    private fun topColor(x: Float, z: Float): FloatArray {
        val k = 0.85f + (noise(x * 1.8f, z * 1.8f, 51) - 0.5f) * 0.45f
        val moss = smooth((noise(x * 0.9f, z * 0.9f, 52) - 0.52f) / 0.2f)
        return floatArrayOf(mix(0.46f, 0.24f, moss) * k, mix(0.40f, 0.35f, moss) * k, mix(0.34f, 0.18f, moss) * k)
    }

    private fun tri(o: Out, a: V, b: V, c: V, fx: Float, fy: Float, fz: Float, seed: Int) {
        val ux = b.x - a.x; val uy = b.y - a.y; val uz = b.z - a.z
        val vx = c.x - a.x; val vy = c.y - a.y; val vz = c.z - a.z
        var nx = uy * vz - uz * vy; var ny = uz * vx - ux * vz; var nz = ux * vy - uy * vx
        val l = sqrt(nx * nx + ny * ny + nz * nz); if (l < 1e-9f) return
        val s = if (nx * fx + ny * fy + nz * fz < 0f) -1f / l else 1f / l
        nx *= s; ny *= s; nz *= s
        // uma cor por faceta (média dos cantos) com uma variação pequena
        val k = (0.95f + 0.1f * hash(seed, 5, 77)) / 3f
        val r = (a.r + b.r + c.r) * k; val g = (a.g + b.g + c.g) * k; val bb = (a.b + b.b + c.b) * k
        for (p in arrayOf(a, b, c)) {
            var mx = nx; var my = ny; var mz = nz
            if (p.nx != 0f || p.ny != 0f || p.nz != 0f) { mx = mix(nx, p.nx, 0.45f); my = mix(ny, p.ny, 0.45f); mz = mix(nz, p.nz, 0.45f) }
            val m = 1f / max(sqrt(mx * mx + my * my + mz * mz), 1e-6f)
            o.add(floatArrayOf(p.x, p.y, p.z, mx * m, my * m, mz * m, r, g, bb))
        }
    }

    private fun cap(o: Out, x0: Float, x1: Float, z0: Float, z1: Float, y: Float) {
        val nx = ceil((x1 - x0) / 0.4f).toInt(); val nz = ceil((z1 - z0) / 0.4f).toInt()
        fun v(i: Int, j: Int): V {
            val x = x0 + (x1 - x0) * (i + if (i == 0 || i == nx) 0f else (hash(i, j, 61) - 0.5f) * 0.6f) / nx
            val z = z0 + (z1 - z0) * (j + if (j == 0 || j == nz) 0f else (hash(i, j, 62) - 0.5f) * 0.6f) / nz
            val c = topColor(x, z)
            return V(x, y, z, c[0], c[1], c[2])
        }
        for (i in 0 until nx) for (j in 0 until nz) {
            tri(o, v(i, j), v(i + 1, j), v(i + 1, j + 1), 0f, 1f, 0f, i * 77 + j); tri(o, v(i, j), v(i + 1, j + 1), v(i, j + 1), 0f, 1f, 0f, i * 77 + j + 3)
        }
    }
}
