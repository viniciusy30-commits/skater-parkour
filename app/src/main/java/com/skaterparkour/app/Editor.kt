package com.skaterparkour.app

import android.content.Context
import org.json.JSONObject
import kotlin.math.*

/** Uma linha do painel do editor: botões − e +, um botão de ação, um título ou uma fileira de cores. */
class EdRow(
    val label: String, val value: String = "", val minus: String? = null, val plus: String? = null,
    val action: String? = null, val on: Boolean = false, val colors: Boolean = false, val curColor: Int = 0
)

/** Texto que o editor mostra flutuando sobre um ponto do mundo (início, checkpoint, chegada, inimigos). */
class EdLabel(val x: Float, val y: Float, val z: Float, val text: String)

/** Tudo que a interface do editor precisa para se desenhar (o jogo publica; a interface só lê). */
class EdSnap(
    val tool: Int, val panel: Int, val title: String, val rows: List<EdRow>,
    val canUndo: Boolean, val canRedo: Boolean, val grab: Boolean, val hasSel: Boolean,
    val speed: String, val snap: String, val slot: Int, val mapName: String, val aim: String, val hint: String,
    val msg: String, val msgAt: Long, val labels: List<EdLabel>,
    val cx: Float, val cy: Float, val cz: Float, val yaw: Float, val pitch: Float, val fov: Float,
    val phase: Int = 0,
    /** contornos que a interface desenha por cima da tela: cx, cz, meia largura, meio comprimento, ângulo, topo, base, cor (0 verde, 1 vermelho, 2 dourado, 3 ciano) */
    val wire: List<FloatArray> = emptyList()
)

/**
 * Editor de mapas dentro do jogo: o mapa de verdade (com as peças como elas ficam no jogo) visto por uma câmera
 * que voa e atravessa tudo. A mira fica no centro da tela: COLOCAR põe a peça onde ela aponta, SELECIONAR pega uma
 * peça que já existe, PEGAR faz a peça seguir a mira até soltar. Tudo roda na linha do jogo (GL).
 */
class MapEditor(private val g: Game, private val ctx: Context, private val input: Input, private val hud: HudState) {
    companion object {
        val TOOLS = arrayOf("BLOCO", "PAREDE", "MURETA", "PILAR", "RAMPA", "BARRA", "ESCORREGA", "PISCINA", "CHECKPOINT", "INIMIGOS", "INÍCIO", "CHEGADA")
        /** peças que se marcam canto a canto (diagonal): bloco, parede, mureta, rampa, barra, escorrega, piscina */
        fun twoPoint(t: Int) = t in 0..2 || t in 4..7
        val STEPS = floatArrayOf(0.1f, 0.5f, 1f, 2f, 5f)
        val SNAPS = floatArrayOf(0f, 0.25f, 0.5f, 1f)
        val SPEEDS = floatArrayOf(6f, 14f, 3f, 30f)
        val SPEED_NAMES = arrayOf("normal", "rápida", "lenta", "turbo")
        const val FOV = 62f
        const val SEL_BLOCK = 0; const val SEL_CP = 1; const val SEL_SPAWN = 2; const val SEL_GOAL = 3; const val SEL_WAVE = 4
    }

    private var lv: LLevel = LevelStore.load(ctx)
    private var slot = LevelStore.slot(ctx)

    // câmera voadora
    private var cx = 0f; private var cy = 8f; private var cz = -60f
    private var yaw = 0f; private var pitch = -0.3f
    private var fx = 0f; private var fy = 0f; private var fz = 1f
    /** direção do raio em uso: a da mira (centro da tela) ou a do dedo, num toque para selecionar */
    private var rdx = 0f; private var rdy = 0f; private var rdz = 1f
    private var pvBlock: LBlock? = null; private var pvInfo = ""; private var grabOrig = FloatArray(4)
    private var speedI = 0

    // estado da edição
    private var tool = 0
    /** 1º canto já marcado (x, z, altura da base); null = ainda não marcou */
    private var corner: FloatArray? = null
    private val wire = ArrayList<FloatArray>()
    private fun normAng(a: Float): Float {
        var r = a; val tp = 2f * PI.toFloat()
        while (r > PI.toFloat()) r -= tp
        while (r <= -PI.toFloat()) r += tp
        return if (abs(r) < 0.004f) 0f else r
    }
    private fun isLine(t: Int) = t == K.PAREDE || t == K.MURETA
    private fun wireBlock(b: LBlock, col: Int) {
        if (b.ang != 0f && b.shape == 0 && isStackable(b)) { wire.add(floatArrayOf(b.x, b.z, b.w / 2f, b.d / 2f, b.ang, b.h, b.y0, col.toFloat())); return }
        for (q in boxesOf(b)) wire.add(floatArrayOf((q[0] + q[1]) / 2f, (q[2] + q[3]) / 2f, (q[1] - q[0]) / 2f, (q[3] - q[2]) / 2f, 0f, q[4], q[5], col.toFloat()))
    }
    private fun wireSpot(x: Float, y: Float, z: Float, r: Float, hgt: Float, col: Int) {
        wire.add(floatArrayOf(x, z, r, r, 0f, y + hgt, y, col.toFloat()))
    }
    private fun isTwo(t: Int) = twoPoint(t)
    private var selT = -1; private var selI = 0
    private var panel = 0   // 0 fechado, 1 peça selecionada, 2 peças, 3 mapa
    private var grab = false; private var grabbed: LBlock? = null; private var grabIdx = 0
    private var stepI = 1; private var snapI = 0
    private var curColor = K.CORES[0]; private var curTex = 0
    private var msg = ""; private var msgAt = 0L

    private val undo = ArrayList<String>(); private val redo = ArrayList<String>()
    private var lastKey = ""; private var lastSnapT = -9f

    private var dirty = false; private var lastBuild = -9f; private var saveAt = -1f
    private var ghostDirty = true; private val ghosts = ArrayList<Box>()
    private var forcePub = true; private var lastPub = -9f

    // ---------- início / fim ----------
    fun begin() {
        val s = lv.spawn
        cx = s.x; cy = 7f; cz = s.z - 12f; yaw = s.yaw; pitch = -0.3f
        rebuild()
        say("Voe com o analógico • arraste para olhar • COLOCAR põe a peça onde a mira aponta")
        publish()
    }

    fun saveNow() { if (!grab) LevelStore.save(ctx, lv, slot) }

