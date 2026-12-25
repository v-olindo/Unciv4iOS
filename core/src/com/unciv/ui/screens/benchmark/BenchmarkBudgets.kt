package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.unciv.models.metadata.GameSettings.Map3DQuality
import kotlin.math.ceil

/** Above [warn] somebody should know why, above [fail] it is not to go out */
class Budget(val warn: Double, val fail: Double)

/**
 *  What the game may ask of a phone in each scene of the benchmark. Not what a phone can do, which nobody has measured yet, but what the game
 *  needed on 25 December 2026, at the pixels of an iPhone 16 Pro, with some headroom: it must not get heavier without anybody noticing.
 *
 *  To calibrate anew after a change that is worth its cost, or when the owner's iPhone 16 Pro has shown what it can take: see docs/ios-port/Benchmark.md.
 */
object BenchmarkBudgets {
    private class Values(val economy: Int, val balanced: Int, val full: Int) {
        fun of(quality: Map3DQuality) = when (quality) {
            Map3DQuality.Economy -> economy
            Map3DQuality.Balanced -> balanced
            Map3DQuality.Full -> full
        }
    }
    private fun of(economy: Int, balanced: Int, full: Int) = Values(economy, balanced, full)

    /** The highest of landscape and portrait. Triangles in thousands. */
    private class Measured(val drawCalls: Values, val triangles: Values, val shaderSwitches: Values, val textureBindings: Values)

    /** Printed by `scripts/benchmark-table.py --budgets` */
    private val measured = mapOf(
        "early" to Measured(of(94, 104, 137), of(184, 372, 484), of(15, 16, 19), of(27, 31, 34)),
        "late-open" to Measured(of(183, 192, 288), of(783, 941, 1439), of(16, 17, 21), of(30, 34, 37)),
        "late-far" to Measured(of(186, 186, 312), of(724, 797, 1394), of(12, 13, 16), of(28, 31, 34)),
        "late-middle" to Measured(of(187, 194, 288), of(930, 1182, 1723), of(16, 17, 21), of(31, 34, 37)),
        "late-near" to Measured(of(134, 133, 208), of(726, 932, 1740), of(15, 16, 19), of(28, 31, 34)),
        "late-zoom" to Measured(of(182, 182, 274), of(794, 937, 1446), of(16, 17, 21), of(31, 35, 38)),
        "screens" to Measured(of(19, 19, 19), of(38, 38, 38), of(4, 4, 4), of(21, 21, 21)),
        "turn-281" to Measured(of(196, 205, 313), of(775, 959, 1485), of(16, 17, 21), of(30, 34, 37)),
        "turn-282" to Measured(of(200, 208, 312), of(843, 1044, 1595), of(16, 17, 21), of(30, 34, 37)),
        "strike" to Measured(of(137, 151, 194), of(796, 991, 1484), of(16, 17, 21), of(30, 34, 37)),
        "stress" to Measured(of(106, 122, 208), of(408, 800, 1056), of(15, 16, 19), of(22, 26, 29)),
    )
    val SCENES = measured.keys

    /** `Map3DScene.MESH_BUDGET_BYTES`: beyond it the map gives up what is not in view, so more means that it did not work */
    private val meshes = Budget(48.5, 53.0)
    /** Of the scene that needs most */
    private val textures = of(24, 31, 55)
    /** Of the desktop's Java, and only judged there. Finds leaks, no more. */
    private const val HEAP = 170

    /** @return `null` where there is nothing to hold it against */
    fun of(scene: String, quality: Map3DQuality, metric: Metric): Budget? {
        if (metric == Metric.GlErrors) return Budget(0.0, 0.0)
        if (metric == Metric.HeapMegabytes)
            return if (Gdx.app?.type == Application.ApplicationType.iOS || Gdx.app?.type == Application.ApplicationType.Android) null else withHeadroom(HEAP.toDouble(), 0.0)
        val row = measured[scene] ?: return null
        return when (metric) {
            Metric.DrawCalls -> withHeadroom(row.drawCalls.of(quality).toDouble(), 2.0)
            Metric.Triangles -> withHeadroom(row.triangles.of(quality) * 1000.0, 5000.0)
            Metric.ShaderSwitches -> withHeadroom(row.shaderSwitches.of(quality).toDouble(), 2.0)
            Metric.TextureBindings -> withHeadroom(row.textureBindings.of(quality).toDouble(), 2.0)
            Metric.MeshMegabytes -> meshes
            Metric.TextureMegabytes -> withHeadroom(textures.of(quality).toDouble(), 0.0)
        }
    }

    /** 10% more is worth a warning, 25% more is too much. @param least For small numbers, of which that would be less than one */
    private fun withHeadroom(value: Double, least: Double) = Budget(ceil(value * 1.10 + least), ceil(value * 1.25 + 2 * least))
}
