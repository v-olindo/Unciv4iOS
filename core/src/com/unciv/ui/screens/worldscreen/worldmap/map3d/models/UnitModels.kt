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

/**
 *  One model, shared by every unit using it. Its size, formation and the names of its clips are known for good. Its mesh and clips ([Body]) take far more memory: [UnitModels] frees them
 *  when many others have been seen since, and they are read again when it is next posed. The detailed mesh is loaded and dropped by [UnitModels] as needed.
 */
class UnitModel internal constructor(private val file: FileHandle, private val clock: Clock) : Disposable {
    /** Frames since the map was opened. Shared with [UnitModels]. */
    internal class Clock { var frame = 0 }

    private class Body(file: FileHandle) : Disposable {
        private val model = Model(PackedModel.load(file))
        val instance = ModelInstance(model)
        val controller = AnimationController(instance)
        val part: NodePart = instance.nodes.first { it.id == "figure" }.parts.first()
        val boneValues = FloatArray(part.bones.size * 16)
        val passing = part.bones.indices.filter { part.invBoneBindTransforms.getKeyAt(it).id in PASSING }
        /** Those of them that wait under the ground. Shots do fly far. */
        val waiting = passing.filter { part.invBoneBindTransforms.getKeyAt(it).id != "shot" }
        val bytes = part.meshPart.mesh.let { it.numVertices * it.vertexSize + it.numIndices * 2 }

        /** For the crowd, once asked for */
        var far: List<FarShape>? = null
        fun makeFar(): List<FarShape> {
            val mesh = part.meshPart.mesh
            val vertices = FloatArray(mesh.numVertices * mesh.vertexSize / 4)
            mesh.getVertices(vertices)
            val indices = ShortArray(mesh.numIndices)
            mesh.getIndices(indices)
            return FarShape.of(vertices, indices, passing).also { far = it }
        }

        override fun dispose() = model.dispose()
    }

    private var body: Body? = Body(file)
    private val place = Vector3()

    /** Reads it again if it has been freed */
    private fun body(): Body? {
        lastUsed = clock.frame
        if (body == null && canRead) body = try {
            Body(file)
        } catch (ex: Throwable) { // too little memory should cost one model, not the map
            Log.error("Cannot load 3D model ${file.nameWithoutExtension()} again", ex)
            canRead = false
            null
        }
        return body
    }
    private var canRead = true

    internal val hasFarShape get() = body?.far != null
    internal fun makeFarShape() { body()?.makeFar() }

    private var hasDetail = PackedModel.hasDetail(file)
    private var detail: Mesh? = null
    /** Frame of [UnitModels] in which it was last drawn in detail, and at all */
    internal var lastDrawn = 0
    internal var lastUsed = clock.frame
        private set
    val detailTriangles get() = (detail?.numIndices ?: 0) / 3
    val detailVertices get() = detail?.numVertices ?: 0
    internal val wantsDetail get() = hasDetail && detail == null
    internal val detailBytes get() = detail?.let { it.numVertices * it.vertexSize + it.numIndices * 2 } ?: 0
    internal val bodyBytes get() = body?.bytes ?: 0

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

    internal fun dropBody() {
        body?.dispose()
        body = null
    }

    /** Where each figure of the unit stands, relative to the unit. Set by the model's "slot" nodes. */
    val formation: List<Vector3> = body!!.instance.nodes.filter { it.id.startsWith("slot") }.map { Vector3(it.translation) }.ifEmpty { listOf(Vector3()) }

    /** Long models, such as ships and chariots, rest with their side to the player */
    val isBroadside = body!!.instance.getNode("broadside") != null

    /** Runs on tracks: it has a row of wheels */
    val isTracked = body!!.part.invBoneBindTransforms.keys().count { it.id.startsWith("axle") } >= 4

    private val clips = body!!.instance.animations.mapTo(HashSet()) { it.id }
    private val bounds = measure(body!!)
    val height get() = bounds.max.y

    init {
        val bones = body!!.part.bones.size
        require(bones <= Map3DShaders.MAX_BONES) { "Model has $bones bones, the shader takes ${Map3DShaders.MAX_BONES}" }
    }

    /** Whether a flash, smoke or a shot can be seen in the present pose */
    private var isFleetingSeen = false

    /** The simple shape in the outfit of [person], if there is one already */
    internal fun farShape(person: Individual) = body()?.far?.get(person.outfit)

    /** The same as [draw], but into the [crowd] */
    internal fun poseIn(crowd: Crowd, member: Crowd.Member, world: Matrix4, outer: Color, inner: Color, person: Individual, flash: Float) {
        crowd.pose(member, body()?.boneValues ?: return, world, outer, inner, person, flash, isFleetingSeen)
    }

    /** What the last call to [draw] drew */
    var triangles = 0
        private set
    var vertices = 0
        private set

    fun hasClip(name: String) = name in clips