    private fun say(s: String) { msg = s; msgAt = System.currentTimeMillis() }
    private fun fmt(v: Float) = "%.2f".format(v).trimEnd('0').trimEnd('.').trimEnd(',')
    private fun r2(v: Float) = Math.round(v * 100f) / 100f
    private fun snapV(v: Float): Float { val s = SNAPS[snapI]; return if (s <= 0f) v else Math.round(v / s) * s }

    // ---------- passo do jogo ----------
    fun step(dt: Float) {
        while (true) {
            val c = hud.edCmds.poll() ?: break
            try { exec(c) } catch (_: Throwable) {}
            if (g.ed !== this) return
        }
        // olhar e voar
        yaw -= input.camDX * 0.005f; input.camDX = 0f
        pitch = M.clamp(pitch - input.camDY * 0.004f, -1.5f, 1.5f); input.camDY = 0f
        val cp = cos(pitch)
        fx = sin(yaw) * cp; fy = sin(pitch); fz = cos(yaw) * cp
        rdx = fx; rdy = fy; rdz = fz
        val rx = -cos(yaw); val rz = sin(yaw)
        val sp = SPEEDS[speedI]
        val sy = input.stickY; val sx = input.stickX
        val flat = pitch < -1.0f
        val ffx = if (flat) sin(yaw) else fx; val ffy = if (flat) 0f else fy; val ffz = if (flat) cos(yaw) else fz
        cx += (ffx * sy + rx * sx) * sp * dt
        cy += ffy * sy * sp * dt
        cz += (ffz * sy + rz * sx) * sp * dt
        if (input.held[Btn.PULAR.ordinal]) cy += sp * 0.7f * dt
        if (input.held[Btn.AGACHAR.ordinal]) cy -= sp * 0.7f * dt
        cy = M.clamp(cy, 0.2f, 120f); cx = M.clamp(cx, -400f, 400f); cz = M.clamp(cz, -400f, 400f)
        g.cam[0] = cx; g.cam[1] = cy; g.cam[2] = cz; g.cam[3] = cx + fx; g.cam[4] = cy + fy; g.cam[5] = cz + fz
        g.fov = FOV; g.bodyX = cx; g.bodyZ = cz

        // a peça pegada segue a mira
        if (grab) moveSelTo(aimPoint())
        fixSel()
        if (grab || selT < 0) ghostDirty = true
        if (dirty && g.t - lastBuild > 0.12f) rebuild()
        if (ghostDirty) refreshGhosts()
        if (!grab && saveAt >= 0f && g.t >= saveAt) { saveAt = -1f; LevelStore.save(ctx, lv, slot) }
        if (forcePub || g.t - lastPub > 0.05f) publish()
    }

    private fun fixSel() {
        val ok = when (selT) {
            SEL_BLOCK -> if (grab) grabbed != null else selI in lv.blocks.indices
            SEL_CP -> selI in lv.cps.indices
            SEL_SPAWN -> true
            SEL_GOAL -> lv.goal != null
            SEL_WAVE -> selI in lv.waves.indices
            else -> true
        }
        if (!ok) { selT = -1; grab = false; grabbed = null; ghostDirty = true }
        if (selT < 0 && panel == 1) panel = 0
    }

    private fun touch() { dirty = true; saveAt = g.t + 1f; ghostDirty = true }

    /** refaz o mapa do jogo a partir dos dados do editor (as peças ficam como serão no jogo) */
    private fun rebuild() {
        val c = Course(false, 2, lv)
        g.course = c; g.courseVer++
        Arena.boxes = c.boxes; Arena.ramps = c.ramps; Arena.pools = c.pools; Arena.hills = c.hills
        ghosts.clear(); ghostDirty = true; lastBuild = g.t; dirty = false
    }

    // ---------- desfazer ----------
    private fun snap(key: String = "") {
        if (key.isNotEmpty() && key == lastKey && g.t - lastSnapT < 1.2f) { lastSnapT = g.t; return }
        lastKey = key; lastSnapT = g.t
        undo.add(lv.toJson().toString()); if (undo.size > 40) undo.removeAt(0)
        redo.clear()
    }

    private fun restore(s: String) { corner = null; lv = LLevel.fromJson(JSONObject(s)); selT = -1; panel = if (panel == 1) 0 else panel; touch() }

    private fun doUndo() {
        dropIfGrab()
        if (undo.isEmpty()) { say("nada para desfazer"); return }
        redo.add(lv.toJson().toString()); restore(undo.removeAt(undo.size - 1)); lastKey = ""; say("desfeito")
    }

    private fun doRedo() {
        dropIfGrab()
        if (redo.isEmpty()) { say("nada para refazer"); return }
        undo.add(lv.toJson().toString()); restore(redo.removeAt(redo.size - 1)); lastKey = ""; say("refeito")
    }

    // ---------- raio da mira ----------
    private class EdHit(val t: Float, val nx: Float, val ny: Float, val nz: Float, val kind: Int, val idx: Int)

    /** entrada do raio da câmera numa caixa: devolve t e a normal da face, ou null (também se a câmera está dentro) */
    private fun rayBox(x0: Float, x1: Float, y0: Float, y1: Float, z0: Float, z1: Float): FloatArray? {
        var tmin = 0f; var tmax = 1e9f; var nx = 0f; var ny = 0f; var nz = 0f
        val o = floatArrayOf(cx, cy, cz); val d = floatArrayOf(rdx, rdy, rdz)
        val lo = floatArrayOf(x0, y0, z0); val hi = floatArrayOf(x1, y1, z1)
        for (a in 0..2) {
            if (abs(d[a]) < 1e-6f) { if (o[a] < lo[a] || o[a] > hi[a]) return null; continue }
            var t1 = (lo[a] - o[a]) / d[a]; var t2 = (hi[a] - o[a]) / d[a]
            var s = -1f
            if (t1 > t2) { val tt = t1; t1 = t2; t2 = tt; s = 1f }
            if (t1 > tmin) { tmin = t1; nx = 0f; ny = 0f; nz = 0f; when (a) { 0 -> nx = s; 1 -> ny = s; else -> nz = s } }
            if (t2 < tmax) tmax = t2
            if (tmin > tmax) return null
        }
        if (tmin <= 0f) return null
        return floatArrayOf(tmin, nx, ny, nz)
    }

