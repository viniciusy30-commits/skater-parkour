package com.skaterparkour.app

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import java.util.concurrent.ConcurrentLinkedQueue
import kotlin.math.*

/**
 * Música sintetizada (112 BPM) + efeitos, mixados num único AudioTrack.
 * O relógio do jogo (musicTime) vem da posição de reprodução do áudio: a batida nunca sai de sincronia.
 */
class Audio {
    companion object { const val SR = 44100; const val BPM = 112f; const val BEAT = 60f / BPM }
    @Volatile var musicTime = 0.0
    @Volatile var enabled = true
    @Volatile var paused = false
    private var track: AudioTrack? = null
    private var thread: Thread? = null
    @Volatile private var running = false
    private class Sfx(val data: FloatArray, var pos: Int, val vol: Float)
    private val queue = ConcurrentLinkedQueue<Sfx>()
    private val active = ArrayList<Sfx>()
    private val rnd = java.util.Random(1)

    // ---- efeitos pré-gerados ----
    private fun gen(dur: Float, f: (Float, Float) -> Float): FloatArray { val n = (dur * SR).toInt(); return FloatArray(n) { i -> val t = i / SR.toFloat(); f(t, t / dur) } }
    private fun noise() = rnd.nextFloat() * 2f - 1f
    // impacto: estalo seco (ruído curtíssimo) + soco grave (seno descendo) + corpo
    private val sHit = gen(0.26f) { t, u -> val e = (1 - u).pow(2.6f)
        val crack = noise() * exp(-t * 140f).toFloat() * 1.1f
        val thump = sin(2 * PI * (260 * exp(-t * 26) + 48) * t).toFloat() * 1.0f
        val body = noise() * 0.35f * (1 - u).pow(8)
        (crack + thump * e + body).coerceIn(-1f, 1f) }
    private val sHeavy = gen(0.5f) { t, u -> val e = (1 - u).pow(2.2f)
        val crack = noise() * exp(-t * 90f).toFloat() * 1.3f
        val thump = sin(2 * PI * (200 * exp(-t * 16) + 34) * t).toFloat() * 1.15f
        val sub = sin(2 * PI * 42 * t).toFloat() * 0.6f * (1 - u).pow(3)
        val body = noise() * 0.5f * (1 - u).pow(6)
        (crack + thump * e + sub + body).coerceIn(-1f, 1f) }
    private val sBlock = gen(0.14f) { t, u -> val e = (1 - u).pow(3); (sign(sin(2 * PI * (620 - 300 * u) * t)).toFloat() * 0.35f + noise() * 0.3f) * e }
    private var lp = 0f
    private val sWhoosh = gen(0.2f) { _, u -> val n = noise(); lp = lp + (n - lp) * (0.15f + 0.6f * u); lp * sin(PI * u).toFloat() * 0.9f }
    private val sPerfect = gen(0.3f) { t, u -> (sin(2 * PI * 880 * t) * 0.3 + sin(2 * PI * 1320 * t) * 0.2).toFloat() * (1 - u).pow(2) }
    fun hit(heavy: Boolean) { if (enabled) queue.add(Sfx(if (heavy) sHeavy else sHit, 0, 1f)) }
    fun block() { if (enabled) queue.add(Sfx(sBlock, 0, 0.9f)) }
    fun whoosh() { if (enabled) queue.add(Sfx(sWhoosh, 0, 0.8f)) }
    fun perfect() { if (enabled) queue.add(Sfx(sPerfect, 0, 0.7f)) }

    fun start() {
        if (running) return
        val min = AudioTrack.getMinBufferSize(SR, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT)
        val t = AudioTrack.Builder()
            .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
            .setAudioFormat(AudioFormat.Builder().setSampleRate(SR).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
            .setBufferSizeInBytes(max(min, 4096) * 2).setTransferMode(AudioTrack.MODE_STREAM).build()
        track = t; running = true; t.play()
        thread = Thread({ loop(t) }, "audio").apply { priority = Thread.MAX_PRIORITY; start() }
    }

    fun stop() { running = false; thread?.join(500); track?.run { try { stop() } catch (_: Exception) {}; release() }; track = null }

    private fun loop(t: AudioTrack) {
        val block = 512
        val buf = ShortArray(block)
        var sample = 0L
        while (running) {
            if (paused) { Thread.sleep(20); musicTime = t.playbackHeadPosition.toDouble() / SR; continue }
            while (true) { val s = queue.poll() ?: break; active.add(s) }
            for (i in 0 until block) {
                val time = (sample + i) / SR.toDouble()
                var v = 0f   // sem música: só os efeitos; o relógio do áudio continua correndo
                val it = active.iterator()
                while (it.hasNext()) { val s = it.next(); if (s.pos >= s.data.size) { it.remove(); continue }; v += s.data[s.pos++] * s.vol * 0.8f }
                v = tanh(v * 1.1f)
                buf[i] = (v * 30000).toInt().coerceIn(-32767, 32767).toShort()
            }
            t.write(buf, 0, block)
            sample += block
            musicTime = t.playbackHeadPosition.toDouble() / SR
        }
    }

    // ---- música: bumbo, caixa, chimbal, baixo serra e acordes ----
    private fun music(t: Double): Float {
        val half = BEAT / 2.0
        val k = floor(t / half).toLong()
        val lt = (t - k * half).toFloat()
        val h = (k % 2).toInt(); val b = ((k shr 1) % 4).toInt(); val bar = (k shr 3)
        var v = 0f
        if (h == 0) { // bumbo na batida
            val f = 42 + 108 * exp(-lt * 14f)
            v += sin(2 * PI * f * lt).toFloat() * exp(-lt * 9f) * 0.9f
            if (b % 2 == 1) v += hashNoise(t) * exp(-lt * 18f) * 0.35f // caixa
        }
        v += hashNoise(t * 1.37) * exp(-lt * (if (h == 1) 30f else 90f)) * (if (h == 1) 0.18f else 0.08f) // chimbal
        val roots = floatArrayOf(55f, 55f, 65.4f, 49f)
        val root = roots[(bar % 4).toInt()] * (if (h == 1) 2f else 1f)
        val bt = lt - if (h == 0) 0.07f else 0f
        if (bt > 0 && bt < BEAT * 0.32f) { val ph = (root * bt) % 1f; v += (ph * 2 - 1) * 0.12f * (1 - bt / (BEAT * 0.32f)) }
        if (bar % 8 >= 4) { // acordes
            val bt2 = (t - (k - k % 8) * half).toFloat()
            if (bt2 < BEAT * 1.6f) for (m in floatArrayOf(4f, 4.8f, 6f)) v += (if (sin(2 * PI * root * m * bt2) > 0) 1f else -1f) * 0.025f * (1 - bt2 / (BEAT * 1.6f))
        }
        return v
    }
    private fun hashNoise(t: Double): Float { val x = sin(t * 12345.678) * 43758.5453; return ((x - floor(x)) * 2 - 1).toFloat() }
}
