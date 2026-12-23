package com.unciv.ui.theme

/**
 *  How the painting of one leader moves: the contents of `ExtraImages/LeaderAnim/<leader>.anim`.
 *  The format and the arithmetic are in docs/ios-port/Leader-animation.md; `tools/portraits/anim.py` writes the files.
 *
 *  A net of [nodes] x [nodes] cells lies over the painting of [size] pixels. Crossing (i, j) rests at pixel (i, j) * [cell]
 *  from the top left. A [Field] says how far each crossing moves, a [Piece] where another painting of part of the face is in the sheet.
 */
class LeaderAnimData private constructor(
    val size: Int,
    val nodes: Int,
    val sheetWidth: Int,
    val sheetHeight: Int,
    val fields: List<Field>,
    val pieces: List<Piece>
) {
    /** Crossings along one side of the net */
    val side = nodes + 1
    val cell = size.toFloat() / nodes

    /**
     *  The motion of the crossings in a rectangle of the net, in pixels of the painting with y downwards, for a weight of one.
     *  Outside of the rectangle nothing moves. Fields that were stored on the coarse net cover the whole net here.
     */
    class Field(val name: String, val x0: Int, val y0: Int, val columns: Int, val rows: Int, private val moves: FloatArray) {
        private fun index(i: Int, j: Int) =
            if (i < x0 || j < y0 || i >= x0 + columns || j >= y0 + rows) -1 else ((j - y0) * columns + i - x0) * 2

        fun dx(i: Int, j: Int): Float = index(i, j).let { if (it < 0) 0f else moves[it] }
        fun dy(i: Int, j: Int): Float = index(i, j).let { if (it < 0) 0f else moves[it + 1] }

        /** @param net x and y for each crossing of the whole net, row by row, [side] crossings in a row */
        fun addTo(net: FloatArray, side: Int, weight: Float) {
            if (weight == 0f) return
            var from = 0
            for (row in 0 until rows) {
                var to = ((y0 + row) * side + x0) * 2
                for (k in 0 until columns * 2) net[to++] += moves[from++] * weight
            }
        }
    }

    /**
     *  Part of the face painted anew: with another expression, or with the eyes shut or looking aside. It covers [columns] x [rows]
     *  crossings from ([x0], [y0]); that crossing is at pixel ([sheetX], [sheetY]) of the sheet, and the scale is that of the painting.
     *  @param made The [fields] that lead from the painting to this piece, as indices
     */
    class Piece(val name: String, val x0: Int, val y0: Int, val columns: Int, val rows: Int, val sheetX: Int, val sheetY: Int, val made: IntArray)

    fun fieldIndex(name: String) = fields.indexOfFirst { it.name == name }
    fun pieceIndex(name: String) = pieces.indexOfFirst { it.name == name }

    private class Malformed(message: String) : Exception(message)

    /** Big-endian, and never beyond the end */
    private class Reader(private val bytes: ByteArray) {
        var at = 0
        val isAtEnd get() = at == bytes.size
        fun need(count: Int) { if (count < 0 || at + count > bytes.size) throw Malformed("ends after $at bytes") }
        fun u8(): Int { need(1); return bytes[at++].toInt() and 0xff }
        fun i8(): Int = bytes[at++].toInt()
        fun u16(): Int = (u8() shl 8) or u8()
        fun f32(): Float = java.lang.Float.intBitsToFloat((u16() shl 16) or u16())
        fun text(): String {
            val length = u8()
            need(length)
            val chars = CharArray(length) { (bytes[at + it].toInt() and 0x7f).toChar() }
            at += length
            return String(chars)
        }
    }

    companion object {
        /** Why the last [parse] returned `null`, for the log */
        var lastError = ""
            private set

        /** @return `null` if this is not a file we can use. Then the painting stays still. */
        fun parse(bytes: ByteArray): LeaderAnimData? = try {
            read(Reader(bytes))
        } catch (ex: Malformed) {
            lastError = ex.message ?: ""
            null
        }

        private fun check(isFine: Boolean, message: () -> String) { if (!isFine) throw Malformed(message()) }

        private fun read(reader: Reader): LeaderAnimData {
            reader.need(4)
            check((0..3).all { reader.u8() == "ULA1"[it].code }) { "is not a leader animation, or of a later kind" }
            val size = reader.u16()
            val nodes = reader.u8()
            val coarse = reader.u8()
            val sheetWidth = reader.u16()
            val sheetHeight = reader.u16()
            check(size > 0 && nodes > 0 && coarse > 0 && sheetWidth > 0 && sheetHeight > 0) { "has an empty net or sheet" }
            val side = nodes + 1

            val fields = ArrayList<Field>()
            repeat(reader.u8()) {
                val name = reader.text()
                val isWide = reader.u8() != 0
                val x0 = reader.u8()
                val y0 = reader.u8()
                val columns = reader.u8()
                val rows = reader.u8()
                val scale = reader.f32()
                check(!scale.isNaN() && !scale.isInfinite()) { "field $name has no scale" }
                check(fields.none { it.name == name }) { "has field $name twice" }
                if (isWide) check(x0 == 0 && y0 == 0 && columns == coarse + 1 && rows == coarse + 1) { "field $name does not cover the coarse net" }
                else check(x0 + columns <= side && y0 + rows <= side) { "field $name reaches beyond the net" }
                reader.need(columns * rows * 2)
                val stored = FloatArray(columns * rows * 2) { reader.i8() * scale }
                fields += if (isWide) Field(name, 0, 0, side, side, spread(stored, coarse, nodes))
                    else Field(name, x0, y0, columns, rows, stored)
            }

            val pieces = ArrayList<Piece>()
            repeat(reader.u8()) {
                val name = reader.text()
                val x0 = reader.u8()
                val y0 = reader.u8()
                val columns = reader.u8()
                val rows = reader.u8()
                val sheetX = reader.u16()
                val sheetY = reader.u16()
                check(columns >= 2 && rows >= 2 && x0 + columns <= side && y0 + rows <= side) { "piece $name reaches beyond the net" }
                val cell = size.toFloat() / nodes
                check(sheetX + (columns - 1) * cell <= sheetWidth && sheetY + (rows - 1) * cell <= sheetHeight) { "piece $name reaches beyond the sheet" }
                val made = IntArray(reader.u8()) {
                    val field = reader.text()
                    fields.indexOfFirst { it.name == field }.also { index -> check(index >= 0) { "piece $name is made of unknown $field" } }
                }
                pieces += Piece(name, x0, y0, columns, rows, sheetX, sheetY, made)
            }
            check(reader.isAtEnd) { "goes on after its end" }
            return LeaderAnimData(size, nodes, sheetWidth, sheetHeight, fields, pieces)
        }

        /** From all crossings of the coarse net to all of the fine one, linear in between */
        fun spread(stored: FloatArray, coarse: Int, nodes: Int): FloatArray {
            val coarseSide = coarse + 1
            val side = nodes + 1
            val result = FloatArray(side * side * 2)
            for (j in 0..nodes) {
                val v = j * coarse.toFloat() / nodes
                val row = v.toInt().coerceAtMost(coarse - 1)
                val down = v - row
                for (i in 0..nodes) {
                    val u = i * coarse.toFloat() / nodes
                    val column = u.toInt().coerceAtMost(coarse - 1)
                    val right = u - column
                    val from = (row * coarseSide + column) * 2
                    val to = (j * side + i) * 2
                    for (k in 0..1) {
                        val above = stored[from + k] * (1 - right) + stored[from + 2 + k] * right
                        val below = stored[from + coarseSide * 2 + k] * (1 - right) + stored[from + coarseSide * 2 + 2 + k] * right
                        result[to + k] = above * (1 - down) + below * down
                    }
                }
            }
            return result
        }
    }
}

