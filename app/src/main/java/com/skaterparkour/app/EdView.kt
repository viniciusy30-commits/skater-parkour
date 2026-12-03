package com.skaterparkour.app

import android.annotation.SuppressLint
import android.app.AlertDialog
import android.content.Context
import android.graphics.*
import android.view.MotionEvent
import android.view.View
import android.widget.EditText
import kotlin.math.*

/**
 * Interface do editor de mapas em 3D (por cima do jogo): mira no centro, botões grandes embaixo à direita,
 * painel de ajustes à direita, analógico para voar e arrastar para olhar. Só manda comandos ao [MapEditor]
 * (pela fila de [HudState.edCmds]) e desenha o que ele publica em [HudState.ed].
 */
@SuppressLint("ViewConstructor")
class EdView(ctx: Context, private val input: Input, private val hud: HudState) : View(ctx) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private val tp = Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD); textAlign = Paint.Align.CENTER }
    private class Z(val r: RectF, val cmd: String, val rep: Boolean = false)
    private val zones = ArrayList<Z>()
    private val panelRect = RectF()
    private var unit = 8f
    private var scroll = 0f; private var maxScroll = 0f; private var panelKey = ""

    // dedos
    private var stickId = -1; private var stickOX = 0f; private var stickOY = 0f; private var stickPX = 0f; private var stickPY = 0f
    private var camId = -1; private var camLX = 0f; private var camLY = 0f
    private val ptrZone = HashMap<Int, Z>()
    private val repNext = HashMap<Int, Long>()
    private val downT = HashMap<Int, Long>(); private val downP = HashMap<Int, FloatArray>(); private val farIds = HashSet<Int>()

    init { isClickable = true }

    // ---------- comandos ----------
    private fun fire(cmd: String) {
        when {
            cmd == "ui:s-" -> scroll = max(0f, scroll - 4f * unit)
            cmd == "ui:s+" -> scroll = min(maxScroll, scroll + 4f * unit)
            cmd.startsWith("hold:") -> {}
            cmd == "m:rename" -> rename()
            cmd == "m:clear" -> confirm("Apagar todas as peças do mapa? (dá para desfazer)") { hud.edCmds.add("clear") }
            cmd == "m:sample" -> confirm("Trocar o mapa pelo mapa de exemplo? (dá para desfazer)") { hud.edCmds.add("sample") }
            else -> hud.edCmds.add(cmd)
        }
    }

    private fun rename() {
        val et = EditText(context); et.setText(hud.ed?.mapName ?: "")
        AlertDialog.Builder(context).setTitle("Nome do mapa").setView(et)
            .setPositiveButton("OK") { _, _ -> hud.edCmds.add("name:" + et.text.toString()) }
            .setNegativeButton("Cancelar", null).show()
    }

    private fun confirm(q: String, yes: () -> Unit) {
        AlertDialog.Builder(context).setMessage(q).setPositiveButton("Sim") { _, _ -> yes() }.setNegativeButton("Não", null).show()
    }

    // ---------- toque ----------
    override fun onTouchEvent(e: MotionEvent): Boolean {
        if (!hud.editing || hud.paused || hud.loading) return false
        val w = width.toFloat()
        val idx = e.actionIndex; val id = e.getPointerId(idx)
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
                val x = e.getX(idx); val y = e.getY(idx)
                val z = zones.lastOrNull { it.r.contains(x, y) }
                if (z != null) {
                    ptrZone[id] = z
                    if (z.cmd == "hold:up") input.held[Btn.PULAR.ordinal] = true
                    else if (z.cmd == "hold:down") input.held[Btn.AGACHAR.ordinal] = true
                    else fire(z.cmd)
                    if (z.rep) repNext[id] = System.currentTimeMillis() + 420L
                    return true
                }
                if (hud.ed?.panel != 0 && panelRect.contains(x, y)) return true
                downT[id] = System.currentTimeMillis(); downP[id] = floatArrayOf(x, y); farIds.remove(id)
                if (x < w * 0.42f && stickId < 0) { stickId = id; stickOX = x; stickOY = y; stickPX = x; stickPY = y }
                else if (camId < 0) { camId = id; camLX = x; camLY = y }
            }
            MotionEvent.ACTION_MOVE -> {
                for (k in 0 until e.pointerCount) {
                    val pid = e.getPointerId(k); val px = e.getX(k); val py = e.getY(k)
                    downP[pid]?.let { d0 -> if (hypot(px - d0[0], py - d0[1]) > 14f * resources.displayMetrics.density) farIds.add(pid) }

                    if (pid == stickId) {
                        val rad = min(width, height) * 0.13f
                        var dx = px - stickOX; var dy = py - stickOY; val l = hypot(dx, dy)
                        if (l > rad) { stickOX += dx * (1 - rad / l); stickOY += dy * (1 - rad / l); dx = px - stickOX; dy = py - stickOY }
                        stickPX = px; stickPY = py
                        input.stickX = dx / rad; input.stickY = -dy / rad
                    } else if (pid == camId) {
                        input.camDX += px - camLX; input.camDY += py - camLY; camLX = px; camLY = py
                    }
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP, MotionEvent.ACTION_CANCEL -> {
                if (e.actionMasked == MotionEvent.ACTION_CANCEL) {
                    ptrZone.keys.toList().forEach { release(it) }
                    downP.clear(); downT.clear(); farIds.clear()
                    stickId = -1; camId = -1; input.stickX = 0f; input.stickY = 0f
                    return true
                }
                val dp = downP.remove(id); val dt = downT.remove(id); val far = farIds.remove(id)
                if (dp != null && dt != null && !far && System.currentTimeMillis() - dt < 350L && (id == stickId || id == camId)) {
                    val hh = height.toFloat()
                    hud.edCmds.add("tap:" + (dp[0] / w * 2f - 1f) + ":" + (1f - dp[1] / hh * 2f) + ":" + (w / hh))
                }
                release(id)
                if (id == stickId) { stickId = -1; input.stickX = 0f; input.stickY = 0f }
                if (id == camId) camId = -1
            }
        }
        return true
    }

    private fun release(id: Int) {
        val z = ptrZone.remove(id)
        repNext.remove(id)
        if (z != null) {
            if (z.cmd == "hold:up") input.held[Btn.PULAR.ordinal] = false
            if (z.cmd == "hold:down") input.held[Btn.AGACHAR.ordinal] = false
        }
    }

    private val tick = object : Runnable {
        override fun run() {
            if (!hud.editing || hud.paused) {
                if (ptrZone.isNotEmpty() || stickId >= 0 || camId >= 0) {
                    ptrZone.clear(); repNext.clear(); stickId = -1; camId = -1
                    input.held[Btn.PULAR.ordinal] = false; input.held[Btn.AGACHAR.ordinal] = false
                    input.stickX = 0f; input.stickY = 0f
                }
            } else if (repNext.isNotEmpty()) {
                val now = System.currentTimeMillis()
                for (en in repNext.entries) if (now >= en.value) { ptrZone[en.key]?.let { fire(it.cmd) }; en.setValue(now + 75L) }
            }
            invalidate(); postOnAnimation(this)
        }
    }
    override fun onAttachedToWindow() { super.onAttachedToWindow(); postOnAnimation(tick) }
    override fun onDetachedFromWindow() { removeCallbacks(tick); super.onDetachedFromWindow() }

    // ---------- desenho ----------
    private fun pill(c: Canvas, r: RectF, bg: Int, border: Int, rad: Float, bw: Float) {
        p.style = Paint.Style.FILL; p.color = bg; c.drawRoundRect(r, rad, rad, p)
        if (border != 0) { p.style = Paint.Style.STROKE; p.strokeWidth = bw; p.color = border; c.drawRoundRect(r, rad, rad, p); p.style = Paint.Style.FILL }
    }

    private fun btn(c: Canvas, r: RectF, label: String, cmd: String, size: Float, col: Int = 0xff2de2ff.toInt(), on: Boolean = false, dim: Boolean = false, rep: Boolean = false) {
        val u = unit
        val held = ptrZone.values.any { it.cmd == cmd }
        val a = if (dim) 40 else if (held) 170 else 90
        pill(c, r, Color.argb(a, Color.red(col), Color.green(col), Color.blue(col)).let { if (on) 0xd0000000.toInt() or (col and 0xffffff) else it }, col, 2 * u, 0.4f * u)
        tp.textAlign = Paint.Align.CENTER; tp.textSize = size * u; tp.color = if (dim) 0x80ffffff.toInt() else Color.WHITE
        c.drawText(label, r.centerX(), r.centerY() + size * 0.36f * u, tp)
        if (!dim) zones.add(Z(r, cmd, rep))
    }

    private fun label(c: Canvas, text: String, x: Float, y: Float, size: Float, col: Int = Color.WHITE, bg: Int = 0x90201040.toInt()) {
        val u = unit
        tp.textAlign = Paint.Align.CENTER; tp.textSize = size * u
        val tw = tp.measureText(text) + 3f * u
        pill(c, RectF(x - tw / 2f, y - size * 0.95f * u, x + tw / 2f, y + size * 0.55f * u), bg, 0, 1.2f * u, 0f)
        tp.color = col; c.drawText(text, x, y, tp)
    }

    override fun onDraw(c: Canvas) {
        zones.clear()
        if (!hud.editing || hud.paused || hud.loading) return
        val s = hud.ed ?: return
        val w = width.toFloat(); val h = height.toFloat(); val u = min(w, h) / 100f
        unit = u
        val px = if (s.panel != 0) (w - 56f * u) / 2f else w / 2f

        drawWire(c, s, w, h, u)
        drawLabels(c, s, w, h, u)

        // mira
        val gold = 0xffffd23d.toInt()
        p.style = Paint.Style.STROKE; p.strokeWidth = 0.35f * u; p.color = if (s.grab) gold else 0xddffffff.toInt()
        val mx = w / 2f; val my = h / 2f
        c.drawLine(mx - 3f * u, my, mx - 0.9f * u, my, p); c.drawLine(mx + 0.9f * u, my, mx + 3f * u, my, p)
        c.drawLine(mx, my - 3f * u, mx, my - 0.9f * u, p); c.drawLine(mx, my + 0.9f * u, mx, my + 3f * u, p)
        p.style = Paint.Style.FILL
        if (s.aim.isNotEmpty()) label(c, s.aim, mx, my + 9f * u, 2.5f, if (s.grab) gold else Color.WHITE)

        // faixa de cima
        btn(c, RectF(2 * u, 2 * u, 22 * u, 11 * u), "MENU", "menu", 2.8f, 0xffff3df0.toInt(), on = s.panel == 3)
        btn(c, RectF(24 * u, 2 * u, 42 * u, 11 * u), "DESFAZER", "undo", 2.3f, dim = !s.canUndo)
        btn(c, RectF(44 * u, 2 * u, 62 * u, 11 * u), "REFAZER", "redo", 2.3f, dim = !s.canRedo)
        btn(c, RectF(64 * u, 2 * u, 80 * u, 11 * u), "CIMA", "top", 2.3f, 0xffb8b0d8.toInt())
        btn(c, RectF(w - 26 * u, 2 * u, w - 2 * u, 11 * u), "▶ JOGAR", "play", 2.8f, 0xff39ff88.toInt())
        btn(c, RectF(w - 48 * u, 2 * u, w - 28 * u, 11 * u), "GRADE " + s.snap, "snapg", 2.1f, 0xffb8b0d8.toInt())
        btn(c, RectF(w - 70 * u, 2 * u, w - 50 * u, 11 * u), "VOO " + s.speed, "spd", 2.1f, 0xffb8b0d8.toInt())

        // subir e descer
        btn(c, RectF(2 * u, 36 * u, 13 * u, 47 * u), "▲", "hold:up", 4f, 0xffb8b0d8.toInt())
        btn(c, RectF(2 * u, 49 * u, 13 * u, 60 * u), "▼", "hold:down", 4f, 0xffb8b0d8.toInt())

        // botões de baixo
        val by0 = h - 19f * u; val by1 = h - 3f * u
        var x = w - 2f * u
        fun put(label: String, cmd: String, wd: Float, col: Int, size: Float = 2.8f) {
            btn(c, RectF(x - wd * u, by0, x, by1), label, cmd, size, col); x -= (wd + 1.5f) * u
        }
        if (s.grab) {
            put("SOLTAR AQUI", "place", 34f, 0xff39ff88.toInt(), 3.2f)
            put("CANCELAR", "cancel", 22f, 0xffff6a6a.toInt(), 2.5f)
        } else if (s.hasSel) {
            put("MOVER", "grab", 22f, gold, 3f)
            put("AJUSTAR", "adjust", 22f, 0xffb070ff.toInt(), 2.8f)
            put("DUPLICAR", "dup", 20f, 0xff2de2ff.toInt(), 2.4f)
            put("APAGAR", "del", 18f, 0xffff6a6a.toInt(), 2.5f)
            put("OK", "close", 12f, 0xffb8b0d8.toInt(), 2.6f)
        } else {
            if (s.phase == 1) {
                put("PONTO 2: CRIAR", "place", 38f, 0xff39ff88.toInt(), 3.2f)
                put("CANCELAR", "cancel", 22f, 0xffff6a6a.toInt(), 2.5f)
            } else put(if (MapEditor.twoPoint(s.tool)) "PONTO 1" else "COLOCAR", "place", 30f, 0xff39ff88.toInt(), 3.2f)
            put("PEÇA: " + MapEditor.TOOLS[s.tool.coerceIn(0, MapEditor.TOOLS.size - 1)], "pal", 32f, 0xffff3df0.toInt(), 2.3f)
        }

        // dica e aviso
        label(c, s.hint, px, 15.5f * u, 2.3f, 0xffd0c8f0.toInt(), 0x70101030)
        val age = System.currentTimeMillis() - s.msgAt
        if (s.msg.isNotEmpty() && age >= 0L && age <= 2600L) {
            val a = (1f - max(0f, (age - 1800L) / 800f)).coerceIn(0f, 1f)
            label(c, s.msg, px, h * 0.3f, 3.2f, Color.argb((a * 255).toInt(), 255, 255, 255), Color.argb((a * 170).toInt(), 40, 20, 90))
        }

        // analógico
        if (stickId >= 0) {
            p.color = 0x30ffffff; c.drawCircle(stickOX, stickOY, min(w, h) * 0.13f, p)
            p.color = 0x90ffffff.toInt(); c.drawCircle(stickPX, stickPY, min(w, h) * 0.055f, p)
        } else {
            p.color = 0x18ffffff; c.drawCircle(20 * u, h - 24 * u, min(w, h) * 0.13f, p)
            tp.textAlign = Paint.Align.CENTER; tp.textSize = 2.4f * u; tp.color = 0x90ffffff.toInt(); c.drawText("voar", 20 * u, h - 23 * u, tp)
        }

        if (s.panel != 0) drawPanel(c, s, w, h, u)
    }

    /** contorno da prévia, da seleção e dos pontos, desenhado pela própria interface (aparece sempre, em cima de tudo) */
    private fun drawWire(c: Canvas, s: EdSnap, w: Float, h: Float, u: Float) {
        if (s.wire.isEmpty()) return
        val cp = cos(s.pitch); val sp = sin(s.pitch)
        val fx = sin(s.yaw) * cp; val fy = sp; val fz = cos(s.yaw) * cp
        val rx = -cos(s.yaw); val rz = sin(s.yaw)
        val ux = -rz * fy; val uy = rz * fx - rx * fz; val uz = rx * fy
        val th = tan(s.fov * PI.toFloat() / 360f); val asp = w / h
        val ptX = FloatArray(8); val ptY = FloatArray(8); val ok = BooleanArray(8)
        val cols = intArrayOf(0xff39ff88.toInt(), 0xffff5050.toInt(), 0xffffd23d.toInt(), 0xff2de2ff.toInt())
        for (b in s.wire) {
            val ca = cos(b[4]); val sa = sin(b[4])
            for (i in 0 until 8) {
                val lx = if ((i and 1) == 0) -b[2] else b[2]; val lz = if ((i and 2) == 0) -b[3] else b[3]
                val wx = b[0] + lx * ca - lz * sa; val wz = b[1] + lx * sa + lz * ca
                val wy = if ((i and 4) == 0) b[6] else b[5]
                val dx = wx - s.cx; val dy = wy - s.cy; val dz = wz - s.cz
                val d = dx * fx + dy * fy + dz * fz
                if (d < 0.3f) { ok[i] = false; continue }
                ok[i] = true
                ptX[i] = w / 2f * (1f + (dx * rx + dz * rz) / d / (th * asp))
                ptY[i] = h / 2f * (1f - (dx * ux + dy * uy + dz * uz) / d / th)
            }
            val col = cols[b[7].toInt().coerceIn(0, 3)]
            if (ok[4] && ok[5] && ok[7] && ok[6]) {
                val path = Path(); path.moveTo(ptX[4], ptY[4]); path.lineTo(ptX[5], ptY[5]); path.lineTo(ptX[7], ptY[7]); path.lineTo(ptX[6], ptY[6]); path.close()
                p.style = Paint.Style.FILL; p.color = Color.argb(70, Color.red(col), Color.green(col), Color.blue(col)); c.drawPath(path, p)
            }
            p.style = Paint.Style.STROKE; p.strokeWidth = 0.5f * u; p.color = col
            for (i in 0 until 8) for (bit in intArrayOf(1, 2, 4)) {
                if ((i and bit) != 0) continue
                val j = i or bit
                if (ok[i] && ok[j]) c.drawLine(ptX[i], ptY[i], ptX[j], ptY[j], p)
            }
        }
        p.style = Paint.Style.FILL
    }

    private fun drawLabels(c: Canvas, s: EdSnap, w: Float, h: Float, u: Float) {
        val cp = cos(s.pitch); val sp = sin(s.pitch)
        val fx = sin(s.yaw) * cp; val fy = sp; val fz = cos(s.yaw) * cp
        val rx = -cos(s.yaw); val rz = sin(s.yaw)
        val ux = -rz * fy; val uy = rz * fx - rx * fz; val uz = rx * fy
        val th = tan(s.fov * PI.toFloat() / 360f); val asp = w / h
        for (l in s.labels) {
            val dx = l.x - s.cx; val dy = l.y - s.cy; val dz = l.z - s.cz
            val d = dx * fx + dy * fy + dz * fz
            if (d < 0.5f || d > 90f) continue
            val xn = (dx * rx + dz * rz) / d / (th * asp)
            val yn = (dx * ux + dy * uy + dz * uz) / d / th
            if (abs(xn) > 1.1f || abs(yn) > 1.1f) continue
            label(c, l.text, w / 2f * (1f + xn), h / 2f * (1f - yn), 2.2f, 0xffffe680.toInt(), 0x80201040.toInt())
        }
    }

    private fun drawPanel(c: Canvas, s: EdSnap, w: Float, h: Float, u: Float) {
        val l = w - 56f * u; val t = 13f * u; val r = w - 2f * u; val b = h - 21f * u
        panelRect.set(l, t, r, b)
        pill(c, panelRect, 0xe6120a28.toInt(), 0xffff3df0.toInt(), 2.4f * u, 0.4f * u)
        val key = s.panel.toString() + s.title
        if (key != panelKey) { panelKey = key; scroll = 0f }
        val top = t + 9.5f * u; val bot = b - 1f * u
        // altura do conteúdo
        var total = 0f
        for (row in s.rows) total += (if (row.colors) 17.4f else 8.2f) * u + 1f * u
        maxScroll = max(0f, total - (bot - top)); scroll = scroll.coerceIn(0f, maxScroll)
        c.save(); c.clipRect(l, top, r, bot)
        var y = top - scroll
        for (row in s.rows) {
            val rh = (if (row.colors) 17.4f else 8.2f) * u
            if (y + rh >= top && y <= bot) drawRow(c, row, RectF(l + 1.5f * u, y, r - 1.5f * u, y + rh), u)
            y += rh + 1f * u
        }
        c.restore()
        // cabeçalho por cima das linhas que rolam
        pill(c, RectF(l, t, r, top - 0.5f * u), 0xff1a0f36.toInt(), 0xffff3df0.toInt(), 2.4f * u, 0.4f * u)
        tp.textAlign = Paint.Align.LEFT; tp.textSize = 2.5f * u; tp.color = Color.WHITE
        c.drawText(s.title, l + 3f * u, t + 6f * u, tp); tp.textAlign = Paint.Align.CENTER
        btn(c, RectF(r - 9f * u, t + 1f * u, r - 1.5f * u, t + 8f * u), "X", if (s.panel == 1) "close" else "x", 2.8f, 0xffff6a6a.toInt())
        btn(c, RectF(r - 18.5f * u, t + 1f * u, r - 11f * u, t + 8f * u), "▲", "ui:s-", 2.6f, 0xffb8b0d8.toInt(), rep = true)
        btn(c, RectF(r - 28f * u, t + 1f * u, r - 20.5f * u, t + 8f * u), "▼", "ui:s+", 2.6f, 0xffb8b0d8.toInt(), rep = true)
    }

    private fun drawRow(c: Canvas, row: EdRow, rc: RectF, u: Float) {
        val bg = 0x602a1450
        if (row.colors) {
            tp.textAlign = Paint.Align.LEFT; tp.textSize = 2.2f * u; tp.color = 0xffb8b0d8.toInt()
            c.drawText(row.label, rc.left + 1f * u, rc.top + 2.6f * u, tp); tp.textAlign = Paint.Align.CENTER
            val n = K.CORES.size; val per = (n + 1) / 2
            val sw = (rc.width() - 1f * u) / per
            for (i in 0 until n) {
                val cx = i % per; val cy = i / per
                val rr = RectF(rc.left + 0.5f * u + cx * sw + 0.4f * u, rc.top + 4f * u + cy * 6.8f * u, rc.left + 0.5f * u + (cx + 1) * sw - 0.4f * u, rc.top + 4f * u + cy * 6.8f * u + 6.2f * u)
                p.style = Paint.Style.FILL; p.color = K.CORES[i]; c.drawRoundRect(rr, u, u, p)
                if (K.CORES[i] == row.curColor) { p.style = Paint.Style.STROKE; p.strokeWidth = 0.7f * u; p.color = Color.WHITE; c.drawRoundRect(rr, u, u, p); p.style = Paint.Style.FILL }
                zones.add(Z(rr, (row.action ?: "col:") + i))
            }
            return
        }
        if (row.minus != null && row.plus != null) {
            pill(c, rc, bg, 0x66ff3df0, 1.6f * u, 0.25f * u)
            tp.textAlign = Paint.Align.LEFT; tp.textSize = 2.3f * u; tp.color = Color.WHITE
            c.drawText(row.label, rc.left + 1.8f * u, rc.centerY() + 0.9f * u, tp)
            tp.textAlign = Paint.Align.RIGHT; tp.color = 0xffffe680.toInt()
            c.drawText(row.value, rc.right - 19.5f * u, rc.centerY() + 0.9f * u, tp); tp.textAlign = Paint.Align.CENTER
            btn(c, RectF(rc.right - 18f * u, rc.top + 0.7f * u, rc.right - 9.5f * u, rc.bottom - 0.7f * u), "−", row.minus, 3.4f, rep = true)
            btn(c, RectF(rc.right - 8.5f * u, rc.top + 0.7f * u, rc.right - 0.5f * u, rc.bottom - 0.7f * u), "+", row.plus, 3.4f, rep = true)
            return
        }
        if (row.action != null) {
            val col = if (row.on) 0xff39ff88.toInt() else 0xffff3df0.toInt()
            val held = ptrZone.values.any { it.cmd == row.action }
            pill(c, rc, if (held) 0xa02a1450.toInt() else bg, col, 1.6f * u, 0.3f * u)
            tp.textAlign = Paint.Align.LEFT; tp.textSize = 2.5f * u; tp.color = Color.WHITE
            c.drawText(row.label, rc.left + 1.8f * u, rc.centerY() + 0.9f * u, tp)
            if (row.value.isNotEmpty()) { tp.textAlign = Paint.Align.RIGHT; tp.color = 0xffffe680.toInt(); c.drawText(row.value, rc.right - 1.8f * u, rc.centerY() + 0.9f * u, tp) }
            tp.textAlign = Paint.Align.CENTER
            zones.add(Z(rc, row.action))
            return
        }
        tp.textAlign = Paint.Align.CENTER; tp.textSize = 2.4f * u; tp.color = 0xffb8b0d8.toInt()
        c.drawText(row.label, rc.centerX(), rc.centerY() + 0.9f * u, tp)
    }
}
