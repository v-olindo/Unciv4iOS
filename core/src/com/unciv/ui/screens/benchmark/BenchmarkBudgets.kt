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
        "early" to Measured(of(94, 104, 104), of(184, 372, 372), of(15, 16, 16), of(28, 31, 32)),
        "late-open" to Measured(of(183, 192, 192), of(783, 940, 998), of(16, 17, 17), of(31, 35, 36)),
        "late-far" to Measured(of(186, 186, 186), of(724, 797, 797), of(12, 13, 13), of(28, 31, 32)),
        "late-middle" to Measured(of(188, 194, 194), of(930, 1183, 1181), of(16, 17, 17), of(31, 34, 35)),
        "late-near" to Measured(of(135, 133, 133), of(726, 932, 1130), of(15, 16, 16), of(28, 31, 32)),
        "late-zoom" to Measured(of(183, 182, 182), of(794, 937, 997), of(16, 17, 17), of(31, 35, 36)),
        "screens" to Measured(of(19, 19, 19), of(38, 38, 38), of(4, 4, 4), of(21, 21, 21)),
        "turn-281" to Measured(of(195, 205, 205), of(775, 959, 1381), of(16, 17, 21), of(30, 34, 37)),
        "turn-282" to Measured(of(133, 142, 184), of(770, 950, 1394), of(16, 17, 21), of(30, 35, 37)),
        "strike" to Measured(of(136, 150, 154), of(773, 971, 1200), of(16, 17, 21), of(30, 34, 37)),
        "stress" to Measured(of(105, 121, 122), of(407, 777, 857), of(15, 16, 16), of(23, 26, 28)),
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