    /** caixas de uma peça: x0, x1, z0, z1, topo, base (as formas em L, escada e sala dão várias) */
    private fun boxesOf(b: LBlock): List<FloatArray> {
        val hw = b.w / 2f; val hd = b.d / 2f
        return when (b.kind) {
            K.RAMPA -> listOf(floatArrayOf(b.x - hw, b.x + hw, b.z - b.h / 2f, b.z + b.h / 2f, b.h, 0f))
            K.BARRA -> listOf(floatArrayOf(b.x - hw, b.x + hw, b.z - 0.35f, b.z + 0.35f, b.h + 0.2f, b.h - 0.6f))
            K.ESCORREGA -> listOf(floatArrayOf(b.x - hw, b.x + hw, b.z - hd, b.z + hd, 0.5f, 0f))
            K.PISCINA -> listOf(floatArrayOf(b.x - hw, b.x + hw, b.z - hd, b.z + hd, 0.4f, -0.3f))
            else -> b.parts()
        }
    }

    private fun isSurface(b: LBlock) = b.kind == K.BLOCO || b.kind == K.PAREDE || b.kind == K.MURETA || b.kind == K.PILAR || b.kind == K.RAMPA

    /** o que a mira acerta primeiro. [pick] = qualquer coisa que dá para selecionar; senão só superfícies onde se pode pôr peças */
    private fun cast(pick: Boolean): EdHit? {
        var bt = 1e9f; var bh: EdHit? = null
        fun tryHit(a: FloatArray?, kind: Int, idx: Int) {
            if (a != null && a[0] < 160f && a[0] < bt) { bt = a[0]; bh = EdHit(a[0], a[1], a[2], a[3], kind, idx) }
        }
        if (!pick && rdy < -1e-4f && cy > 0f) tryHit(floatArrayOf(-cy / rdy, 0f, 1f, 0f), 0, -1)
        for ((i, b) in lv.blocks.withIndex()) {
            if (!pick && !isSurface(b)) continue
            for (p in boxesOf(b)) tryHit(rayBox(p[0], p[1], p[5], p[4], p[2], p[3]), 0, i)
        }
        if (pick) {
            for ((i, c) in lv.cps.withIndex()) tryHit(rayBox(c.x - 1.4f, c.x + 1.4f, c.y, c.y + 4f, c.z - 1.4f, c.z + 1.4f), 1, i)
            val s = lv.spawn; tryHit(rayBox(s.x - 1.4f, s.x + 1.4f, s.y, s.y + 4f, s.z - 1.4f, s.z + 1.4f), 2, 0)
            lv.goal?.let { gl -> tryHit(rayBox(gl.x - 1.6f, gl.x + 1.6f, gl.y, gl.y + 4.5f, gl.z - 1.6f, gl.z + 1.6f), 3, 0) }
            for ((i, w) in lv.waves.withIndex()) tryHit(rayBox(w.x - 1.3f, w.x + 1.3f, w.y, w.y + 6f, w.z - 1.3f, w.z + 1.3f), 4, i)
        }
        return bh
    }

    /** ponto onde a mira toca o mundo: x, y, z e a normal da face (nx, ny, nz); sem acerto, 12 m à frente no chão */
    private fun aimPoint(): FloatArray {
        val h = cast(false)
        if (h != null) return floatArrayOf(cx + rdx * h.t, cy + rdy * h.t, cz + rdz * h.t, h.nx, h.ny, h.nz)
        val l = hypot(fx, fz).coerceAtLeast(0.001f)
        return floatArrayOf(cx + fx / l * 12f, 0f, cz + fz / l * 12f, 0f, 1f, 0f)
    }

    // ---------- peças ----------
    private fun newBlock(kind: Int): LBlock {
        val b = when (kind) {
            K.BLOCO -> LBlock(kind, 0f, 0f, 4f, 4f, 1.7f, 0f)
            K.PAREDE -> LBlock(kind, 0f, 0f, 8f, 0.6f, 4f, 0f)
            K.MURETA -> LBlock(kind, 0f, 0f, 4f, 0.3f, Arena.LOW, 0f)
            K.PILAR -> LBlock(kind, 0f, 0f, 1.2f, 1.2f, 4f, 0f)
            K.RAMPA -> LBlock(kind, 0f, 0f, 5f, 1.7f, 1.7f, 0f)
            K.BARRA -> LBlock(kind, 0f, 0f, 5f, 0.2f, Bar.HEIGHT, 0f)
            K.ESCORREGA -> LBlock(kind, 0f, 0f, 4f, 8f, 1f, 0f)
            else -> LBlock(K.PISCINA, 0f, 0f, 10f, 14f, 2f, 0f)
        }
        b.color = curColor; b.tex = curTex
        return b
    }

    /** monta a peça que ocupa o retângulo entre o 1º canto [c] e o ponto [a] (a diagonal) */
    private fun rectBlock(kind: Int, c: FloatArray, a: FloatArray): LBlock {
        val b = newBlock(kind)
        if (isLine(kind)) {
            val ex = snapV(a[0]); val ez = snapV(a[2])
            val ddx = ex - c[0]; val ddz = ez - c[1]
            val len = hypot(ddx, ddz)
            if (len >= 0.5f) {
                b.w = r2(len); b.x = r2(c[0] + ddx / 2f); b.z = r2(c[1] + ddz / 2f)
                b.ang = normAng(atan2(ddz, ddx))
                if (abs(sin(b.ang)) < 0.05f) b.ang = 0f
            } else { b.x = c[0]; b.z = c[1] }
            if (isStackable(b)) { val hgt = b.h - b.y0; b.y0 = max(0f, c[2]); b.h = b.y0 + hgt }
            return b
        }
        val x0 = snapV(min(c[0], a[0])); val x1 = snapV(max(c[0], a[0]))
        val z0 = snapV(min(c[1], a[2])); val z1 = snapV(max(c[1], a[2]))
        val dx = x1 - x0; val dz = z1 - z0
        if (dx >= 0.3f) { b.w = r2(dx); b.x = r2((x0 + x1) / 2f) } else b.x = x0
        if (dz >= 0.3f) b.z = r2((z0 + z1) / 2f) else b.z = z0
        when (kind) {
            K.RAMPA -> { if (dz >= 0.3f) { b.h = r2(dz); b.d = b.h } }
            K.BARRA -> {}
            else -> if (dz >= 0.3f) b.d = r2(dz)
        }
        if (isStackable(b)) { val hgt = b.h - b.y0; b.y0 = max(0f, c[2]); b.h = b.y0 + hgt }
        return b
    }

    private fun isStackable(b: LBlock) = b.kind == K.BLOCO || b.kind == K.PAREDE || b.kind == K.MURETA || b.kind == K.PILAR

