package com.skaterparkour.app

import android.content.res.AssetManager
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Leitor binário little-endian. */
class Bin(bytes: ByteArray) {
    val b: ByteBuffer = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
    fun i() = b.int
    fun f() = b.float
    fun str(): String { val n = b.short.toInt() and 0xffff; val a = ByteArray(n); b.get(a); return String(a, Charsets.UTF_8) }
    fun magic(m: String) { val a = ByteArray(4); b.get(a); require(String(a) == m) { "arquivo inválido: esperado $m" } }
    fun floats(n: Int): FloatArray { val a = FloatArray(n); b.asFloatBuffer().get(a); b.position(b.position() + n * 4); return a }
    fun shorts(n: Int): ShortArray { val a = ShortArray(n); b.asShortBuffer().get(a); b.position(b.position() + n * 2); return a }
    fun ints(n: Int): IntArray { val a = IntArray(n); b.asIntBuffer().get(a); b.position(b.position() + n * 4); return a }
    fun bytes(n: Int): ByteArray { val a = ByteArray(n); b.get(a); return a }
}

fun AssetManager.readAll(path: String): ByteArray = open(path).use { it.readBytes() }

/** Esqueleto + malha (dados de CPU; o envio para a GPU fica em Renderer). */
class ModelData(bytes: ByteArray) {
    val nodeCount: Int
    val parent: IntArray
    val names: Array<String>
    val restT: FloatArray; val restR: FloatArray; val restS: FloatArray
    val order: IntArray
    val joints: IntArray
    val ibm: FloatArray
    class Prim(val pos: FloatArray, val nrm: FloatArray, val uv: FloatArray, val wts: FloatArray, val jnt: ShortArray, val idx: IntArray, val tex: Int)
    val prims = ArrayList<Prim>()
    val textures = ArrayList<ByteArray>()
    val byName = HashMap<String, Int>()

    init {
        val r = Bin(bytes); r.magic("NDM1")
        nodeCount = r.i()
        parent = IntArray(nodeCount); names = Array(nodeCount) { "" }
        restT = FloatArray(nodeCount * 3); restR = FloatArray(nodeCount * 4); restS = FloatArray(nodeCount * 3)
        for (i in 0 until nodeCount) {
            parent[i] = r.i(); names[i] = r.str(); byName[names[i]] = i
            for (k in 0 until 3) restT[i * 3 + k] = r.f()
            for (k in 0 until 4) restR[i * 4 + k] = r.f()
            for (k in 0 until 3) restS[i * 3 + k] = r.f()
        }
        val nj = r.i(); joints = r.ints(nj); ibm = r.floats(nj * 16)
        val np = r.i()
        repeat(np) {
            val nv = r.i(); val ni = r.i(); val tex = r.i()
            val pos = r.floats(nv * 3); val nrm = r.floats(nv * 3); val uv = r.floats(nv * 2); val w = r.floats(nv * 4)
            val j = r.shorts(nv * 4); val idx = r.ints(ni)
            prims.add(Prim(pos, nrm, uv, w, j, idx, tex))
        }
        val nt = r.i()
        repeat(nt) { r.str(); val n = r.i(); textures.add(r.bytes(n)) }
        // ordem pai antes de filho
        val kids = Array(nodeCount) { ArrayList<Int>() }
        val roots = ArrayList<Int>()
        for (i in 0 until nodeCount) if (parent[i] >= 0) kids[parent[i]].add(i) else roots.add(i)
        val o = ArrayList<Int>()
        fun walk(i: Int) { o.add(i); kids[i].forEach { walk(it) } }
        roots.forEach { walk(it) }
        order = o.toIntArray()
    }
    fun node(n: String): Int = byName[n] ?: -1
}

/** Uma animação reamostrada a 30 quadros/s: rotações (int16) dos nós animados + translação do quadril. */
class Clip(val name: String, val dur: Float, val frames: Int, val rot: ShortArray, val hips: FloatArray) {
    var id = 0
    /** deslocamento horizontal do quadril do 1º ao último quadro (m) */
    val travel: Float get() {
        val a = 0; val b = (frames - 1) * 3
        val dx = hips[b] - hips[a]; val dz = hips[b + 2] - hips[a + 2]
        return kotlin.math.sqrt(dx * dx + dz * dz)
    }
}

class AnimSet(bytes: ByteArray) {
    val rnodes: IntArray
    val hipsNode: Int
    val clips = HashMap<String, Clip>()
    init {
        val r = Bin(bytes); r.magic("NDA1")
        val n = r.i(); rnodes = r.ints(n); hipsNode = r.i()
        val nc = r.i()
        repeat(nc) { k ->
            val name = r.str(); val dur = r.f(); val nf = r.i()
            val rot = r.shorts(nf * n * 4); val hp = r.floats(nf * 3)
            clips[name] = Clip(name, dur, nf, rot, hp).also { it.id = k }
        }
    }
    operator fun get(n: String): Clip? = clips[n]
    /** junta os clipes de outro pacote feito para o mesmo esqueleto */
    fun merge(o: AnimSet) {
        require(o.rnodes.contentEquals(rnodes) && o.hipsNode == hipsNode) { "pacote de animação de outro esqueleto" }
        val base = clips.size
        for (c in o.clips.values) { c.id += base; clips[c.name] = c }
    }
}
