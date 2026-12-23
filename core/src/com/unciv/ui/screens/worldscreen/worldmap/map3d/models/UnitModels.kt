package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.Texture.TextureWrap
import com.badlogic.gdx.graphics.g3d.Model
import com.badlogic.gdx.graphics.g3d.ModelInstance
import com.badlogic.gdx.graphics.g3d.model.NodePart
import com.badlogic.gdx.graphics.g3d.utils.AnimationController
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.math.collision.BoundingBox
import com.badlogic.gdx.utils.Disposable
import com.badlogic.gdx.utils.JsonReader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DShaders
import com.unciv.utils.Log
import com.unciv.view.ForeignMapUnitView
import kotlin.math.abs

/**
 *  Decides which model file stands for a unit. The 3D counterpart of
 *  [TileSetStrings.getUnitImageLocation][com.unciv.ui.components.tilegroups.TileSetStrings.getUnitImageLocation]:
 *  the nation's own version first, then its culture's, then the generic one, then the same for the unit it replaces.
 */
class UnitModelLookup(private val exists: (String) -> Boolean, private val cultureOf: (String) -> String?) {
    /**
     *  @param style The nation's style from the ruleset, which wins over the built-in culture groups. May be empty.
     *  @return Name of a model, or `null` if the unit has none and needs its sprite
     */
    fun find(unit: String, nation: String, style: String, replaces: String?, era: Int = 0): String? {
        val culture = style.ifEmpty { cultureOf(nation) }
        for (name in listOfNotNull(unit, replaces)) {
            // Civilians and generals dress for their time. Their models are made for fewer cultures.
            for ((since, suffix) in LATER_DRESS[name].orEmpty()) {
                if (era < since || !exists("$name-$suffix")) continue
                return listOfNotNull("$name-$suffix-$nation", culture?.let { "$name-$suffix-$it" }, SIMILAR[culture]?.let { "$name-$suffix-$it" }).firstOrNull(exists) ?: "$name-$suffix"
            }
            val candidates = listOfNotNull("$name-$nation", culture?.let { "$name-$it" }, name)
            candidates.firstOrNull(exists)?.let { return it }
        }
        return null
    }

    companion object {
        /** From which era on (its number) there is another model of the same unit, latest first. See tools/models3d/later_life.py and later_people.py. */
        private val LATER_DRESS = mapOf(
            "Worker" to listOf(5 to "Modern", 4 to "Industrial"),
            "Settler" to listOf(4 to "Industrial"),
            "Great General" to listOf(5 to "Modern", 3 to "Powder"),
            "Great Admiral" to listOf(5 to "Modern", 4 to "Industrial", 3 to "Powder"),
            "Great Artist" to listOf(5 to "Modern", 4 to "Industrial"),
            "Great Scientist" to listOf(5 to "Modern", 4 to "Industrial"),
            "Great Merchant" to listOf(5 to "Modern", 4 to "Industrial"),
            "Great Engineer" to listOf(5 to "Modern", 4 to "Industrial"),
            "Great Prophet" to listOf(5 to "Modern"),
            "Missionary" to listOf(5 to "Modern", 4 to "Industrial"),
            "Inquisitor" to listOf(4 to "Industrial"),
            "Work Boats" to listOf(5 to "Modern", 4 to "Industrial")
        )
        /** Where people look much the same, for models that are not made for each culture */
        private val SIMILAR = mapOf("Steppe" to "EastAsia", "Egypt" to "NearEast", "NorthAmerica" to "Andes", "Mesoamerica" to "Andes", "Oceania" to "Andes")
    }
}

/** One loaded model, shared by every unit using it. The detailed mesh is loaded and dropped by [UnitModels] as needed. */
class UnitModel(private val model: Model, private val file: FileHandle) : Disposable {
    private val instance = ModelInstance(model)
    private val controller = AnimationController(instance)
    private val part: NodePart = instance.nodes.first { it.id == "figure" }.parts.first()
    private val boneValues = FloatArray(part.bones.size * 16)
    private val passing = part.bones.indices.filter { part.invBoneBindTransforms.getKeyAt(it).id in PASSING }
    /** Those of them that wait under the ground. Shots do fly far. */
    private val waiting = passing.filter { part.invBoneBindTransforms.getKeyAt(it).id != "shot" }
    private val place = Vector3()

    private var hasDetail = PackedModel.hasDetail(file)
    private var detail: Mesh? = null
    /** Frame of [UnitModels] in which it was last drawn */
    internal var lastDrawn = 0
    val detailTriangles get() = (detail?.numIndices ?: 0) / 3
    val detailVertices get() = detail?.numVertices ?: 0
    internal val wantsDetail get() = hasDetail && detail == null
    internal val detailBytes get() = detail?.let { it.numVertices * it.vertexSize + it.numIndices * 2 } ?: 0