    /** põe a peça onde a mira aponta: em cima do que tocou, ou encostada na lateral */
    private fun setOn(b: LBlock, a: FloatArray) {
        val hgt = b.h - b.y0
        var x = a[0]; var z = a[2]; var base = 0f
        if (a[4] > 0.5f) { if (isStackable(b)) base = snapV(a[1]) }
        else if (abs(a[4]) <= 0.5f) { x += a[3] * b.w / 2f; z += a[5] * b.d / 2f }
        b.x = snapV(x); b.z = snapV(z)
        if (isStackable(b)) { b.y0 = max(0f, base); b.h = b.y0 + hgt }
    }

    private fun selBlock(): LBlock? = if (selT == SEL_BLOCK) (if (grab) grabbed else lv.blocks.getOrNull(selI)) else null
    private fun selWave(): LWave? = if (selT == SEL_WAVE) lv.waves.getOrNull(selI) else null
    private fun selPoint(): LPoint? = when (selT) { SEL_CP -> lv.cps.getOrNull(selI); SEL_SPAWN -> lv.spawn; SEL_GOAL -> lv.goal; else -> null }

    private fun moveSelTo(a: FloatArray) {
        selBlock()?.let { setOn(it, a); return }
        val y = if (a[4] > 0.5f) max(0f, r2(a[1])) else 0f
        selPoint()?.let { it.x = snapV(a[0]); it.z = snapV(a[2]); it.y = y; return }
        selWave()?.let { it.x = snapV(a[0]); it.z = snapV(a[2]); it.y = y }
    }

    private fun selName(): String = when (selT) {
        SEL_BLOCK -> selBlock()?.let { K.NOMES[it.kind.coerceIn(0, K.NOMES.size - 1)] } ?: "PEÇA"
        SEL_CP -> "CHECKPOINT ${selI + 1}"
        SEL_SPAWN -> "INÍCIO (nasce aqui)"
        SEL_GOAL -> "CHEGADA"
        SEL_WAVE -> "INIMIGOS"
        else -> ""
    }

    // ---------- marcas 3D (fantasmas) ----------
    private fun gbox(x0: Float, x1: Float, z0: Float, z1: Float, top: Float, base: Float, style: Int = 8) {
        if (x1 - x0 < 0.01f || z1 - z0 < 0.01f || top - base < 0.01f) return
        val b = Box(x0, x1, z0, z1, top, base, style, auto = false, solid = false)
        b.ghost = true; b.dyn = true; b.see = true
        ghosts.add(b)
    }

    private fun pillar(x: Float, y: Float, z: Float, hgt: Float, hw: Float = 0.15f, st: Int = 8) = gbox(x - hw, x + hw, z - hw, z + hw, y + hgt, y, st)
    private fun disc(x: Float, y: Float, z: Float, r: Float, st: Int = 8) = gbox(x - r, x + r, z - r, z + r, y + 0.12f, y, st)
    /** focinho: marca para que lado o personagem olha ao nascer */
    private fun nose(x: Float, y: Float, z: Float, yw: Float, st: Int) {
        val nx = x + sin(yw) * 1.7f; val nz = z + cos(yw) * 1.7f
        gbox(nx - 0.3f, nx + 0.3f, nz - 0.3f, nz + 0.3f, y + 0.9f, y + 0.1f, st)
    }


    /** a peça nova encosta em outra? (só aviso: a prévia fica vermelha) */
    private fun overlaps(b: LBlock): Boolean {
        if (!isSurface(b)) return false
        for (o in lv.blocks) {
            if (o === b || !isSurface(o)) continue
            for (p in boxesOf(b)) for (q in boxesOf(o)) {
                val ox = min(p[1], q[1]) - max(p[0], q[0]); val oz = min(p[3], q[3]) - max(p[2], q[2]); val oy = min(p[4], q[4]) - max(p[5], q[5])
                if (ox > 0.05f && oz > 0.05f && oy > 0.05f) return true
            }
        }
        return false
    }

    private fun refreshGhosts() {
        ghostDirty = false
        wire.clear()
        val bl = g.course.boxes
        if (ghosts.isNotEmpty()) bl.removeAll(ghosts.toSet())
        ghosts.clear()
        for (w in lv.waves) { disc(w.x, w.y, w.z, w.r); pillar(w.x, w.y, w.z, 6f) }
        for (c in lv.cps) { pillar(c.x, c.y, c.z, 5f); nose(c.x, c.y, c.z, c.yaw, 8) }
        // o início (onde o personagem nasce) fica verde e com o focinho virado para onde ele olha
        val sp = lv.spawn
        disc(sp.x, sp.y, sp.z, 1.5f, 22); pillar(sp.x, sp.y, sp.z, 5f, 0.15f, 22); nose(sp.x, sp.y, sp.z, sp.yaw, 22)
        lv.goal?.let { gl -> disc(gl.x, gl.y, gl.z, lv.goalR); pillar(gl.x, gl.y, gl.z, 6f) }
        // seleção: contorno amarelo um pouco maior que a peça
        val e = 0.06f
        selBlock()?.let { b ->
            for (p in boxesOf(b)) gbox(p[0] - e, p[1] + e, p[2] - e, p[3] + e, p[4] + e, p[5] - e, if (grab) (if (overlaps(b)) 23 else 22) else 24)
            wireBlock(b, if (grab) (if (overlaps(b)) 1 else 0) else 2)
        }
        selPoint()?.let { wireSpot(it.x, it.y, it.z, 1.4f, 5.4f, 2) }
        selWave()?.let { wireSpot(it.x, it.y, it.z, 1.3f, 6.4f, 2) }

        selPoint()?.let { pillar(it.x, it.y - 0.05f, it.z, 5.4f, 0.7f, 24) }
        selWave()?.let { pillar(it.x, it.y - 0.05f, it.z, 6.4f, 0.7f, 24) }
        // prévia ao vivo: onde a peça nova vai ficar (sempre que nada está selecionado)
        pvBlock = null; pvInfo = ""
        if (!grab && selT < 0) {
            val a = aimPoint()
            val y = if (a[4] > 0.5f) max(0f, r2(a[1])) else 0f
            val cn = corner
            // marcador da mira: um fio vertical onde o ponto cai
            pillar(a[0], a[1], a[2], 2.5f, 0.08f, 22)
            disc(a[0], a[1], a[2], 0.35f, 22)
            if (cn != null) { pillar(cn[0], cn[2], cn[1], 3.5f, 0.12f, 24); disc(cn[0], cn[2], cn[1], 0.5f, 24); wireSpot(cn[0], cn[2], cn[1], 0.4f, 3f, 3) }
            wireSpot(a[0], a[1], a[2], 0.25f, 2f, 3)
            if (tool in 0..7) {
                val b = if (isTwo(tool) && cn != null) rectBlock(tool, cn, a) else newBlock(tool).also { setOn(it, a) }
                pvBlock = b
                val st = if (overlaps(b)) 23 else 22
                for (p in boxesOf(b)) gbox(p[0], p[1], p[2], p[3], p[4], p[5], st)
                wireBlock(b, if (st == 23) 1 else 0)
                pvInfo = "${TOOLS[tool]}  largura ${fmt(b.w)}  comprimento ${fmt(b.d)}  altura ${fmt(b.h - b.y0)}" +
                    (if (b.ang != 0f) "  ângulo ${Math.round(Math.toDegrees(b.ang.toDouble())).toInt()}°" else "")
            } else {
                val x = snapV(a[0]); val z = snapV(a[2])
                when (tool) {
                    8, 10 -> { disc(x, y, z, 1.5f, 22); pillar(x, y, z, 5f, 0.15f, 22); nose(x, y, z, yaw, 22); wireSpot(x, y, z, 1.5f, 4f, 0) }
                    9 -> { disc(x, y, z, 8f, 22); pillar(x, y, z, 6f, 0.15f, 22); wireSpot(x, y, z, 8f, 0.4f, 0) }
                    else -> { disc(x, y, z, lv.goalR, 22); pillar(x, y, z, 6f, 0.15f, 22); wireSpot(x, y, z, lv.goalR, 4f, 0) }
                }
                pvInfo = "${TOOLS[tool]}   x ${fmt(r2(x))}  z ${fmt(r2(z))}  alt ${fmt(y)}"
            }
        }
        bl.addAll(ghosts)
    }

