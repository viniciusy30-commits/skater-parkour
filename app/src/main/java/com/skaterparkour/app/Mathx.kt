package com.skaterparkour.app

import kotlin.math.*

/** Matemática básica (matrizes 4x4 coluna-maior, como no OpenGL) e quaternions (x,y,z,w). */
object M {
    fun mat() = FloatArray(16)
    fun ident(o: FloatArray): FloatArray { o.fill(0f); o[0] = 1f; o[5] = 1f; o[10] = 1f; o[15] = 1f; return o }

    /** o = a * b (pode usar o==a ou o==b com segurança: usa temporário). */
    private val tmp = ThreadLocal.withInitial { FloatArray(16) }
    fun mul(a: FloatArray, ao: Int, b: FloatArray, bo: Int, o: FloatArray, oo: Int) {
        val t = tmp.get()!!
        for (c in 0 until 4) {
            val x = b[bo + c * 4]; val y = b[bo + c * 4 + 1]; val z = b[bo + c * 4 + 2]; val w = b[bo + c * 4 + 3]
            for (r in 0 until 4) t[c * 4 + r] = a[ao + r] * x + a[ao + 4 + r] * y + a[ao + 8 + r] * z + a[ao + 12 + r] * w
        }
        System.arraycopy(t, 0, o, oo, 16)
    }
    fun mul(a: FloatArray, b: FloatArray, o: FloatArray) = mul(a, 0, b, 0, o, 0)

    /** Matriz a partir de translação t, rotação q (x,y,z,w) e escala s. */
    fun compose(t: FloatArray, ti: Int, q: FloatArray, qi: Int, s: FloatArray, si: Int, o: FloatArray, oo: Int = 0) {
        val x = q[qi]; val y = q[qi + 1]; val z = q[qi + 2]; val w = q[qi + 3]
        val x2 = x + x; val y2 = y + y; val z2 = z + z
        val xx = x * x2; val xy = x * y2; val xz = x * z2; val yy = y * y2; val yz = y * z2; val zz = z * z2
        val wx = w * x2; val wy = w * y2; val wz = w * z2
        val a = s[si]; val b = s[si + 1]; val c = s[si + 2]
        o[oo] = (1 - yy - zz) * a; o[oo + 1] = (xy + wz) * a; o[oo + 2] = (xz - wy) * a; o[oo + 3] = 0f
        o[oo + 4] = (xy - wz) * b; o[oo + 5] = (1 - xx - zz) * b; o[oo + 6] = (yz + wx) * b; o[oo + 7] = 0f
        o[oo + 8] = (xz + wy) * c; o[oo + 9] = (yz - wx) * c; o[oo + 10] = (1 - xx - yy) * c; o[oo + 11] = 0f
        o[oo + 12] = t[ti]; o[oo + 13] = t[ti + 1]; o[oo + 14] = t[ti + 2]; o[oo + 15] = 1f
    }

    fun perspective(fovy: Float, asp: Float, n: Float, f: Float, o: FloatArray) {
        val t = 1f / tan(fovy / 2f); o.fill(0f)
        o[0] = t / asp; o[5] = t; o[10] = (f + n) / (n - f); o[11] = -1f; o[14] = 2f * f * n / (n - f)
    }

    fun lookAt(ex: Float, ey: Float, ez: Float, cx: Float, cy: Float, cz: Float, o: FloatArray) {
        var zx = ex - cx; var zy = ey - cy; var zz = ez - cz
        var l = sqrt(zx * zx + zy * zy + zz * zz); if (l < 1e-6f) l = 1f
        zx /= l; zy /= l; zz /= l
        var xx = zz; var xz = -zx; l = sqrt(xx * xx + xz * xz); if (l < 1e-6f) l = 1f
        xx /= l; xz /= l
        val yx = zy * xz; val yy = zz * xx - zx * xz; val yz = -zy * xx
        o[0] = xx; o[1] = yx; o[2] = zx; o[3] = 0f
        o[4] = 0f; o[5] = yy; o[6] = zy; o[7] = 0f
        o[8] = xz; o[9] = yz; o[10] = zz; o[11] = 0f
        o[12] = -(xx * ex + xz * ez); o[13] = -(yx * ex + yy * ey + yz * ez); o[14] = -(zx * ex + zy * ey + zz * ez); o[15] = 1f
    }

    /** nlerp de quaternions com correção de hemisfério (suficiente a 30 fps e em transições curtas). */
    fun nlerp(a: FloatArray, ai: Int, b: FloatArray, bi: Int, t: Float, o: FloatArray, oi: Int) {
        var bx = b[bi]; var by = b[bi + 1]; var bz = b[bi + 2]; var bw = b[bi + 3]
        if (a[ai] * bx + a[ai + 1] * by + a[ai + 2] * bz + a[ai + 3] * bw < 0f) { bx = -bx; by = -by; bz = -bz; bw = -bw }
        val s = 1f - t
        val x = a[ai] * s + bx * t; val y = a[ai + 1] * s + by * t; val z = a[ai + 2] * s + bz * t; val w = a[ai + 3] * s + bw * t
        val l = sqrt(x * x + y * y + z * z + w * w).let { if (it < 1e-9f) 1f else it }
        o[oi] = x / l; o[oi + 1] = y / l; o[oi + 2] = z / l; o[oi + 3] = w / l
    }

    /** q = rotY(a) * q  (gira um quaternion em torno do eixo vertical do mundo). */
    fun preRotY(a: Float, q: FloatArray, qi: Int) {
        val s = sin(a / 2f); val c = cos(a / 2f)
        val x = q[qi]; val y = q[qi + 1]; val z = q[qi + 2]; val w = q[qi + 3]
        // (0,s,0,c) * (x,y,z,w)
        q[qi] = c * x + s * z
        q[qi + 1] = c * y + s * w
        q[qi + 2] = c * z - s * x
        q[qi + 3] = c * w - s * y
    }

    fun angDiff(a: Float, b: Float): Float = atan2(sin(a - b), cos(a - b))
    fun clamp(v: Float, a: Float, b: Float) = if (v < a) a else if (v > b) b else v
    fun lerp(a: Float, b: Float, t: Float) = a + (b - a) * t
    fun smooth(t: Float): Float { val x = clamp(t, 0f, 1f); return x * x * (3 - 2 * x) }
}