    internal fun loadDetail() = try {
        detail = PackedModel.upload(PackedModel.loadDetail(file))
    } catch (ex: Throwable) {
        Log.error("Cannot load the details of 3D model ${file.nameWithoutExtension()}", ex)
        hasDetail = false
    }

    internal fun dropDetail() {
        detail?.dispose()
        detail = null
    }

    /** Where each figure of the unit stands, relative to the unit. Set by the model's "slot" nodes. */
    val formation: List<Vector3> = instance.nodes.filter { it.id.startsWith("slot") }.map { it.translation }.ifEmpty { listOf(Vector3()) }

    /** Long models, such as ships and chariots, rest with their side to the player */
    val isBroadside = instance.getNode("broadside") != null

    /** Runs on tracks: it has a row of wheels */
    val isTracked = part.invBoneBindTransforms.keys().count { it.id.startsWith("axle") } >= 4

    private val bounds = measure()
    val height get() = bounds.max.y

    init {
        require(part.bones.size <= Map3DShaders.MAX_BONES) { "Model has ${part.bones.size} bones, the shader takes ${Map3DShaders.MAX_BONES}" }
    }

    /** What the last call to [draw] drew */
    var triangles = 0
        private set
    var vertices = 0
        private set

    fun hasClip(name: String) = instance.getAnimation(name) != null

    /** Poses the figure. Models without this animation keep their pose. */
    fun pose(animation: String, time: Float) {
        val found = instance.getAnimation(animation) ?: return
        if (controller.current?.animation !== found) controller.setAnimation(animation, -1)
        controller.current.time = time.mod(found.duration)
        controller.update(0f)
        for ((i, bone) in part.bones.withIndex()) System.arraycopy(bone.`val`, 0, boneValues, i * 16, 16)
        // What waits for its moment does so far below. That is not deep enough for what flies, is drawn small or rolls over: it has no size then.
        for (i in waiting) {
            val node = part.invBoneBindTransforms.getKeyAt(i)
            if (node.localTransform.getTranslation(place).dst2(node.translation) < BURIED * BURIED) continue
            boneValues.fill(0f, i * 16, i * 16 + 15)
            boneValues[i * 16 + 15] = 1f
        }
    }

    fun draw(shader: ShaderProgram, world: Matrix4, inDetail: Boolean) {
        shader.setUniformMatrix("u_world", world)
        shader.setUniformMatrix4fv("u_bones[0]", boneValues, 0, boneValues.size)
        val near = if (inDetail) detail else null
        val mesh = near ?: part.meshPart.mesh
        val offset = if (near == null) part.meshPart.offset else 0
        val size = near?.numIndices ?: part.meshPart.size
        mesh.render(shader, GL20.GL_TRIANGLES, offset, size)
        triangles = size / 3
        vertices = near?.numVertices ?: part.meshPart.mesh.numVertices
    }

    /** Size at rest, without what only appears for a moment: flashes, smoke and shots */
    private fun measure(): BoundingBox {
        val hidden = passing
        val mesh = part.meshPart.mesh
        val stride = mesh.vertexSize / 4
        val vertices = FloatArray(mesh.numVertices * stride)
        mesh.getVertices(vertices)
        val out = BoundingBox().inf()
        for (at in vertices.indices step stride)
            if (PackedModel.boneOf(vertices, at) !in hidden) out.ext(vertices[at], vertices[at + 1], vertices[at + 2])
        return out
    }

    /** Length and width, whichever way it is turned */
    fun outline(out: Vector2): Vector2 = out.set(bounds.depth, bounds.width)

    /** Width and depth on the map when turned by [heading] degrees */
    fun footprint(heading: Float, out: Vector2): Vector2 {
        val sin = abs(MathUtils.sinDeg(heading))
        val cos = abs(MathUtils.cosDeg(heading))
        return out.set(bounds.width * cos + bounds.depth * sin, bounds.width * sin + bounds.depth * cos)
    }

    override fun dispose() {
        dropDetail()
        model.dispose()
    }

    private companion object {
        val PASSING = setOf("flash", "smoke", "shot")
        /** Away from its place: a good deal less than the 6 metres of `BURIED` in tools/models3d/rigs.py, as models are written smaller than life */
        const val BURIED = 2f
    }
}

/**
 *  Loads unit models on first use. A model that cannot be read is reported once and its unit falls back to the sprite.
 *
 *  Up close, units change to their detailed mesh. Those are loaded a few at a time so that no frame takes long (until then the simple mesh is shown),
 *  and the ones not in view go first when they take more than [DETAIL_MEMORY].
 */