    // ---------- comandos vindos da interface ----------
    private fun dropIfGrab() { if (grab) drop() }

    private fun drop() {
        if (!grab) return
        val b = grabbed
        if (selT == SEL_BLOCK && b != null) {
            val at = min(grabIdx, lv.blocks.size)
            lv.blocks.add(at, b); selI = at
        }
        grab = false; grabbed = null
        touch(); say("solto")
    }

    private fun toggleGrab() {
        if (grab) { drop(); return }
        if (selT < 0) { say("selecione uma peça primeiro"); return }
        snap()
        selBlock()?.let { grabOrig = floatArrayOf(it.x, it.z, it.y0, it.h) }
        (selPoint() ?: selWave()?.let { LPoint(it.x, it.z, it.y) })?.let { grabOrig = floatArrayOf(it.x, it.z, it.y, 0f) }
        if (selT == SEL_BLOCK) {
            if (selI !in lv.blocks.indices) return
            grabIdx = selI; grabbed = lv.blocks.removeAt(selI)
        }
        grab = true; panel = 0; dirty = true; ghostDirty = true
        say("voe: a prévia verde mostra onde vai ficar")
    }

    private fun place() {
        if (grab) { drop(); return }
        val a = aimPoint()
        if (isTwo(tool)) {
            val cn = corner
            if (cn == null) {
                val base = if (a[4] > 0.5f) max(0f, r2(snapV(a[1]))) else 0f
                corner = floatArrayOf(snapV(a[0]), snapV(a[2]), base); ghostDirty = true
                say("1º canto marcado • agora aponte o canto oposto"); return
            }
            snap()
            val nb = rectBlock(tool, cn, a); lv.blocks.add(nb); corner = null
            selT = SEL_BLOCK; selI = lv.blocks.size - 1; panel = 1
            touch(); say(TOOLS[tool] + " criado • ajuste as medidas no painel"); return
        }
        snap()
        val y = if (a[4] > 0.5f) max(0f, r2(a[1])) else 0f
        when (tool) {
            in 0..7 -> { val b = newBlock(tool); setOn(b, a); lv.blocks.add(b) }

            8 -> lv.cps.add(LPoint(snapV(a[0]), snapV(a[2]), y, yaw))
            9 -> lv.waves.add(LWave(snapV(a[0]), snapV(a[2]), y, 8f, false, arrayListOf(intArrayOf(2, 0))))
            10 -> lv.spawn = LPoint(snapV(a[0]), snapV(a[2]), y, yaw)
            else -> lv.goal = LPoint(snapV(a[0]), snapV(a[2]), y, 0f)
        }
        touch(); say(if (tool == 10) "início colocado: o personagem nasce aqui" else TOOLS[tool] + " colocado • toque nele para ajustar")
    }

    /** toque na tela: seleciona a peça sob o dedo (nx, ny em -1..1; asp = largura / altura); sem peça ali, tira a seleção */
    private fun tapAt(nx: Float, ny: Float, asp: Float) {
        if (grab || corner != null) return
        val th = tan(FOV * PI.toFloat() / 360f)
        val rx = -cos(yaw); val rz = sin(yaw)
        val ux = -rz * fy; val uy = rz * fx - rx * fz; val uz = rx * fy
        var dx = fx + rx * nx * th * asp + ux * ny * th
        var dy = fy + uy * ny * th
        var dz = fz + rz * nx * th * asp + uz * ny * th
        val l = sqrt(dx * dx + dy * dy + dz * dz).coerceAtLeast(0.0001f); dx /= l; dy /= l; dz /= l
        rdx = dx; rdy = dy; rdz = dz
        val h = cast(true)
        rdx = fx; rdy = fy; rdz = fz
        if (h == null) { if (selT >= 0) { selT = -1; ghostDirty = true; say("seleção limpa") }; return }
        selT = when (h.kind) { 0 -> SEL_BLOCK; 1 -> SEL_CP; 2 -> SEL_SPAWN; 3 -> SEL_GOAL; else -> SEL_WAVE }
        selI = max(0, h.idx); ghostDirty = true; panel = 1

        say(selName() + " selecionado")
    }

    private fun cancelGrab() {
        if (!grab) return
        val o = grabOrig
        selBlock()?.let { it.x = o[0]; it.z = o[1]; it.y0 = o[2]; it.h = o[3] }
        selPoint()?.let { it.x = o[0]; it.z = o[1]; it.y = o[2] }
        selWave()?.let { it.x = o[0]; it.z = o[1]; it.y = o[2] }
        if (undo.isNotEmpty()) undo.removeAt(undo.size - 1)
        drop(); say("movimento cancelado")
    }

