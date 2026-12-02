package com.skaterparkour.app

import android.app.AlertDialog
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Typeface
import android.view.MotionEvent
import android.view.View
import android.widget.EditText
import android.widget.Toast
import org.json.JSONObject
import kotlin.math.*

/** A tela do editor, toda desenhada à mão: barra de cima, paleta embaixo, painel de ajustes à direita e o mapa no meio. */
class EditorView(private val act: EditorActivity) : View(act) {
    private val dp = resources.displayMetrics.density
    var insL = 0f; var insR = 0f

    private var lv: LLevel = LevelStore.load(act)
    private var slot = LevelStore.slot(act)

    // câmera: o mapa é visto de cima, com +Z para cima e +X para a esquerda (como o jogador vê)
    private var camX = 0f; private var camZ = 0f; private var scale = 6f * dp
    private var cx = 0f; private var cy = 0f
    private var rl = 0f; private var rt = 0f; private var rr = 0f; private var rb = 0f

    private var selType = -1; private var selIdx = -1       // 0 peça, 1 checkpoint, 2 início, 3 chegada, 4 onda
    private var tool = -1
    private var mapPanel = false
    private var snapI = 1
    private val snaps = floatArrayOf(0.25f, 0.5f, 1f, 2f)
    private val undo = ArrayList<String>(); private val redo = ArrayList<String>()
    private var panelScroll = 0f; private var panelH = 0f; private var barScroll = 0f; private var barW = 0f
    private var msg = ""; private var msgUntil = 0L

    private val fill = Paint(Paint.ANTI_ALIAS_FLAG)
    private val line = Paint(Paint.ANTI_ALIAS_FLAG).also { it.style = Paint.Style.STROKE }
    private val tp = Paint(Paint.ANTI_ALIAS_FLAG).also { it.typeface = Typeface.DEFAULT_BOLD; it.textAlign = Paint.Align.CENTER }

    private class Hit(val r: RectF, val region: Int, val run: () -> Unit)
    private val hits = ArrayList<Hit>()

    private val palette = arrayOf("BLOCO", "PAREDE", "MURETA", "PILAR", "RAMPA", "BARRA", "ESCORREGA", "PISCINA", "CHECKPOINT", "INICIO", "CHEGADA", "ONDA")

    init {
        camX = lv.spawn.x; camZ = lv.spawn.z + 12f
    }

    // ---------- coordenadas ----------
    private fun sx(x: Float) = cx - (x - camX) * scale
    private fun sy(z: Float) = cy - (z - camZ) * scale
    private fun wx(px: Float) = camX - (px - cx) / scale
    private fun wz(py: Float) = camZ - (py - cy) / scale
    private fun snap(v: Float): Float { val s = snaps[snapI]; return Math.round(v / s) * s }
    private fun fmt(v: Float) = "%.2f".format(v).trimEnd('0').trimEnd('.').trimEnd(',')

    fun saveNow() { LevelStore.save(act, lv, slot) }

    private fun say(s: String) { msg = s; msgUntil = System.currentTimeMillis() + 2200; invalidate() }

    // ---------- desfazer ----------
    private fun snapshot() {
        undo.add(lv.toJson().toString()); if (undo.size > 80) undo.removeAt(0)
        redo.clear()
    }
    private fun restore(s: String) { lv = LLevel.fromJson(JSONObject(s)); selType = -1; selIdx = -1 }
    private fun doUndo() {
        if (undo.isEmpty()) { say("nada para desfazer"); return }
        redo.add(lv.toJson().toString()); restore(undo.removeAt(undo.size - 1)); invalidate()
    }
    private fun doRedo() {
        if (redo.isEmpty()) { say("nada para refazer"); return }
        undo.add(lv.toJson().toString()); restore(redo.removeAt(redo.size - 1)); invalidate()
    }
    private inline fun edit(f: () -> Unit) { snapshot(); f(); invalidate() }

    // ---------- seleção ----------
    private fun selBlock(): LBlock? = if (selType == 0) lv.blocks.getOrNull(selIdx) else null
    private fun selPoint(): LPoint? = when (selType) {
        1 -> lv.cps.getOrNull(selIdx); 2 -> lv.spawn; 3 -> lv.goal; else -> null
    }
    private fun selWave(): LWave? = if (selType == 4) lv.waves.getOrNull(selIdx) else null

    /** altura do chão (topo da peça mais alta) sob um ponto */
    private fun groundAt(x: Float, z: Float): Float {
        var g = 0f
        for (b in lv.blocks) {
            if (b.kind == K.BARRA || b.kind == K.ESCORREGA || b.kind == K.PISCINA) continue
            for (p in b.parts()) if (x >= p[0] && x <= p[1] && z >= p[2] && z <= p[3]) g = max(g, p[4])
        }
        return g
    }

    private fun hitTest(px: Float, py: Float): IntArray? {
        val x = wx(px); val z = wz(py)
        val tol = max(1.1f, 18f * dp / scale)
        for ((i, w) in lv.waves.withIndex().reversed()) if (hypot(x - w.x, z - w.z) < tol) return intArrayOf(4, i)
        lv.goal?.let { if (hypot(x - it.x, z - it.z) < tol) return intArrayOf(3, 0) }
        for ((i, c) in lv.cps.withIndex().reversed()) if (hypot(x - c.x, z - c.z) < tol) return intArrayOf(1, i)
        if (hypot(x - lv.spawn.x, z - lv.spawn.z) < tol) return intArrayOf(2, 0)
        val order = lv.blocks.indices.sortedBy { lv.blocks[it].h }
        val m = 4f * dp / scale
        for (i in order.reversed()) {
            val b = lv.blocks[i]
            for (p in b.parts()) {
                val padZ = if (b.kind == K.BARRA) 0.5f else 0f
                if (x >= p[0] - m && x <= p[1] + m && z >= p[2] - m - padZ && z <= p[3] + m + padZ) return intArrayOf(0, i)
            }
        }
        return null
    }