class UnitModels : Disposable {
    private val cultures = HashMap<String, String>()
    private val lookup = UnitModelLookup({ fileOf(it).exists() }, cultures::get)
    private val names = HashMap<String, String?>()
    private val models = HashMap<String, UnitModel?>()
    private val surface = Texture(Gdx.files.internal("$FOLDER/Surface.png"), true)

    private var frame = 0
    /** Nanoseconds spent loading details in this frame */
    private var loading = 0L
    private var detailBytes = 0L

    /** To be called once per frame, before drawing */
    fun startFrame() {
        frame++
        loading = 0L
        if (detailBytes <= DETAIL_MEMORY) return
        for (model in models.values.filterNotNull().filter { it.detailBytes > 0 && it.lastDrawn < frame - 1 }.sortedBy { it.lastDrawn }) {
            detailBytes -= model.detailBytes
            model.dropDetail()
            if (detailBytes <= DETAIL_MEMORY) break
        }
    }

    /** Whether the detailed mesh of a model about to be drawn is there. If not, it may take a few frames. */
    fun obtainDetail(model: UnitModel): Boolean {
        model.lastDrawn = frame
        if (model.wantsDetail) {
            if (loading < LOADING_NANOS) {
                val start = System.nanoTime()
                model.loadDetail()
                loading += System.nanoTime() - start
                detailBytes += model.detailBytes
            } else Gdx.graphics.requestRendering() // the others come in the next frames
        }
        return model.detailTriangles > 0
    }

    init {
        surface.setFilter(TextureFilter.MipMapLinearLinear, TextureFilter.Linear)
        surface.setWrap(TextureWrap.Repeat, TextureWrap.Repeat)
        val cultureFile = Gdx.files.internal("$FOLDER/Cultures.json")
        if (cultureFile.exists())
            for (culture in JsonReader().parse(cultureFile))
                for (nation in culture) cultures[nation.asString()] = culture.name
    }

    fun find(unit: ForeignMapUnitView): UnitModel? {
        val nation = unit.civName
        if (unit.isEmbarked()) {
            val base = if (unit.isCivilian()) "EmbarkedUnit-Civilian" else "EmbarkedUnit-Military"
            val era = unit.civ().getEraNumber()
            return get(if (era <= LAST_ERA_OF_OARS) base else if (era <= LAST_ERA_OF_SAIL) "$base-Sail" else "$base-Steam", unit, nation, null)
        }
        return get(unit.name, unit, nation, unit.getBaseUnit().replaces)
    }

    private fun get(base: String, unit: ForeignMapUnitView, nation: String, replaces: String?): UnitModel? {
        // Both remember what is not there, too: getOrPut would look for it again every time
        val era = unit.civ().getEraNumber()
        val key = "$base-$nation-$era"
        if (key !in names) names[key] = lookup.find(base, nation, unit.civ().getStyle(), replaces, era)
        val name = names[key] ?: return null
        if (name !in models) models[name] = load(name)
        return models[name]
    }

    private fun load(name: String): UnitModel? = try {
        val file = fileOf(name)
        UnitModel(Model(PackedModel.load(file)), file)
    } catch (ex: Throwable) { // too little memory should cost one model, not the map
        Log.error("Cannot load 3D model $name", ex)
        null
    }

    private fun fileOf(name: String) = Gdx.files.internal("$FOLDER/Units/$name.${PackedModel.EXTENSION}")

    override fun dispose() {
        for (model in models.values) model?.dispose()
        models.clear()
        surface.dispose()
    }

    /** Once per frame, before drawing any unit */
    fun bindSurface(shader: ShaderProgram) {
        if (!shader.hasUniform("u_surface")) return // Economy quality does without
        surface.bind(SURFACE_UNIT)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        shader.setUniformi("u_surface", SURFACE_UNIT)
    }

    companion object {
        const val FOLDER = "Models3D"
        private const val LAST_ERA_OF_OARS = 2 // Medieval
        private const val LAST_ERA_OF_SAIL = 3 // Renaissance

        /** Time per frame for loading details. No more are started once it is used up, so there is always at least one. */
        private const val LOADING_NANOS = 6_000_000L
        /** Of the GPU, for details. More than one screen of different units takes, as those in view are never dropped. */
        private const val DETAIL_MEMORY = 48_000_000L

        /** Out of the way of the textures the map uses */
        private const val SURFACE_UNIT = 5

        fun setNationColors(shader: ShaderProgram, outer: Color, inner: Color) {
            shader.setUniformf("u_nation1", outer.r, outer.g, outer.b)
            shader.setUniformf("u_nation2", inner.r, inner.g, inner.b)
        }
    }
}