    private fun deleteSel() {
        when (selT) {
            SEL_BLOCK -> { snap(); if (grab) { grab = false; grabbed = null } else lv.blocks.removeAt(selI) }
            SEL_CP -> { snap(); lv.cps.removeAt(selI) }
            SEL_WAVE -> { snap(); lv.waves.removeAt(selI) }
            SEL_GOAL -> { snap(); lv.goal = null }
            SEL_SPAWN -> { say("o início não pode ser apagado: mova-o"); return }
            else -> return
        }
        selT = -1; panel = 0; touch(); say("apagado")
    }

    private fun duplicateSel() {
        when (selT) {
            SEL_BLOCK -> { val b = selBlock() ?: return; snap(); val c = b.copy(); c.x += b.w + 0.5f; lv.blocks.add(c); selI = lv.blocks.size - 1 }
            SEL_CP -> { val p = lv.cps.getOrNull(selI) ?: return; snap(); lv.cps.add(LPoint(p.x, p.z + 4f, p.y, p.yaw)); selI = lv.cps.size - 1 }
            SEL_WAVE -> { val w = selWave() ?: return; snap(); val c = w.copy(); c.x += w.r * 2f + 1f; lv.waves.add(c); selI = lv.waves.size - 1 }
            else -> { say("esta peça não se duplica"); return }
        }
        touch(); say("duplicado")
    }

    private fun cycleColor(i: Int) {
        val b = selBlock() ?: return
        snap(); b.color = K.CORES[i.coerceIn(0, K.CORES.size - 1)]; curColor = b.color; touch()
    }

    private fun adjust(key: String, dir: Float) {
        val st = STEPS[stepI]
        snap("adj:$key:$selT:$selI")
        val b = selBlock()
        if (b != null) {
            when (key) {
                "w" -> b.w = max(0.1f, r2(b.w + dir * st))
                "d" -> b.d = max(0.1f, r2(b.d + dir * st))
                "h" -> { val hs = max(0.1f, r2(b.h - b.y0 + dir * st)); b.h = b.y0 + hs; if (b.kind == K.RAMPA) b.d = b.h }
                "e" -> { val hs = b.h - b.y0; b.y0 = max(0f, r2(b.y0 + dir * st)); b.h = b.y0 + hs }
                "x" -> b.x = r2(b.x + dir * st)
                "z" -> b.z = r2(b.z + dir * st)
                "ang" -> if (isStackable(b)) b.ang = normAng(b.ang + dir * 0.0872665f)
            }
            touch(); return
        }
        val w = selWave()
        if (w != null) {
            when {
                key == "x" -> w.x = r2(w.x + dir * st)
                key == "z" -> w.z = r2(w.z + dir * st)
                key == "y" -> w.y = max(0f, r2(w.y + dir * st))
                key == "r" -> w.r = max(2f, r2(w.r + dir * st))
                key == "rounds" -> if (dir > 0f) { if (w.rounds.size < 5) w.rounds.add(intArrayOf(2, 0)) } else if (w.rounds.size > 1) w.rounds.removeAt(w.rounds.size - 1)
                key.startsWith("ws") || key.startsWith("wb") -> {
                    val i = key.substring(2).toIntOrNull() ?: return
                    val q = w.rounds.getOrNull(i) ?: return
                    val k = if (key.startsWith("ws")) 0 else 1
                    val nv = (q[k] + dir.toInt()).coerceIn(0, Game.MAX_E)
                    val other = q[1 - k]
                    if (nv + other <= Game.MAX_E) q[k] = nv
                }
            }
            touch(); return
        }
        val p = selPoint() ?: return
        when (key) {
            "x" -> p.x = r2(p.x + dir * st)
            "z" -> p.z = r2(p.z + dir * st)
            "y" -> p.y = max(0f, r2(p.y + dir * st))
            "yaw" -> p.yaw += dir * (PI.toFloat() / 12f)
            "r" -> lv.goalR = max(1.5f, r2(lv.goalR + dir * st))
        }
        touch()
    }