    // ---------- criar peças ----------
    private fun place(px: Float, py: Float) {
        val x = snap(wx(px)); val z = snap(wz(py))
        snapshot()
        val c = K.CORES
        when (tool) {
            K.BLOCO -> { lv.blocks.add(LBlock(K.BLOCO, x, z, 4f, 4f, 1.7f, 0f, c[0], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.PAREDE -> { lv.blocks.add(LBlock(K.PAREDE, x, z, 6f, 0.6f, 4f, 0f, c[7], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.MURETA -> { lv.blocks.add(LBlock(K.MURETA, x, z, 4f, 0.3f, Arena.LOW, 0f, c[1], 1)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.PILAR -> { lv.blocks.add(LBlock(K.PILAR, x, z, 1.2f, 1.2f, 4f, 0f, c[3], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.RAMPA -> { lv.blocks.add(LBlock(K.RAMPA, x, z, 4f, 3.4f, 3.4f, 0f, c[2], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.BARRA -> { lv.blocks.add(LBlock(K.BARRA, x, z, 4f, 0.2f, Bar.HEIGHT, 0f, c[0], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.ESCORREGA -> { lv.blocks.add(LBlock(K.ESCORREGA, x, z, 3f, 10f, 0.02f, 0f, c[0], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            K.PISCINA -> { lv.blocks.add(LBlock(K.PISCINA, x, z, 10f, 10f, 3f, 0f, c[7], 0)); selType = 0; selIdx = lv.blocks.size - 1 }
            8 -> { lv.cps.add(LPoint(x, z, groundAt(x, z))); selType = 1; selIdx = lv.cps.size - 1 }
            9 -> { lv.spawn = LPoint(x, z, groundAt(x, z), lv.spawn.yaw); selType = 2; selIdx = 0 }
            10 -> { lv.goal = LPoint(x, z, groundAt(x, z)); selType = 3; selIdx = 0 }
            11 -> { lv.waves.add(LWave(x, z, groundAt(x, z))); selType = 4; selIdx = lv.waves.size - 1 }
        }
        tool = -1
        invalidate()
    }

    private fun deleteSel() {
        snapshot()
        when (selType) {
            0 -> if (selIdx in lv.blocks.indices) lv.blocks.removeAt(selIdx)
            1 -> if (selIdx in lv.cps.indices) lv.cps.removeAt(selIdx)
            3 -> lv.goal = null
            4 -> if (selIdx in lv.waves.indices) lv.waves.removeAt(selIdx)
            2 -> { say("o início não pode ser apagado: mova-o"); undo.removeAt(undo.size - 1); return }
        }
        selType = -1; selIdx = -1; invalidate()
    }

    private fun duplicateSel() {
        snapshot()
        val s = 1f
        when (selType) {
            0 -> selBlock()?.let { val n = it.copy(); n.x += s; n.z += s; lv.blocks.add(n); selIdx = lv.blocks.size - 1 }
            1 -> selPoint()?.let { lv.cps.add(LPoint(it.x + s, it.z + s, it.y)); selIdx = lv.cps.size - 1 }
            4 -> selWave()?.let { val n = it.copy(); n.x += s; n.z += s; lv.waves.add(n); selIdx = lv.waves.size - 1 }
        }
        invalidate()
    }

    // ---------- botões ----------
    private fun btn(c: Canvas, r: RectF, label: String, region: Int, on: Boolean = false, bg: Int = 0x602a1450, run: () -> Unit) {
        fill.style = Paint.Style.FILL; fill.color = if (on) 0xa0ff3df0.toInt() else bg
        c.drawRoundRect(r, 6f * dp, 6f * dp, fill)
        line.strokeWidth = 1f * dp; line.color = if (on) 0xffffffff.toInt() else 0xffff3df0.toInt(); line.pathEffect = null
        c.drawRoundRect(r, 6f * dp, 6f * dp, line)
        tp.color = 0xffffffff.toInt(); tp.textSize = 11f * dp
        val tw = tp.measureText(label)
        if (tw > r.width() - 6f * dp) tp.textSize = tp.textSize * (r.width() - 6f * dp) / tw
        c.drawText(label, r.centerX(), r.centerY() + tp.textSize * 0.35f, tp)
        hits.add(Hit(RectF(r), region, run))
    }

    private fun text(c: Canvas, s: String, x: Float, y: Float, size: Float, col: Int, al: Paint.Align = Paint.Align.CENTER) {
        tp.textSize = size; tp.color = col; tp.textAlign = al; c.drawText(s, x, y, tp); tp.textAlign = Paint.Align.CENTER
    }

    // ---------- desenho ----------
    override fun onDraw(c: Canvas) {
        hits.clear()
        val w = width.toFloat(); val h = height.toFloat()
        c.drawColor(0xff0b0a18.toInt())
        val tb = 44f * dp; val bb = 48f * dp
        val showPanel = selType >= 0 || mapPanel
        val pw = if (showPanel) min(w * 0.36f, 190f * dp) else 0f
        rl = insL; rt = tb; rr = w - insR - pw; rb = h - bb
        cx = (rl + rr) / 2f; cy = (rt + rb) / 2f

        c.save(); c.clipRect(rl, rt, rr, rb)
        drawMap(c)
        c.restore()
        drawTop(c, w, tb)
        drawBottom(c, w, h, bb)
        if (showPanel) drawPanel(c, w - insR - pw, tb, w - insR, h - bb)
        if (System.currentTimeMillis() < msgUntil) {
            val r = RectF(rl + 10f * dp, rb - 34f * dp, rl + 10f * dp + tp.also { it.textSize = 12f * dp }.measureText(msg) + 20f * dp, rb - 8f * dp)
            fill.style = Paint.Style.FILL; fill.color = 0xd0000000.toInt(); c.drawRoundRect(r, 6f * dp, 6f * dp, fill)
            text(c, msg, r.centerX(), r.centerY() + 4f * dp, 12f * dp, 0xffffffff.toInt())
            postInvalidateDelayed(2300)
        } else if (tool >= 0) {
            text(c, "TOQUE NO MAPA PARA COLOCAR: " + palette[tool], (rl + rr) / 2f, rb - 12f * dp, 12f * dp, 0xffffd23d.toInt())
        }
    }

    private fun drawMap(c: Canvas) {
        // área do mapa
        val hw = lv.sizeW / 2f; val hd = lv.sizeD / 2f
        val mr = RectF(sx(hw), sy(hd), sx(-hw), sy(-hd))
        fill.style = Paint.Style.FILL; fill.color = if (lv.floor == 1) 0xff0a2a44.toInt() else 0xff12142c.toInt()
        c.drawRect(mr, fill)
        // grade
        var gs = 1f
        for (g in floatArrayOf(1f, 2f, 5f, 10f, 20f, 50f)) { gs = g; if (g * scale >= 16f * dp) break }
        line.strokeWidth = 1f; line.pathEffect = null
        val x0 = wx(rr); val x1 = wx(rl); val z0 = wz(rb); val z1 = wz(rt)
        var k = floor(x0 / gs).toInt()
        while (k * gs <= x1) {
            val x = k * gs; val major = (k * gs) % (gs * 5f) == 0f
            line.color = if (major) 0xff2a2850.toInt() else 0xff1a1836.toInt()
            c.drawLine(sx(x), rt, sx(x), rb, line)
            if (major && scale * gs * 5f > 40f * dp) text(c, fmt(x), sx(x), rt + 12f * dp, 9f * dp, 0xff6a6a98.toInt())
            k++
        }
        k = floor(z0 / gs).toInt()
        while (k * gs <= z1) {
            val z = k * gs; val major = (k * gs) % (gs * 5f) == 0f
            line.color = if (major) 0xff2a2850.toInt() else 0xff1a1836.toInt()
            c.drawLine(rl, sy(z), rr, sy(z), line)
            if (major && scale * gs * 5f > 40f * dp) text(c, fmt(z), rl + 14f * dp, sy(z) - 2f * dp, 9f * dp, 0xff6a6a98.toInt())
            k++
        }
        // contorno do mapa
        line.strokeWidth = 2.5f * dp
        line.color = if (lv.border) (lv.wallColor or 0xff000000.toInt()) else 0xff6a6a98.toInt()
        c.drawRect(mr, line)
        // peças, da mais baixa para a mais alta
        val order = lv.blocks.indices.sortedBy { lv.blocks[it].h }
        for (i in order) drawBlock(c, lv.blocks[i], selType == 0 && selIdx == i)
        // ondas
        for ((i, wv) in lv.waves.withIndex()) {
            val sel = selType == 4 && selIdx == i
            line.strokeWidth = (if (wv.lock) 3f else 1.6f) * dp; line.color = 0xffff3d4d.toInt()
            fill.style = Paint.Style.FILL; fill.color = 0x20ff3d4d
            c.drawCircle(sx(wv.x), sy(wv.z), wv.r * scale, fill)
            c.drawCircle(sx(wv.x), sy(wv.z), wv.r * scale, line)
            var n = 0; for (q in wv.rounds) n += q[0] + q[1]
            text(c, "ONDA  ${wv.rounds.size}x ($n)", sx(wv.x), sy(wv.z) + 4f * dp, 11f * dp, 0xffffffff.toInt())
            if (sel) { line.color = 0xffffffff.toInt(); line.strokeWidth = 2f * dp; c.drawCircle(sx(wv.x), sy(wv.z), wv.r * scale + 4f * dp, line) }
        }
        // chegada
        lv.goal?.let { g ->
            val sel = selType == 3
            fill.style = Paint.Style.FILL; fill.color = 0x40ffd23d; c.drawCircle(sx(g.x), sy(g.z), lv.goalR * scale, fill)
            line.strokeWidth = 2f * dp; line.color = if (sel) 0xffffffff.toInt() else 0xffffd23d.toInt(); c.drawCircle(sx(g.x), sy(g.z), lv.goalR * scale, line)
            text(c, "CHEGADA", sx(g.x), sy(g.z) + 4f * dp, 11f * dp, 0xffffd23d.toInt())
        }
        // checkpoints
        for ((i, p) in lv.cps.withIndex()) {
            val sel = selType == 1 && selIdx == i
            val r = 11f * dp; val px = sx(p.x); val py = sy(p.z)
            val path = Path(); path.moveTo(px, py - r); path.lineTo(px + r, py); path.lineTo(px, py + r); path.lineTo(px - r, py); path.close()
            fill.style = Paint.Style.FILL; fill.color = 0xff2de2ff.toInt(); c.drawPath(path, fill)
            line.strokeWidth = (if (sel) 3f else 1.5f) * dp; line.color = if (sel) 0xffffffff.toInt() else 0xff0b0a18.toInt(); c.drawPath(path, line)
            text(c, "${i + 1}", px, py + 4f * dp, 11f * dp, 0xff0b0a18.toInt())
        }
        // início
        run {
            val sel = selType == 2; val px = sx(lv.spawn.x); val py = sy(lv.spawn.z); val r = 12f * dp
            fill.style = Paint.Style.FILL; fill.color = 0xff39ff88.toInt(); c.drawCircle(px, py, r, fill)
            line.strokeWidth = (if (sel) 3f else 1.5f) * dp; line.color = if (sel) 0xffffffff.toInt() else 0xff0b0a18.toInt(); c.drawCircle(px, py, r, line)
            val ax = px - sin(lv.spawn.yaw) * r * 2f; val ay = py - cos(lv.spawn.yaw) * r * 2f
            line.strokeWidth = 3f * dp; line.color = 0xff39ff88.toInt(); c.drawLine(px, py, ax, ay, line)
            text(c, "I", px, py + 4f * dp, 11f * dp, 0xff0b0a18.toInt())
        }
        // alça de tamanho
        handlePos()?.let { h ->
            fill.style = Paint.Style.FILL; fill.color = 0xffffffff.toInt(); c.drawCircle(h[0], h[1], 9f * dp, fill)
            line.strokeWidth = 2f * dp; line.color = 0xffff3df0.toInt(); c.drawCircle(h[0], h[1], 9f * dp, line)
        }
    }

    private fun drawBlock(c: Canvas, b: LBlock, sel: Boolean) {
        val col = b.color or 0xff000000.toInt()
        val a = col and 0x00ffffff
        when (b.kind) {
            K.BARRA -> {
                line.strokeWidth = 5f * dp; line.color = col; line.pathEffect = null
                c.drawLine(sx(b.x + b.w / 2f), sy(b.z), sx(b.x - b.w / 2f), sy(b.z), line)
                fill.style = Paint.Style.FILL; fill.color = col
                c.drawCircle(sx(b.x + b.w / 2f), sy(b.z), 5f * dp, fill); c.drawCircle(sx(b.x - b.w / 2f), sy(b.z), 5f * dp, fill)
                text(c, "BARRA " + fmt(b.h), sx(b.x), sy(b.z) - 8f * dp, 10f * dp, 0xffffffff.toInt())
                if (sel) { line.strokeWidth = 2f * dp; line.color = 0xffffffff.toInt(); c.drawRect(sx(b.x + b.w / 2f) - 8f * dp, sy(b.z) - 8f * dp, sx(b.x - b.w / 2f) + 8f * dp, sy(b.z) + 8f * dp, line) }
                return
            }
            else -> {}
        }
        for (p in b.parts()) {
            val r = RectF(sx(p[1]), sy(p[3]), sx(p[0]), sy(p[2]))
            fill.style = Paint.Style.FILL
            fill.color = when (b.kind) {
                K.ESCORREGA -> 0x602de2ff
                K.PISCINA -> 0x903d7bff.toInt()
                else -> (0xb0 shl 24) or a
            }
            c.drawRect(r, fill)
            line.strokeWidth = 1.5f * dp; line.color = if (b.kind == K.PISCINA) 0xff7fb0ff.toInt() else col; line.pathEffect = null
            c.drawRect(r, line)
        }
        val bb = b.bbox()
        val mx = sx((bb[0] + bb[1]) / 2f); val my = sy((bb[2] + bb[3]) / 2f)
        val label = when (b.kind) {
            K.RAMPA -> "RAMPA " + fmt(b.h)
            K.ESCORREGA -> "LISO"
            K.PISCINA -> "PISCINA"
            else -> if (b.y0 > 0.01f) fmt(b.y0) + "-" + fmt(b.h) else fmt(b.h)
        }
        if (b.kind == K.RAMPA) {   // seta no sentido da descida (+Z = para cima na tela)
            val r = min((bb[1] - bb[0]), (bb[3] - bb[2])) * scale * 0.3f
            val path = Path(); path.moveTo(mx, my - r * 1.3f); path.lineTo(mx + r, my + r * 0.4f); path.lineTo(mx - r, my + r * 0.4f); path.close()
            fill.style = Paint.Style.FILL; fill.color = 0xa0ffffff.toInt(); c.drawPath(path, fill)
        }
        if ((bb[1] - bb[0]) * scale > 26f * dp && (bb[3] - bb[2]) * scale > 14f * dp) text(c, label, mx, my + 4f * dp, 10f * dp, 0xffffffff.toInt())
        if (sel) {
            line.strokeWidth = 2.5f * dp; line.color = 0xffffffff.toInt()
            for (p in b.parts()) c.drawRect(sx(p[1]), sy(p[3]), sx(p[0]), sy(p[2]), line)
        }
    }

    /** posição na tela da alça de tamanho do que está selecionado */
    private fun handlePos(): FloatArray? {
        selBlock()?.let { b ->
            if (b.kind == K.BARRA) return floatArrayOf(sx(b.x + b.w / 2f), sy(b.z))
            val bb = b.bbox(); return floatArrayOf(sx(bb[1]), sy(bb[3]))
        }
        selWave()?.let { return floatArrayOf(sx(it.x + it.r), sy(it.z)) }
        if (selType == 3) lv.goal?.let { return floatArrayOf(sx(it.x + lv.goalR), sy(it.z)) }
        return null
    }

    private fun resizeTo(px: Float, py: Float) {
        val x = wx(px); val z = wz(py)
        selBlock()?.let { b ->
            val hx = max(0.15f, abs(snap(x) - b.x)); val hz = max(0.15f, abs(snap(z) - b.z))
            when (b.kind) {
                K.BARRA -> b.w = max(0.5f, 2f * hx)
                K.RAMPA -> b.w = max(0.5f, 2f * hx)
                else -> {
                    val swap = b.hasShape() && b.shape != 0 && (b.rot and 1) == 1
                    if (swap) { b.d = max(0.3f, 2f * hx); b.w = max(0.3f, 2f * hz) } else { b.w = max(0.3f, 2f * hx); b.d = max(0.3f, 2f * hz) }
                }
            }
            return
        }
        selWave()?.let { it.r = max(2f, snap(hypot(x - it.x, z - it.z))); return }
        if (selType == 3) lv.goal?.let { lv.goalR = max(1.5f, snap(hypot(x - it.x, z - it.z))) }
    }

    private fun drawTop(c: Canvas, w: Float, tb: Float) {
        fill.style = Paint.Style.FILL; fill.color = 0xf0100c24.toInt(); c.drawRect(0f, 0f, w, tb, fill)
        val labels = arrayOf("SAIR", "DESFAZER", "REFAZER", "MAPA", "GRADE " + fmt(snaps[snapI]), "ESPACO $slot", "SALVAR", "JOGAR")
        val gap = 4f * dp; val avail = w - insL - insR - gap * 9f
        val bw = avail / labels.size
        for ((i, l) in labels.withIndex()) {
            val r = RectF(insL + gap + i * (bw + gap), 5f * dp, insL + gap + i * (bw + gap) + bw, tb - 5f * dp)
            val idx = i
            btn(c, r, l, 0, on = (i == 3 && mapPanel), bg = if (i == 7) 0xa0138a3a.toInt() else 0x602a1450) { topAction(idx) }
        }
    }

    private fun topAction(i: Int) {
        when (i) {
            0 -> act.leave()
            1 -> doUndo()
            2 -> doRedo()
            3 -> { mapPanel = !mapPanel; if (mapPanel) { selType = -1; selIdx = -1 }; panelScroll = 0f; invalidate() }
            4 -> { snapI = (snapI + 1) % snaps.size; invalidate() }
            5 -> switchSlot()
            6 -> { saveNow(); say("mapa salvo no espaço $slot") }
            else -> act.play()
        }
    }

    private fun switchSlot() {
        saveNow()
        slot = slot % 3 + 1; LevelStore.setSlot(act, slot)
        lv = LevelStore.load(act, slot); undo.clear(); redo.clear(); selType = -1; selIdx = -1; tool = -1
        camX = lv.spawn.x; camZ = lv.spawn.z + 12f
        say("espaço $slot: " + lv.name); invalidate()
    }

    private fun drawBottom(c: Canvas, w: Float, h: Float, bb: Float) {
        fill.style = Paint.Style.FILL; fill.color = 0xf0100c24.toInt(); c.drawRect(0f, h - bb, w, h, fill)
        val bw = 84f * dp; val gap = 4f * dp
        barW = palette.size * (bw + gap) + gap
        val maxScroll = max(0f, barW - (w - insL - insR))
        barScroll = barScroll.coerceIn(0f, maxScroll)
        c.save(); c.clipRect(insL, h - bb, w - insR, h)
        for ((i, l) in palette.withIndex()) {
            val x = insL + gap + i * (bw + gap) - barScroll
            val r = RectF(x, h - bb + 5f * dp, x + bw, h - 5f * dp)
            val idx = i
            btn(c, r, l, 1, on = (tool == i), bg = if (i >= 8) 0x60103a4a else 0x602a1450) {
                tool = if (tool == idx) -1 else idx; mapPanel = false; invalidate()
            }
        }
        c.restore()
    }

    // ---------- painel de ajustes ----------
    private var py = 0f; private var pL = 0f; private var pR = 0f; private var pT = 0f; private var pB = 0f
    private fun rowRect(hh: Float): RectF { val r = RectF(pL + 6f * dp, py, pR - 6f * dp, py + hh); py += hh + 4f * dp; return r }
    private fun visible(r: RectF) = r.bottom > pT && r.top < pB

    private fun stepRow(c: Canvas, label: String, value: String, minus: () -> Unit, plus: () -> Unit) {
        val r = rowRect(44f * dp)
        if (!visible(r)) return
        text(c, label, r.left, r.top + 10f * dp, 9f * dp, 0xffb8b0d8.toInt(), Paint.Align.LEFT)
        val bwid = 40f * dp
        val m = RectF(r.left, r.top + 14f * dp, r.left + bwid, r.bottom)
        val p = RectF(r.right - bwid, r.top + 14f * dp, r.right, r.bottom)
        btn(c, m, "-", 2, run = { edit { minus() } }); btn(c, p, "+", 2, run = { edit { plus() } })
        text(c, value, r.centerX(), r.bottom - 8f * dp, 13f * dp, 0xffffffff.toInt())
    }

    private fun choiceRow(c: Canvas, label: String, opts: Array<String>, selected: Int, pick: (Int) -> Unit) {
        val hl = 12f * dp
        val top = py; py += hl
        if (top + hl > pT && top < pB) text(c, label, pL + 6f * dp, top + 9f * dp, 9f * dp, 0xffb8b0d8.toInt(), Paint.Align.LEFT)
        var i = 0
        while (i < opts.size) {
            val r1 = RectF(pL + 6f * dp, py, (pL + pR) / 2f - 2f * dp, py + 30f * dp)
            val r2 = RectF((pL + pR) / 2f + 2f * dp, py, pR - 6f * dp, py + 30f * dp)
            if (visible(r1)) {
                val a = i; btn(c, r1, opts[i], 2, on = selected == i) { edit { pick(a) } }
                if (i + 1 < opts.size) { val b2 = i + 1; btn(c, r2, opts[i + 1], 2, on = selected == b2) { edit { pick(b2) } } }
            }
            py += 34f * dp; i += 2
        }
    }

    private fun swatchRow(c: Canvas, cur: Int, pick: (Int) -> Unit) {
        val hl = 12f * dp
        val top = py; py += hl
        if (top + hl > pT && top < pB) text(c, "COR", pL + 6f * dp, top + 9f * dp, 9f * dp, 0xffb8b0d8.toInt(), Paint.Align.LEFT)
        val per = 6; val sz = (pR - pL - 12f * dp - (per - 1) * 3f * dp) / per
        for (rowI in 0 until 2) {
            for (k in 0 until per) {
                val col = K.CORES[rowI * per + k]
                val r = RectF(pL + 6f * dp + k * (sz + 3f * dp), py, pL + 6f * dp + k * (sz + 3f * dp) + sz, py + sz)
                if (visible(r)) {
                    fill.style = Paint.Style.FILL; fill.color = col; c.drawRoundRect(r, 4f * dp, 4f * dp, fill)
                    line.strokeWidth = (if (col == cur) 3f else 1f) * dp; line.color = if (col == cur) 0xffffffff.toInt() else 0xff0b0a18.toInt(); c.drawRoundRect(r, 4f * dp, 4f * dp, line)
                    hits.add(Hit(RectF(r), 2) { edit { pick(col) } })
                }
            }
            py += sz + 3f * dp
        }
        py += 4f * dp
    }

    private fun actionRow(c: Canvas, label: String, bg: Int = 0x602a1450, run: () -> Unit) {
        val r = rowRect(34f * dp)
        if (visible(r)) btn(c, r, label, 2, bg = bg, run = run)
    }

    private fun title(c: Canvas, s: String) {
        val r = rowRect(20f * dp)
        if (visible(r)) text(c, s, r.centerX(), r.bottom - 4f * dp, 13f * dp, 0xffff3df0.toInt())
    }

    private fun drawPanel(c: Canvas, l: Float, t: Float, r: Float, b: Float) {
        pL = l; pR = r; pT = t; pB = b
        fill.style = Paint.Style.FILL; fill.color = 0xf0100c24.toInt(); c.drawRect(l, t, r, b, fill)
        line.strokeWidth = 1f * dp; line.color = 0xffff3df0.toInt(); c.drawLine(l, t, l, b, line)
        c.save(); c.clipRect(l, t, r, b)
        val maxScroll = max(0f, panelH - (b - t))
        panelScroll = panelScroll.coerceIn(0f, maxScroll)
        py = t + 4f * dp - panelScroll
        val st = max(0.25f, snaps[snapI])
        val blk = selBlock(); val pt = selPoint(); val wv = selWave()
        if (blk != null) {
            title(c, K.NOMES[blk.kind])
            if (blk.hasShape()) {
                choiceRow(c, "FORMA", K.FORMAS, blk.shape) { blk.shape = it }
                if (blk.shape != 0) actionRow(c, "GIRAR 90") { edit { blk.rot = (blk.rot + 1) % 4 } }
            }
            stepRow(c, "LARGURA (X)", fmt(blk.w), { blk.w = max(0.3f, blk.w - st) }, { blk.w += st })
            if (blk.kind != K.RAMPA && blk.kind != K.BARRA)
                stepRow(c, if (blk.kind == K.ESCORREGA) "COMPRIMENTO (Z)" else "PROFUNDIDADE (Z)", fmt(blk.d), { blk.d = max(0.3f, blk.d - st) }, { blk.d += st })
            val hl = when (blk.kind) { K.BARRA -> "ALTURA DA BARRA"; K.PISCINA -> "FUNDO"; K.RAMPA -> "ALTURA"; else -> "ALTURA (TOPO)" }
            if (blk.kind != K.ESCORREGA)
                stepRow(c, hl, fmt(blk.h), { blk.h = max(blk.y0 + 0.25f, blk.h - 0.25f); if (blk.kind == K.RAMPA) blk.d = blk.h }, { blk.h += 0.25f; if (blk.kind == K.RAMPA) blk.d = blk.h })
            if (blk.kind == K.BLOCO || blk.kind == K.PAREDE || blk.kind == K.MURETA || blk.kind == K.PILAR)
                stepRow(c, "BASE (FLUTUAR)", fmt(blk.y0), { blk.y0 = max(0f, blk.y0 - 0.25f) }, { blk.y0 = min(blk.h - 0.25f, blk.y0 + 0.25f) })
            if (blk.kind != K.BARRA && blk.kind != K.ESCORREGA && blk.kind != K.PISCINA && blk.kind != K.RAMPA) swatchRow(c, blk.color) { blk.color = it }
            if (blk.kind == K.BLOCO || blk.kind == K.PAREDE || blk.kind == K.MURETA || blk.kind == K.PILAR)
                choiceRow(c, "TEXTURA", K.TEXTURAS, blk.tex) { blk.tex = it }
            actionRow(c, "DUPLICAR") { duplicateSel() }
            actionRow(c, "APAGAR", 0x80801030.toInt()) { deleteSel() }
        } else if (wv != null) {
            title(c, "ONDA DE INIMIGOS")
            stepRow(c, "RAIO DO GATILHO", fmt(wv.r), { wv.r = max(2f, wv.r - st) }, { wv.r += st })
            stepRow(c, "ALTURA DO CHAO", fmt(wv.y), { wv.y = max(0f, wv.y - 0.25f) }, { wv.y += 0.25f })
            choiceRow(c, "TRANCAR A AREA", arrayOf("NAO", "SIM"), if (wv.lock) 1 else 0) { wv.lock = it == 1 }
            for (i in wv.rounds.indices) {
                val q = wv.rounds[i]
                stepRow(c, "RODADA ${i + 1}: SENTINELAS", "${q[0]}", { q[0] = max(0, q[0] - 1) }, { q[0] = min(6, q[0] + 1) })
                stepRow(c, "RODADA ${i + 1}: BRUTAMONTES", "${q[1]}", { q[1] = max(0, q[1] - 1) }, { q[1] = min(6, q[1] + 1) })
            }
            actionRow(c, "+ RODADA") { edit { wv.rounds.add(intArrayOf(2, 1)) } }
            if (wv.rounds.size > 1) actionRow(c, "- RODADA") { edit { wv.rounds.removeAt(wv.rounds.size - 1) } }
            actionRow(c, "COLAR NO TOPO") { edit { wv.y = groundAt(wv.x, wv.z) } }
            actionRow(c, "DUPLICAR") { duplicateSel() }
            actionRow(c, "APAGAR", 0x80801030.toInt()) { deleteSel() }
        } else if (pt != null) {
            title(c, when (selType) { 1 -> "CHECKPOINT ${selIdx + 1}"; 2 -> "INICIO"; else -> "CHEGADA" })
            stepRow(c, "ALTURA DO CHAO", fmt(pt.y), { pt.y = max(0f, pt.y - 0.25f) }, { pt.y += 0.25f })
            actionRow(c, "COLAR NO TOPO") { edit { pt.y = groundAt(pt.x, pt.z) } }
            if (selType == 3) stepRow(c, "RAIO", fmt(lv.goalR), { lv.goalR = max(1.5f, lv.goalR - st) }, { lv.goalR += st })
            if (selType == 2) actionRow(c, "VIRAR 90") { edit { pt.yaw = (pt.yaw + 1.5708f) % 6.2832f } }
            if (selType == 1) actionRow(c, "DUPLICAR") { duplicateSel() }
            if (selType != 2) actionRow(c, "APAGAR", 0x80801030.toInt()) { deleteSel() }
        } else if (mapPanel) {
            title(c, "O MAPA")
            actionRow(c, "NOME: " + lv.name.take(14)) { rename() }
            stepRow(c, "LARGURA (X)", fmt(lv.sizeW), { lv.sizeW = max(20f, lv.sizeW - 10f) }, { lv.sizeW = min(400f, lv.sizeW + 10f) })
            stepRow(c, "PROFUNDIDADE (Z)", fmt(lv.sizeD), { lv.sizeD = max(20f, lv.sizeD - 10f) }, { lv.sizeD = min(600f, lv.sizeD + 10f) })
            choiceRow(c, "CHAO", arrayOf("SOLIDO", "AGUA"), lv.floor) { lv.floor = it; if (it == 1) say("na agua so as pecas seguram o jogador") }
            choiceRow(c, "MUROS EM VOLTA", arrayOf("NAO", "SIM"), if (lv.border) 1 else 0) { lv.border = it == 1 }
            if (lv.border) swatchRow(c, lv.wallColor) { lv.wallColor = it }
            actionRow(c, "EXEMPLO") { confirm("Trocar este mapa pelo exemplo?") { edit { lv = LevelStore.sample(); selType = -1; selIdx = -1 } } }
            actionRow(c, "LIMPAR TUDO", 0x80801030.toInt()) {
                confirm("Apagar tudo deste mapa?") { edit { val n = LLevel(); n.name = lv.name; n.sizeW = lv.sizeW; n.sizeD = lv.sizeD; n.floor = lv.floor; n.spawn = LPoint(0f, -lv.sizeD / 2f + 5f); lv = n; selType = -1; selIdx = -1 } }
            }
        }
        panelH = py - (t + 4f * dp - panelScroll) + 8f * dp
        c.restore()
    }

    private fun rename() {
        val et = EditText(act); et.setText(lv.name)
        AlertDialog.Builder(act).setTitle("Nome do mapa").setView(et)
            .setPositiveButton("OK") { _, _ -> snapshot(); lv.name = et.text.toString().trim().take(30).ifEmpty { "Meu mapa" }; invalidate() }
            .setNegativeButton("Cancelar", null).show()
    }

    private fun confirm(q: String, yes: () -> Unit) {
        AlertDialog.Builder(act).setMessage(q).setPositiveButton("Sim") { _, _ -> yes() }.setNegativeButton("Nao", null).show()
    }

    // ---------- toques ----------
    private var mode = 0   // 1 mover o mapa, 2 arrastar peça, 3 mudar tamanho, 4 pinça, 5 rolar painel, 6 rolar paleta, 7 botão
    private var downX = 0f; private var downY = 0f; private var lastX = 0f; private var lastY = 0f
    private var moved = false; private var region = -1; private var dragDX = 0f; private var dragDZ = 0f; private var gesture = false
    private var pDist = 0f; private var pMx = 0f; private var pMy = 0f

    override fun onTouchEvent(e: MotionEvent): Boolean {
        val slop = 8f * dp
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downX = e.x; downY = e.y; lastX = e.x; lastY = e.y; moved = false; gesture = false
                region = regionAt(e.x, e.y)
                mode = when (region) {
                    0, 1, 2 -> if (region == 1) 6 else if (region == 2) 5 else 7
                    else -> startCanvas(e.x, e.y)
                }
            }
            MotionEvent.ACTION_POINTER_DOWN -> {
                if (e.pointerCount == 2) {
                    mode = 4; moved = true
                    pDist = hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1)); pMx = (e.getX(0) + e.getX(1)) / 2f; pMy = (e.getY(0) + e.getY(1)) / 2f
                }
            }
            MotionEvent.ACTION_MOVE -> {
                if (mode == 4 && e.pointerCount >= 2) {
                    val d = hypot(e.getX(0) - e.getX(1), e.getY(0) - e.getY(1)); val mx = (e.getX(0) + e.getX(1)) / 2f; val my = (e.getY(0) + e.getY(1)) / 2f
                    if (pDist > 10f) scale = (scale * d / pDist).coerceIn(1.5f * dp, 60f * dp)
                    camX += (mx - pMx) / scale; camZ += (my - pMy) / scale
                    pDist = d; pMx = mx; pMy = my; invalidate()
                } else if (e.pointerCount == 1) {
                    if (!moved && hypot(e.x - downX, e.y - downY) > slop) moved = true
                    if (moved) {
                        val dx = e.x - lastX; val dy = e.y - lastY
                        when (mode) {
                            1 -> { camX += dx / scale; camZ += dy / scale; invalidate() }
                            2 -> {
                                if (!gesture) { snapshot(); gesture = true }
                                val nx = snap(wx(e.x) + dragDX); val nz = snap(wz(e.y) + dragDZ)
                                selBlock()?.let { it.x = nx; it.z = nz }
                                selWave()?.let { it.x = nx; it.z = nz }
                                if (selType == 1 || selType == 2 || selType == 3) selPoint()?.let { it.x = nx; it.z = nz }
                                invalidate()
                            }
                            3 -> { if (!gesture) { snapshot(); gesture = true }; resizeTo(e.x, e.y); invalidate() }
                            5 -> { panelScroll -= dy; invalidate() }
                            6 -> { barScroll -= dx; invalidate() }
                        }
                        lastX = e.x; lastY = e.y
                    }
                }
            }
            MotionEvent.ACTION_POINTER_UP -> { if (mode == 4) mode = 0 }
            MotionEvent.ACTION_UP -> {
                if (!moved) {
                    when (mode) {
                        7, 5, 6 -> for (h in hits.reversed()) if (h.region == region && h.r.contains(e.x, e.y)) { h.run(); break }
                        else -> canvasTap(e.x, e.y)
                    }
                }
                mode = 0
            }
            MotionEvent.ACTION_CANCEL -> mode = 0
        }
        return true
    }

    private fun regionAt(x: Float, y: Float): Int {
        val h = height.toFloat()
        if (y < rt) return 0
        if (y > rb) return 1
        if ((selType >= 0 || mapPanel) && x > rr) return 2
        return 3
    }

    /** começa um toque no mapa: o que ele vai fazer se mexer */
    private fun startCanvas(x: Float, y: Float): Int {
        handlePos()?.let { if (hypot(x - it[0], y - it[1]) < 22f * dp) return 3 }
        if (tool < 0 && selType >= 0) {
            val h = hitTest(x, y)
            if (h != null && h[0] == selType && (selType == 2 || selType == 3 || h[1] == selIdx)) {
                val wx0 = wx(x); val wz0 = wz(y)
                selBlock()?.let { dragDX = it.x - wx0; dragDZ = it.z - wz0 }
                selWave()?.let { dragDX = it.x - wx0; dragDZ = it.z - wz0 }
                if (selType == 1 || selType == 2 || selType == 3) selPoint()?.let { dragDX = it.x - wx0; dragDZ = it.z - wz0 }
                return 2
            }
        }
        return 1
    }

    private fun canvasTap(x: Float, y: Float) {
        if (tool >= 0) { place(x, y); return }
        val h = hitTest(x, y)
        if (h == null) { selType = -1; selIdx = -1 } else { selType = h[0]; selIdx = h[1]; mapPanel = false; panelScroll = 0f }
        invalidate()
    }
}