/**
 *  The state of a painting at one moment: a weight for each field, an opacity for each piece, and from those where the crossings are.
 *  Plain arithmetic, for [LeaderAnimMesh] to draw.
 */
class LeaderAnimPose(val data: LeaderAnimData) {
    val fieldWeights = FloatArray(data.fields.size)
    val pieceOpacity = FloatArray(data.pieces.size)
    /** x and y of each crossing in pixels of the painting, from the top left, row by row */
    val positions = FloatArray(data.side * data.side * 2)

    /** How much of its motion a crossing takes part in: less near the border, so that the painting stays in its frame */
    private val hold = FloatArray(data.side * data.side) {
        val i = it % data.side
        val j = it / data.side
        (minOf(i, j, data.nodes - i, data.nodes - j) / HELD_CROSSINGS.toFloat()).coerceAtMost(1f)
    }
    // The moods that have their own closed eyes
    private val blinkMoods = data.pieces.map { it.name }.filter { it.endsWith(BLINK_SUFFIX) }.map { it.removeSuffix(BLINK_SUFFIX) }

    init {
        computePositions()
    }

    /**
     *  @param weightOf From the name of a field, or of a piece that is not part of a blink, to its weight.
     *      The lids close with `blink`; over a mood of more than one half they are those painted for that mood.
     */
    fun set(weightOf: (String) -> Float) {
        for ((index, field) in data.fields.withIndex()) fieldWeights[index] = weightOf(field.name)
        val blink = weightOf(BLINK)
        var mood: String? = null
        var most = 0.5f
        for (candidate in blinkMoods) {
            val weight = weightOf(candidate)
            if (weight > most) { most = weight; mood = candidate }
        }
        val lids = if (mood == null) BLINK else mood + BLINK_SUFFIX
        for ((index, piece) in data.pieces.withIndex()) pieceOpacity[index] = when {
            piece.name == lids -> blink
            piece.name == BLINK || piece.name.endsWith(BLINK_SUFFIX) -> 0f
            else -> weightOf(piece.name)
        }.coerceIn(0f, 1f)
    }

    fun computePositions() {
        positions.fill(0f)
        for ((index, field) in data.fields.withIndex()) field.addTo(positions, data.side, fieldWeights[index])
        var at = 0
        for (j in 0 until data.side) for (i in 0 until data.side) {
            val part = hold[at / 2]
            positions[at] = i * data.cell + positions[at] * part
            positions[at + 1] = j * data.cell + positions[at + 1] * part
            at += 2
        }
    }

    companion object {
        const val BLINK = "blink"
        const val BLINK_SUFFIX = "-blink"
        /** The border itself does not move, and this many crossings in everything does */
        const val HELD_CROSSINGS = 4
    }
}
