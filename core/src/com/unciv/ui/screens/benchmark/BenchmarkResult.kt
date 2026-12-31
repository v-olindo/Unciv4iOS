package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.utils.JsonWriter
import com.unciv.models.metadata.GameSettings.Map3DQuality
import java.io.StringWriter

/** What a scene is measured by, apart from time. The same on every device with the same screen. */
enum class Metric(val key: String, val label: String) {
    DrawCalls("drawCalls", "draw calls"),
    Triangles("triangles", "triangles"),
    ShaderSwitches("shaderSwitches", "shader switches"),
    TextureBindings("textureBindings", "texture bindings"),
    MeshMegabytes("meshMB", "MB of meshes"),
    TextureMegabytes("textureMB", "MB of 3D textures"),
    HeapMegabytes("heapMB", "MB of Java heap"),
    GlErrors("glErrors", "GL errors"),
}

enum class Verdict { PASS, WARN, FAIL }

class SceneResult(val id: String, val label: String, val quality: Map3DQuality, val round: Int = 1) {
    /** The highest value anywhere in the scene */
    val metrics = LinkedHashMap<Metric, Double>()
    /** Where in the scene that was */
    val worstPlaces = HashMap<Metric, String>()
    /** Milliseconds */
    val times = LinkedHashMap<String, Float>()
    val facts = LinkedHashMap<String, String>()
    val frames = LinkedHashMap<String, FrameTimes>()
    /** Reasons not to trust the figures */
    val warnings = ArrayList<String>()
    var error: String? = null

    fun atMost(metric: Metric, value: Double, place: String) {
        if (value <= (metrics[metric] ?: -1.0)) return
        metrics[metric] = value
        worstPlaces[metric] = place
    }

    /** The metrics with a budget, as value, warning level and limit, the tightest first */
    fun judged(isPhone: Boolean) = if (!isPhone) emptyList() else metrics.mapNotNull { (metric, value) ->
        BenchmarkBudgets.of(id, quality, metric)?.let { Judged(metric, value, it) }
    }.sortedByDescending { it.share }

    class Judged(val metric: Metric, val value: Double, val budget: Budget) {
        /** Of the limit; what has a limit of 0 is either fine or far too much */
        val share get() = if (budget.fail > 0) value / budget.fail else if (value > 0) 100.0 else 0.0
        val verdict get() = if (value > budget.fail) Verdict.FAIL else if (value > budget.warn) Verdict.WARN else Verdict.PASS
    }

    fun verdict(isPhone: Boolean): Verdict {
        if (error != null) return Verdict.FAIL
        val worst = judged(isPhone).maxOfOrNull { it.verdict } ?: Verdict.PASS
        return if (warnings.isNotEmpty()) maxOf(worst, Verdict.WARN) else worst
    }
}

class BenchmarkReport(val head: Map<String, String>, val device: Map<String, String>, val isPhone: Boolean) {
    val scenes = ArrayList<SceneResult>()
    var isFinished = false
    /** What it is at. If the game is ended from outside, the file still tells. */
    var running: String? = null
    var failure: String? = null
    var seconds = 0f

    val verdict get() = when {
        failure != null || !isFinished -> Verdict.FAIL
        else -> scenes.maxOfOrNull { it.verdict(isPhone) } ?: Verdict.FAIL
    }

    /** Written by hand, not by reflection: the order stays and iOS needs no help to find the classes */
    fun toJson(): String {
        val text = StringWriter()
        val json = JsonWriter(text)
        json.setOutputType(JsonWriter.OutputType.json)
        json.`object`()
        json.set("format", 1)
        json.set("finished", isFinished)
        json.set("verdict", verdict.name)
        running?.let { json.set("running", it) }
        failure?.let { json.set("failure", it) }
        json.set("seconds", tenths(seconds))
        for ((name, value) in head) json.set(name, value)
        json.`object`("device")
        for ((name, value) in device) json.set(name, value)
        json.pop()
        json.array("scenes")
        for (scene in scenes) write(json, scene)
        json.pop()
        json.pop()
        return com.badlogic.gdx.utils.JsonReader().parse(text.toString()).prettyPrint(JsonWriter.OutputType.json, 160) + "\n"
    }

    private fun write(json: JsonWriter, scene: SceneResult) {
        json.`object`()
        json.set("id", scene.id)
        json.set("quality", scene.quality.name)
        if (scene.round > 1) json.set("round", scene.round)
        json.set("label", scene.label)
        json.set("verdict", scene.verdict(isPhone).name)
        scene.error?.let { json.set("error", it) }
        if (scene.warnings.isNotEmpty()) {
            json.array("warnings")
            for (warning in scene.warnings) json.value(warning)
            json.pop()
        }
        json.`object`("metrics")
        for ((metric, value) in scene.metrics) json.set(metric.key, number(value))
        json.pop()
        json.`object`("worstAt")
        for (metric in scene.metrics.keys) scene.worstPlaces[metric]?.let { if (it.isNotEmpty()) json.set(metric.key, it) }
        json.pop()
        json.array("budgets")
        for (it in scene.judged(isPhone)) {
            json.`object`()
            json.set("metric", it.metric.key).set("value", number(it.value)).set("warn", number(it.budget.warn)).set("fail", number(it.budget.fail)).set("verdict", it.verdict.name)
            json.pop()
        }
        json.pop()
        json.`object`("millis")
        for ((name, value) in scene.times) json.set(name, tenths(value))
        json.pop()
        json.`object`("frames")
        for ((name, frames) in scene.frames) {
            json.`object`(name)
            json.set("count", frames.count).set("mean", tenths(frames.mean)).set("p50", tenths(frames.workAt(0.5f))).set("p95", tenths(frames.workAt(0.95f)))
            json.set("p99", tenths(frames.workAt(0.99f))).set("max", tenths(frames.max)).set("over33", frames.over(OVER_30_FPS)).set("over50", frames.over(50f))
            json.set("processorP50", tenths(frames.processorAt(0.5f))).set("processorP95", tenths(frames.processorAt(0.95f))).set("processorMax", tenths(frames.processorAt(1f)))
            frames.gpuAt(0.5f)?.let { json.set("gpuP50", tenths(it)).set("gpuP95", tenths(frames.gpuAt(0.95f)!!)).set("gpuMax", tenths(frames.gpuAt(1f)!!)) }
            frames.garbageAt(0.5f)?.let { json.set("garbageKBP50", tenths(it)).set("garbageKBP95", tenths(frames.garbageAt(0.95f)!!)).set("garbageKBMax", tenths(frames.garbageAt(1f)!!)) }
            json.set("intervalP50", tenths(frames.intervalAt(0.5f))).set("intervalP95", tenths(frames.intervalAt(0.95f))).set("intervalP99", tenths(frames.intervalAt(0.99f))).set("intervalMax", tenths(frames.intervalAt(1f)))
            json.set("intervalsOver50", frames.intervalsOver(50f))
            json.pop()
        }
        json.pop()
        json.`object`("facts")
        for ((name, value) in scene.facts) json.set(name, value)
        json.pop()
        json.pop()
    }

    companion object {
        const val OVER_30_FPS = 1000f / 30

        /** Not String.format, which would write commas in some languages */
        fun tenths(value: Float): Double = Math.round(value * 10.0) / 10.0
        fun number(value: Double): Number = if (value == Math.rint(value)) value.toLong() else Math.round(value * 10) / 10.0
    }
}