    private fun exec(c: String) {
        forcePub = true
        when {
            c == "place" -> place()
            c.startsWith("tap:") -> { val q = c.split(":"); if (q.size >= 4) tapAt(q[1].toFloatOrNull() ?: 0f, q[2].toFloatOrNull() ?: 0f, q[3].toFloatOrNull() ?: 1.7f) }
            c == "cancel" -> if (corner != null) { corner = null; ghostDirty = true; say("canto cancelado") } else cancelGrab()
            c == "top" -> { pitch = -1.45f; cy = max(cy, 35f); panel = 0; say("vista de cima: aponte e marque os cantos") }
            c == "facecam" -> selPoint()?.let { snap(); it.yaw = yaw; touch(); say("o personagem vai olhar para onde você olha") }
            c == "gospawn" -> { cx = lv.spawn.x; cy = lv.spawn.y + 7f; cz = lv.spawn.z - 12f; yaw = lv.spawn.yaw; pitch = -0.3f; panel = 0 }
            c == "grab" -> toggleGrab()
            c == "adjust" -> panel = if (panel == 1) 0 else if (selT >= 0) 1 else 0
            c == "close" -> { dropIfGrab(); selT = -1; panel = 0; ghostDirty = true }
            c == "x" -> panel = 0
            c == "pal" -> panel = if (panel == 2) 0 else 2
            c == "menu" -> panel = if (panel == 3) 0 else 3
            c == "back" -> { if (grab) drop() else if (panel != 0) panel = 0 else if (selT >= 0) { selT = -1; ghostDirty = true } else panel = 3 }
            c == "tool+" -> { corner = null; tool = (tool + 1) % TOOLS.size }
            c == "tool-" -> { corner = null; tool = (tool + TOOLS.size - 1) % TOOLS.size }
            c.startsWith("tool:") -> { corner = null; tool = c.substring(5).toIntOrNull()?.coerceIn(0, TOOLS.size - 1) ?: tool; panel = 0; say("peça: " + TOOLS[tool]) }
            c == "undo" -> doUndo()
            c == "redo" -> doRedo()
            c == "del" -> deleteSel()
            c == "dup" -> duplicateSel()
            c == "rot" -> selBlock()?.let { b ->
                snap()
                if (b.ang != 0f && b.shape == 0 && isStackable(b)) b.ang = normAng(b.ang + PI.toFloat() / 2f)
                else {
                    b.rot = (b.rot + 1) and 3
                    if (b.shape == 0 && b.kind != K.RAMPA && b.kind != K.BARRA) { val t = b.w; b.w = b.d; b.d = t }
                }
                touch()
            }
            c == "shape" -> selBlock()?.let { b -> if (b.hasShape()) { snap(); b.shape = (b.shape + 1) % K.FORMAS.size; touch() } }
            c == "tex" -> selBlock()?.let { b -> snap(); b.tex = (b.tex + 1) % K.TEXTURAS.size; curTex = b.tex; touch() }
            c.startsWith("col:") -> cycleColor(c.substring(4).toIntOrNull() ?: 0)
            c == "wlock" -> selWave()?.let { w -> snap(); w.lock = !w.lock; touch() }
            c.startsWith("adj:") -> { val p = c.split(":"); if (p.size >= 3) adjust(p[1], p[2].toFloatOrNull() ?: 0f) }
            c == "stepsz" -> stepI = (stepI + 1) % STEPS.size
            c == "snapg" -> { snapI = (snapI + 1) % SNAPS.size; say(if (SNAPS[snapI] <= 0f) "posição livre" else "grade de " + fmt(SNAPS[snapI]) + " m") }
            c == "spd" -> { speedI = (speedI + 1) % SPEEDS.size; say("câmera " + SPEED_NAMES[speedI]) }
            c == "floor" -> { dropIfGrab(); snap(); lv.floor = 1 - lv.floor; touch() }
            c == "border" -> { dropIfGrab(); snap(); lv.border = !lv.border; touch() }
            c.startsWith("map:") -> { dropIfGrab(); val p = c.split(":"); snap("map" + p[1]); val d = (p.getOrNull(2)?.toFloatOrNull() ?: 0f) * 10f
                if (p[1] == "w") lv.sizeW = M.clamp(lv.sizeW + d, 20f, 400f) else lv.sizeD = M.clamp(lv.sizeD + d, 20f, 400f); touch() }
            c.startsWith("wc:") -> { dropIfGrab(); snap(); lv.wallColor = K.CORES[(c.substring(3).toIntOrNull() ?: 0).coerceIn(0, K.CORES.size - 1)]; touch() }
            c.startsWith("name:") -> { snap(); lv.name = c.substring(5).trim().take(30).ifEmpty { "Meu mapa" }; touch() }
            c == "slot" -> {
                dropIfGrab(); LevelStore.save(ctx, lv, slot)
                slot = slot % 3 + 1; LevelStore.setSlot(ctx, slot)
                lv = LevelStore.load(ctx, slot); undo.clear(); redo.clear(); selT = -1; panel = 3; touch(); saveAt = -1f
                say("espaço $slot: " + lv.name)
            }
            c == "save" -> { dropIfGrab(); LevelStore.save(ctx, lv, slot); say("mapa salvo no espaço $slot") }
            c == "clear" -> { dropIfGrab(); snap(); val n = LLevel(); n.name = lv.name; lv = n; selT = -1; panel = 0; touch(); say("mapa limpo (dá para desfazer)") }
            c == "sample" -> { dropIfGrab(); snap(); lv = LevelStore.sample(); selT = -1; panel = 0; touch(); say("mapa de exemplo carregado (dá para desfazer)") }
            c == "play" -> { dropIfGrab(); LevelStore.save(ctx, lv, slot); g.stopEditor(); g.openCustom(LLevel.copyOf(lv)) }
            c == "exit" -> { dropIfGrab(); LevelStore.save(ctx, lv, slot); g.stopEditor(); g.openParkour(false) }
        }
    }

    // ---------- painel ----------
    private fun st(label: String, value: String, key: String) = EdRow(label, value, "adj:$key:-1", "adj:$key:1")
    private fun act(label: String, cmd: String, value: String = "", on: Boolean = false) = EdRow(label, value, action = cmd, on = on)