    /** Poses the figure. Models without this animation keep their pose. */
    fun pose(animation: String, time: Float) {
        val body = body() ?: return
        val found = body.instance.getAnimation(animation) ?: return
        if (body.controller.current?.animation !== found) body.controller.setAnimation(animation, -1)
        body.controller.current.time = time.mod(found.duration)
        body.controller.update(0f)
        val boneValues = body.boneValues
        for ((i, bone) in body.part.bones.withIndex()) System.arraycopy(bone.`val`, 0, boneValues, i * 16, 16)
        // What waits for its moment does so far below. That is not deep enough for what flies, is drawn small or rolls over: it has no size then.
        isFleetingSeen = false
        for (i in body.passing) {
            val node = body.part.invBoneBindTransforms.getKeyAt(i)
            if (node.localTransform.getTranslation(place).dst2(node.translation) < BURIED * BURIED) { isFleetingSeen = true; continue }
            if (i !in body.waiting) continue
            boneValues.fill(0f, i * 16, i * 16 + 15)
            boneValues[i * 16 + 15] = 1f
        }
    }

    fun draw(shader: ShaderProgram, world: Matrix4, inDetail: Boolean) {
        triangles = 0
        vertices = 0
        val body = body() ?: return
        shader.setUniformMatrix("u_world", world)
        shader.setUniformMatrix4fv("u_bones[0]", body.boneValues, 0, body.boneValues.size)
        val near = if (inDetail) detail else null
        val part = body.part.meshPart
        val mesh = near ?: part.mesh
        val offset = if (near == null) part.offset else 0
        val size = near?.numIndices ?: part.size
        mesh.render(shader, GL20.GL_TRIANGLES, offset, size)
        triangles = size / 3
        vertices = mesh.numVertices
    }

    /** Size at rest, without what only appears for a moment: flashes, smoke and shots */
    private fun measure(body: Body): BoundingBox {
        val hidden = body.passing
        val mesh = body.part.meshPart.mesh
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
        dropBody()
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
 *  and the ones not in view go first when they take more than [DETAIL_MEMORY]. The same goes for the plain meshes and [BODY_MEMORY].
 */
class UnitModels : Disposable {
    private val cultures = HashMap<String, String>()
    private val lookup = UnitModelLookup({ fileOf(it).exists() }, cultures::get)
    private val names = HashMap<String, String?>()
    private val models = HashMap<String, UnitModel?>()
    private val surface = Texture(Gdx.files.internal("$FOLDER/Surface.png"), true)

    private val clock = UnitModel.Clock()
    /** Nanoseconds spent loading details in this frame */
    private var loading = 0L

    /** To be called once per frame, before drawing */
    fun startFrame() {
        val frame = ++clock.frame
        loading = 0L
        val loaded = models.values.filterNotNull()
        leastRecent(loaded, frame, DETAIL_MEMORY, { it.detailBytes }, { it.lastDrawn }).forEach { it.dropDetail() }
        leastRecent(loaded, frame, BODY_MEMORY, { it.bodyBytes }, { it.lastUsed }).forEach { it.dropBody() }
    }

    /** Whether the detailed mesh of a model about to be drawn is there. If not, it may take a few frames. */
    fun obtainDetail(model: UnitModel): Boolean {
        model.lastDrawn = clock.frame
        if (model.wantsDetail) {
            if (loading < LOADING_NANOS) {
                val start = System.nanoTime()
                model.loadDetail()
                loading += System.nanoTime() - start
            } else Gdx.graphics.requestRendering() // the others come in the next frames
        }
        return model.detailTriangles > 0
    }

    /** Whether a model has the simple shape it needs to join the [Crowd]. Those are made a few per frame, too. */
    fun obtainFarShape(model: UnitModel): Boolean {
        if (model.hasFarShape) return true
        if (loading < LOADING_NANOS) {
            val start = System.nanoTime()
            model.makeFarShape()
            loading += System.nanoTime() - start
        } else Gdx.graphics.requestRendering()
        return model.hasFarShape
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
        UnitModel(fileOf(name), clock)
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

        /** Of the GPU, for the plain meshes: some 250 models. libGDX keeps a copy of its own, and their clips take about as much again. */
        private const val BODY_MEMORY = 24_000_000L

        /** Those to be freed so that the rest fits into [budget], longest unused first. What was in the last frame stays, whatever it takes. */
        fun <T> leastRecent(all: Collection<T>, frame: Int, budget: Long, bytesOf: (T) -> Int, lastUseOf: (T) -> Int): List<T> {
            var bytes = 0L
            for (one in all) bytes += bytesOf(one)
            if (bytes <= budget) return emptyList()
            val out = ArrayList<T>()
            for (one in all.filter { bytesOf(it) > 0 && lastUseOf(it) < frame - 1 }.sortedBy(lastUseOf)) {
                bytes -= bytesOf(one)
                out.add(one)
                if (bytes <= budget) break
            }
            return out
        }

        /** Out of the way of the textures the map uses */
        private const val SURFACE_UNIT = 5

        fun setNationColors(shader: ShaderProgram, outer: Color, inner: Color) {
            shader.setUniformf("u_nation1", outer.r, outer.g, outer.b)
            shader.setUniformf("u_nation2", inner.r, inner.g, inner.b)
        }
    }
}
