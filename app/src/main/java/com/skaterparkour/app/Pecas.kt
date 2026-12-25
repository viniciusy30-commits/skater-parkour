package com.skaterparkour.app

/**
 * Peças dos dois personagens (cabelo, rosto, blusa, calça e tênis), geradas por tools/personagem/pecas.py.
 * Os dois usam o mesmo esqueleto e a mesma pose, então qualquer combinação anima igual.
 */
class Pecas(bytes: ByteArray) {
    private val partes = HashMap<Int, ModelData.Prim>()

    init {
        val r = Bin(bytes); r.magic("PEC1")
        repeat(r.i()) {
            val modelo = r.i(); val parte = r.i(); val nv = r.i(); val ni = r.i()
            val pos = r.floats(nv * 3); val nrm = r.floats(nv * 3); val uv = r.floats(nv * 2); val w = r.floats(nv * 4)
            val j = r.shorts(nv * 4); val idx = r.ints(ni)
            partes[modelo * TOTAL + parte] = ModelData.Prim(pos, nrm, uv, w, j, idx, modelo)
        }
    }

    /** junta as peças escolhidas; `modelos` na mesma ordem usada pelo script (0 = clássica, 1 = rebel) */
    fun montar(escolha: IntArray, modelos: List<ModelData>): GpuModel {
        val usados = escolha.distinct()
        val texturas = usados.map { modelos[it].textures[0] }
        val lista = (0 until TOTAL).map { parte ->
            val p = partes.getValue(escolha[parte] * TOTAL + parte)
            ModelData.Prim(p.pos, p.nrm, p.uv, p.wts, p.jnt, p.idx, usados.indexOf(escolha[parte]))
        }
        return GpuModel(modelos[0].joints.size, texturas, lista)
    }

    companion object {
        const val TOTAL = 5
        val PARTES = arrayOf("Cabelo", "Rosto", "Blusa", "Calça", "Tênis")
        val OPCOES = arrayOf(
            arrayOf("Verde com óculos", "Preto"),
            arrayOf("Clássico", "Rebel"),
            arrayOf("Holográfica", "Couro preto"),
            arrayOf("Clássica", "Rebel"),
            arrayOf("Neon", "Preto e branco"))
    }
}