    private fun rows(): List<EdRow> {
        val out = ArrayList<EdRow>()
        when (panel) {
            1 -> {
                out.add(EdRow("PASSO DOS BOTÕES", fmt(STEPS[stepI]) + " m", action = "stepsz"))
                val b = selBlock()
                val w = selWave()
                val p = selPoint()
                if (b != null) {
                    out.add(EdRow("MEDIDAS"))
                    out.add(st("Largura", fmt(b.w), "w"))
                    if (b.kind != K.RAMPA && b.kind != K.BARRA) out.add(st("Comprimento", fmt(b.d), "d"))
                    if (b.kind != K.ESCORREGA) out.add(st(if (b.kind == K.PISCINA) "Fundo da água" else "Altura", fmt(b.h - b.y0), "h"))
                    if (b.kind != K.RAMPA && b.kind != K.BARRA) out.add(act("Girar 90°", "rot"))
                    if (isStackable(b) && b.shape == 0) out.add(st("Ângulo livre", "${Math.round(Math.toDegrees(b.ang.toDouble())).toInt()}°", "ang"))
                    if (isStackable(b)) out.add(st("Elevação (do chão)", fmt(b.y0), "e"))
                    out.add(EdRow("POSIÇÃO"))
                    out.add(st("Posição X", fmt(b.x), "x")); out.add(st("Posição Z", fmt(b.z), "z"))
                    out.add(EdRow("APARÊNCIA"))
                    if (b.hasShape()) out.add(act("Forma", "shape", K.FORMAS[b.shape.coerceIn(0, K.FORMAS.size - 1)]))
                    if (b.kind != K.PISCINA && b.kind != K.ESCORREGA && b.kind != K.BARRA) {
                        out.add(act("Textura", "tex", K.TEXTURAS[b.tex.coerceIn(0, K.TEXTURAS.size - 1)]))
                        out.add(EdRow("Cor", action = "col:", colors = true, curColor = b.color))
                    }
                } else if (w != null) {
                    out.add(st("Posição X", fmt(w.x), "x")); out.add(st("Posição Z", fmt(w.z), "z")); out.add(st("Altura do chão", fmt(w.y), "y"))
                    out.add(st("Raio de ativação", fmt(w.r), "r"))
                    out.add(act("Trancar a área", "wlock", if (w.lock) "SIM" else "NÃO", w.lock))
                    out.add(st("Rodadas", "${w.rounds.size}", "rounds"))
                    for ((i, q) in w.rounds.withIndex()) {
                        out.add(st("Rodada ${i + 1}: sentinelas", "${q[0]}", "ws$i"))
                        out.add(st("Rodada ${i + 1}: brutamontes", "${q[1]}", "wb$i"))
                    }
                } else if (p != null) {
                    out.add(st("Posição X", fmt(p.x), "x")); out.add(st("Posição Z", fmt(p.z), "z")); out.add(st("Altura do chão", fmt(p.y), "y"))
                    if (selT != SEL_GOAL) { out.add(st("Direção", "${Math.round(Math.toDegrees(p.yaw.toDouble())).toInt()}°", "yaw")); out.add(act("Virar para onde eu olho", "facecam")) }
                    if (selT == SEL_GOAL) out.add(st("Tamanho da chegada", fmt(lv.goalR), "r"))
                }
                if (selT == SEL_BLOCK || selT == SEL_CP || selT == SEL_WAVE) out.add(act("Duplicar", "dup"))
                if (selT != SEL_SPAWN) out.add(act("APAGAR", "del"))
                out.add(act("Tirar seleção", "close"))
            }
            2 -> {
                out.add(EdRow("CONSTRUIR"))
                for (i in 0..7) out.add(act(TOOLS[i], "tool:$i", on = i == tool))

                out.add(EdRow("PONTOS DO JOGO"))
                out.add(act("INÍCIO (o personagem nasce)", "tool:10", on = tool == 10))
                out.add(act("CHECKPOINT (volta ao cair)", "tool:8", on = tool == 8))
                out.add(act("INIMIGOS (onda)", "tool:9", on = tool == 9))
                out.add(act("CHEGADA (fim da fase)", "tool:11", on = tool == 11))
            }
            3 -> {
                out.add(act("Nome", "m:rename", lv.name))
                out.add(act("Espaço de mapa", "slot", "$slot de 3"))
                out.add(act("Piso", "floor", if (lv.floor == 1) "ÁGUA" else "CHÃO"))
                out.add(act("Muros em volta", "border", if (lv.border) "SIM" else "NÃO", lv.border))
                out.add(EdRow("Largura do mapa", fmt(lv.sizeW), "map:w:-1", "map:w:1"))
                out.add(EdRow("Comprimento do mapa", fmt(lv.sizeD), "map:d:-1", "map:d:1"))
                out.add(EdRow("Cor dos muros", action = "wc:", colors = true, curColor = lv.wallColor))
                out.add(act("Posição das peças", "snapg", if (SNAPS[snapI] <= 0f) "LIVRE" else "grade " + fmt(SNAPS[snapI])))
                out.add(act("Velocidade da câmera", "spd", SPEED_NAMES[speedI]))
                out.add(act("Voar até o início", "gospawn"))
                out.add(act("Salvar agora", "save"))
                out.add(act("Limpar tudo", "m:clear"))
                out.add(act("Carregar mapa de exemplo", "m:sample"))
                out.add(act("SAIR DO EDITOR", "exit"))
            }
        }
        return out
    }

    private fun describe(h: EdHit): String = when (h.kind) {
        0 -> lv.blocks.getOrNull(h.idx)?.let { "${K.NOMES[it.kind.coerceIn(0, K.NOMES.size - 1)]}  ${fmt(it.w)} × ${fmt(it.d)} × ${fmt(it.h - it.y0)}" } ?: ""
        1 -> "CHECKPOINT ${h.idx + 1}"
        2 -> "INÍCIO"
        3 -> "CHEGADA"
        else -> "INIMIGOS"
    }

    private fun posOfSel(): String {
        selBlock()?.let { return "   x ${fmt(r2(it.x))}  z ${fmt(r2(it.z))}  alt ${fmt(r2(it.y0))}" }
        selPoint()?.let { return "   x ${fmt(r2(it.x))}  z ${fmt(r2(it.z))}  alt ${fmt(r2(it.y))}" }
        selWave()?.let { return "   x ${fmt(r2(it.x))}  z ${fmt(r2(it.z))}" }
        return ""
    }

    private fun publish() {
        forcePub = false; lastPub = g.t
        val labels = ArrayList<EdLabel>()
        labels.add(EdLabel(lv.spawn.x, lv.spawn.y + 5.4f, lv.spawn.z, "INÍCIO"))
        for ((i, c) in lv.cps.withIndex()) labels.add(EdLabel(c.x, c.y + 5.4f, c.z, "CHECKPOINT ${i + 1}"))
        lv.goal?.let { labels.add(EdLabel(it.x, it.y + 6.4f, it.z, "CHEGADA")) }
        for (w in lv.waves) labels.add(EdLabel(w.x, w.y + 6.4f, w.z, "INIMIGOS • ${w.rounds.size} rodada" + (if (w.rounds.size == 1) "" else "s")))
        val h = cast(true)
        val aim = if (grab) "MOVENDO " + selName() + posOfSel()
            else if (selT >= 0) selName() + posOfSel()
            else if (pvInfo.isNotEmpty()) pvInfo
            else if (h != null) describe(h) else ""
        val hasSel = selT >= 0
        val hint = if (grab) "Voe: a prévia mostra onde vai ficar • SOLTAR AQUI confirma • CANCELAR volta"
            else if (hasSel) "${selName()} selecionado • MOVER leva para outro lugar • AJUSTAR muda medidas e cor"
            else if (isLine(tool) && corner != null) "2º ponto: o muro vai de um ponto ao outro, em qualquer ângulo • PONTO 2 cria"
            else if (isLine(tool)) "1º ponto: aponte e toque PONTO 1 • depois o outro ponto (pode ser na diagonal) • CIMA ajuda"
            else if (isTwo(tool) && corner != null) "2º canto: aponte o canto oposto (a prévia mostra o tamanho) • PONTO 2 cria"
            else if (isTwo(tool)) "1º canto: aponte e toque PONTO 1 • depois o canto oposto, na diagonal • CIMA ajuda"
            else "Prévia verde = onde a peça vai ficar • COLOCAR confirma • toque numa peça para editar"
        val title = when (panel) { 1 -> selName(); 2 -> "ESCOLHA A PEÇA"; 3 -> "MAPA"; else -> "" }
        hud.ed = EdSnap(
            tool, panel, title, if (panel != 0) rows() else emptyList(), undo.isNotEmpty(), redo.isNotEmpty(), grab, hasSel,
            SPEED_NAMES[speedI], if (SNAPS[snapI] <= 0f) "livre" else fmt(SNAPS[snapI]), slot, lv.name, aim, hint,
            msg, msgAt, labels, cx, cy, cz, yaw, pitch, FOV, if (corner != null) 1 else 0, ArrayList(wire)
        )
    }
}
