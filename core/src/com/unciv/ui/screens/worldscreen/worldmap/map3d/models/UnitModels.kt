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
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.utils.AnimationController
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.math.collision.BoundingBox
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MapPreloader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Waterline
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DShaders
import com.unciv.utils.Concurrency
import com.unciv.utils.Log
import com.unciv.view.ForeignMapUnitView
import java.util.concurrent.FutureTask
import kotlin.math.abs
import kotlin.math.max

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
            for (dress in LATER_DRESS[name].orEmpty()) {
                val suffix = dress.suffix
                if (era < dress.since || !exists("$name-$suffix")) continue
                listOfNotNull("$name-$suffix-$nation", culture?.let { "$name-$suffix-$it" }, SIMILAR[culture]?.let { "$name-$suffix-$it" }).firstOrNull(exists)?.let { return it }
                // Nobody else ever wore that: they keep what they had in the era before
                if (!dress.isWestern || culture !in ELSEWHERE) return "$name-$suffix"
            }
            val candidates = listOfNotNull("$name-$nation", culture?.let { "$name-$it" }, name)
            candidates.firstOrNull(exists)?.let { return it }
        }
        return null
    }

    companion object {
        /** @param isWestern Worn in Europe and by those who came from there. Those [ELSEWHERE] only change into it if there is one of their own. */
        private class Dress(val since: Int, val suffix: String, val isWestern: Boolean = false)
        private val ELSEWHERE = setOf("EastAsia", "SouthAsia", "Oceania", "Steppe", "NearEast", "Egypt", "SubSaharan", "NorthAmerica", "Mesoamerica", "Andes")
        private val GREAT_PEOPLE = listOf(Dress(5, "Modern"), Dress(4, "Industrial"), Dress(3, "Renaissance", true), Dress(2, "Medieval", true))
        /** From which era on (its number) there is another model of the same unit, latest first. See tools/models3d/commanders.py, later_life.py and later_people.py. */
        private val LATER_DRESS = mapOf(
            "Worker" to listOf(Dress(5, "Modern"), Dress(4, "Industrial")),
            "Settler" to listOf(Dress(4, "Industrial")),
            "Great General" to listOf(Dress(5, "Modern"), Dress(4, "Industrial"), Dress(3, "Renaissance", true), Dress(2, "Medieval", true)),
            "Great Admiral" to listOf(Dress(5, "Modern"), Dress(4, "Industrial"), Dress(3, "Powder"), Dress(2, "Medieval")),
            "Great Artist" to GREAT_PEOPLE,
            "Great Scientist" to GREAT_PEOPLE,
            "Great Merchant" to GREAT_PEOPLE,
            "Great Engineer" to GREAT_PEOPLE,
            "Great Prophet" to listOf(Dress(5, "Modern")),
            "Missionary" to listOf(Dress(5, "Modern"), Dress(4, "Industrial")),
            "Inquisitor" to listOf(Dress(4, "Industrial")),
            "Work Boats" to listOf(Dress(5, "Modern"), Dress(4, "Industrial"))
        )
        /** Where people look much the same, for models that are not made for each culture */
        private val SIMILAR = mapOf("Steppe" to "EastAsia", "Egypt" to "NearEast", "NorthAmerica" to "Andes", "Mesoamerica" to "Andes", "Oceania" to "Andes")
    }
}

/**
 *  One model, shared by every unit using it. Its size, formation and the names of its clips are known for good. Its mesh and clips ([Body]) take far more memory: [UnitModels] frees them
 *  when many others have been seen since, and they are read again when it is next posed. The detailed mesh is loaded and dropped by [UnitModels] as needed.
 */
class UnitModel internal constructor(private val file: FileHandle, private val clock: Clock, data: ModelData? = null) : Disposable {
    /** Frames since the map was opened. Shared with [UnitModels]. */
    internal class Clock { var frame = 0 }

    private class Body(file: FileHandle, read: ModelData? = null) : Disposable {
        private val data = read ?: MapPreloader.takeModel(file) ?: PackedModel.load(file)
        val parts = EngineParts.addTo(data)
        private val hasBag = EngineParts.hasBag(data)
        private val hasWheels = EngineParts.hasWheel(data, "axleF")
        private val model = Model(data)
        val instance = ModelInstance(model)
        val controller = AnimationController(instance)
        val part: NodePart = instance.nodes.first { it.id == "figure" }.parts.first()
        val boneValues = FloatArray(part.bones.size * 16)
        val passing = part.bones.indices.filter { part.invBoneBindTransforms.getKeyAt(it).id in PASSING }
        private val raised = part.bones.indices.filter { part.invBoneBindTransforms.getKeyAt(it).id.let { name -> name.startsWith("fore") || name.startsWith("hand") } && "Leg" !in part.invBoneBindTransforms.getKeyAt(it).id && "Shin" !in part.invBoneBindTransforms.getKeyAt(it).id }
        /** Those of them that wait under the ground. Shots do fly far. */
        val waiting = passing.filter { part.invBoneBindTransforms.getKeyAt(it).id != "shot" }
        /** See [PackedModel.stretches] */
        val stretches = data.meshes[0].let { PackedModel.stretches(it.vertices, it.parts[0].indices) }
        val bytes = part.meshPart.mesh.let { it.numVertices * it.vertexSize + it.numIndices * 2 }

        /** How it moves. Made when it first does. */
        val gaits by lazy(LazyThreadSafetyMode.NONE) { Gaits(part, instance.animations, hasStores = parts?.hasStores == true, hasWheels = hasWheels, hasCarriage = parts?.hasCarriage == true, gripY = parts?.gripY ?: 0f, gripZ = parts?.gripZ ?: 0f, hasBag = hasBag) }
        /** How its sails are drawn up, `null` if they cannot be */
        val furling by lazy(LazyThreadSafetyMode.NONE) { Furling.of(part, instance.animations) }

        /** For the crowd, once asked for: usual ones, and simpler ones for farther away */
        val far = arrayOfNulls<List<FarShape>>(2)
        fun makeFar(isFarther: Boolean) {
            val mesh = part.meshPart.mesh
            val vertices = FloatArray(mesh.numVertices * mesh.vertexSize / 4)
            mesh.getVertices(vertices)
            val indices = ShortArray(mesh.numIndices)
            mesh.getIndices(indices)
            far[if (isFarther) 1 else 0] = FarShape.of(vertices, indices, passing, if (isFarther) FarShape.FARTHER_CELL else FarShape.CELL, raised)
        }

        override fun dispose() = model.dispose()
    }

    private var body: Body? = Body(file, data)
    /** Never changes, so the thread that reads details may use it */
    private val parts = body!!.parts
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

    internal fun hasFarShape(isFarther: Boolean) = body?.far?.get(if (isFarther) 1 else 0) != null
    internal fun makeFarShape(isFarther: Boolean) { body()?.makeFar(isFarther) }

    private var hasDetail = PackedModel.hasDetail(file)
    private var detail: Mesh? = null
    private var detailStretches: IntArray? = null
    /** Its vertices say where on a picture they are, not how a pattern lies on them */
    private var hasPlaces = false
    /** Frame of [UnitModels] in which it was last drawn in detail, and at all */
    internal var lastDrawn = 0
    internal var lastPictured = 0
    internal var lastFaded = 0
    internal var lastUsed = clock.frame
        private set
    /** Of one person */
    val detailTriangles get() = (detailStretches?.let { (0..2).maxOf { k -> it[k * 2 + 1] - it[k * 2] } } ?: detail?.numIndices ?: 0) / 3
    val detailVertices get() = detail?.numVertices ?: 0
    internal val wantsDetail get() = hasDetail && detail == null
    internal val detailBytes get() = detail?.let { it.numVertices * it.vertexSize + it.numIndices * 2 } ?: 0
    internal val bodyBytes get() = body?.bytes ?: 0

    private var reading: FutureTask<ModelMesh>? = null

    /** Colours and relief of models that were modelled and baked in Blender, for those who pinch in to look at them, see [UnitModels.obtainPictures]. Peoples who wear the same share the files. */
    private var pictures: kotlin.Array<Texture>? = null
    private var isPictured = false
    /** How much of them is seen: they come in gently, over the same colours in the corners of the mesh */
    private var pictureShare = 0f
    internal val wantsPictures get() = isPictured && pictures == null
    internal val pictureBytes get() = pictures?.sumOf { UnitPictures.bytesOf(it) } ?: 0

    internal fun loadPictures() {
        pictures = UnitPictures.load(file.sibling(PackedModel.baseOf(file)))
        pictureShare = 0f
        if (pictures == null) isPictured = false
    }

    /** @return whether there is more to come */
    internal fun fadePictures(delta: Float): Boolean {
        if (pictures == null || pictureShare >= 1f) return false
        pictureShare = (pictureShare + delta / UnitPictures.FADE_SECONDS).coerceAtMost(1f)
        return true
    }

    internal fun dropPictures() {
        pictures?.forEach { it.dispose() }
        pictures = null
    }

    /** Unpacking takes ten times as long as handing it to the GPU, so another thread does that. To be called again until it no longer [wantsDetail]. */
    internal fun loadDetail() = try {
        val parts = parts
        val task = reading ?: FutureTask { PackedModel.loadDetail(file).also { parts?.addTo(it) } }.also {
            reading = it
            Concurrency.run("Unit model") { it.run() }
        }
        if (task.isDone) {
            reading = null
            isPictured = task.get().id == PackedModel.PICTURED
            hasPlaces = isPictured
            detailStretches = task.get().let { PackedModel.stretches(it.vertices, it.parts[0].indices) }
            detail = PackedModel.upload(task.get())
        }
        Unit
    } catch (ex: Throwable) {
        Log.error("Cannot load the details of 3D model ${file.nameWithoutExtension()}", ex)
        hasDetail = false
    }

    internal fun dropDetail() {
        detail?.dispose()
        detail = null
        dropPictures()
    }

    internal fun dropBody() {
        body?.dispose()
        body = null
    }

    /** Where each figure of the unit stands, relative to the unit. Set by the model's "slot" nodes. */
    val formation: List<Vector3> = body!!.instance.nodes.filter { it.id.startsWith("slot") }.map { Vector3(it.translation) }.ifEmpty { listOf(Vector3()) }

    private val hasFlag = hasFlag(body!!)
    /** One person with a flag that must not disappear behind the unit's badge */
    val isUnderFlag = formation.size == 1 && hasFlag

    /** Who of a group carries its flag, below 0 if nobody does. Always the one farthest to the right: on the left the unit's badge would hide it. */
    val flagBearer = if (formation.size < 2 || !hasFlag) -1 else formation.indices.maxByOrNull { formation[it].x }!!

    /** Long models, such as ships and chariots, rest with their side to the player */
    val isBroadside = body!!.instance.getNode("broadside") != null

    /** Runs on tracks: it has a row of wheels */
    val isTracked = body!!.part.invBoneBindTransforms.keys().count { it.id.startsWith("axle") } >= 4

    /** Of ships: where the sea is on their hull. They lie in it, so models have the surface at a height of 0. */
    val waterline: Waterline? = if (isTracked) null else waterlineOf(body!!)
    /** Of the larger modelled ones: where their guns are in the model, by threes from the bow to the stern on either side, or one by one if they stand on the rail ([hasSwivels]). Empty for others. */
    val battery: List<Vector3> = body!!.part.invBoneBindTransforms.keys().toList().filter { it.id.startsWith("gunL") || it.id.startsWith("gunR") || it.id.startsWith("swivel") }.map { it.globalTransform.getTranslation(Vector3()) }
    /** Small guns on forks that stand in the rail, which stay where they are when they go off */
    val hasSwivels = body!!.part.invBoneBindTransforms.keys().any { it.id.startsWith("swivel") }
    /** How far out the blades of her oars dip, or 0 */
    val oarReach: Float = body!!.part.invBoneBindTransforms.keys().toList().firstOrNull { it.id == "bladeL" }?.let { if (hasClip(ShipGait.SLACK, body!!)) abs(it.translation.x) else 0f } ?: 0f

    private val clips = body!!.instance.animations.mapTo(HashSet()) { it.id }
    private val bounds = measure(body!!)
    val height get() = bounds.max.y

    init {
        val bones = body!!.part.bones.size
        require(bones <= Map3DShaders.MAX_BONES) { "Model has $bones bones, the shader takes ${Map3DShaders.MAX_BONES}" }
    }

    private fun hasClip(name: String, body: Body) = body.instance.animations.any { it.id == name }

    private fun waterlineOf(body: Body): Waterline? {
        val bones = body.part.invBoneBindTransforms
        val hull = (0 until bones.size).firstOrNull { bones.getKeyAt(it).id == "hull" } ?: return null
        val mesh = body.part.meshPart.mesh
        val stride = mesh.vertexSize / 4
        val vertices = FloatArray(mesh.numVertices * stride)
        mesh.getVertices(vertices)
        val indices = ShortArray(mesh.numIndices)
        mesh.getIndices(indices)
        // Of timber, steel or paint: neither the net over the side nor the feet of who sits low in a boat
        return Waterline.of(vertices, stride, indices) { PackedModel.boneOf(vertices, it) == hull && PackedModel.materialOf(vertices, it).let { kind -> kind == 2 || kind == 3 || kind == 5 } }
    }

    private fun hasFlag(body: Body): Boolean {
        val mesh = body.part.meshPart.mesh
        val vertices = FloatArray(mesh.numVertices * mesh.vertexSize / 4)
        mesh.getVertices(vertices)
        return FarShape.hasFlag(vertices)
    }

    /** Whether a flash, smoke or a shot can be seen in the present pose */
    private var isFleetingSeen = false

    /** The simple shape in the outfit of [person], if there is one already */
    internal fun farShape(person: Individual, isFarther: Boolean) = body()?.far?.get(if (isFarther) 1 else 0)?.get(person.outfit)

    /** The same as [draw], but into the [crowd] */
    internal fun poseIn(crowd: Crowd, member: Crowd.Member, world: Matrix4, outer: Color, inner: Color, person: Individual, flag: FloatArray, flash: Float) {
        crowd.pose(member, body()?.boneValues ?: return, world, outer, inner, person, flag, flash, isFleetingSeen)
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

    internal fun gaits(): Gaits? = body()?.gaits

    /**
     *  Poses the figure on the move, see [Gaits].
     *  @param share how much of that is seen. For the rest, [pose] has to be called before.
     */
    internal fun stride(step: Step, share: Float) {
        val body = body() ?: return
        body.gaits.pose(step, body.boneValues, share)
        // The stone in a catapult lies there all the time
        val isLoaded = body.passing.size > body.waiting.size
        isFleetingSeen = isLoaded || isFleetingSeen && share < 1f
    }

    /** Draws its sails up, 0 to 1. To be called when the figure is posed. */
    internal fun furl(share: Float) {
        if (share <= 0f) return
        val body = body() ?: return
        body.furling?.apply(body.boneValues, share)
    }

    /**
     *  The guns of one side a moment after they have been fired, one third of it after the other: thrown back, held by their tackle, run out again. To be called when the figure is posed.
     *  @param isPort which side
     *  @param seconds since the first of them went off
     *  @param apart between one third and the next
     */
    internal fun recoil(isPort: Boolean, seconds: Float, apart: Float) {
        val body = body() ?: return
        val bones = body.part.invBoneBindTransforms
        for (i in 0 until bones.size) {
            val node = bones.getKeyAt(i)
            if (!node.id.startsWith(if (isPort) "gunL" else "gunR")) continue
            // From the bow to the stern, as they fire
            val before = battery.count { it.x > 0f == isPort && it.z > node.translation.z + 0.01f }
            val since = seconds - apart * before
            val back = smoothStep(0f, 0.07f, since) * smoothStep(RUN_OUT_SECONDS, 0.45f, since)
            if (back <= 0f) continue
            // Inboard, as she lies: along the x of what the bone carries
            val shift = (if (isPort) -RECOIL else RECOIL) * abs(battery.first().x) * back
            for (k in 0..2) body.boneValues[i * 16 + 12 + k] += body.boneValues[i * 16 + k] * shift
        }
    }

    fun draw(shader: ShaderProgram, world: Matrix4, inDetail: Boolean, outfit: Int = 0) {
        triangles = 0
        vertices = 0
        val body = body() ?: return
        shader.setUniformMatrix("u_world", world)
        shader.setUniformMatrix4fv("u_bones[0]", body.boneValues, 0, body.boneValues.size)
        val near = if (inDetail) detail else null
        // Economy quality has no use for them, and keeps the colours in the corners
        if (shader.hasUniform("u_picture")) {
            val pictures = if (near == null) null else pictures
            // A little above 0 for a mesh that says where on a picture it is, while there is none
            shader.setUniformf("u_pictured", if (near == null || !hasPlaces) 0f else if (pictures == null) 0.001f else max(0.001f, pictureShare))
            if (pictures != null) {
                pictures[0].bind(UnitModels.PICTURE_UNIT)
                pictures[1].bind(UnitModels.PICTURE_UNIT + 1)
                Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
            }
        }
        val part = body.part.meshPart
        val mesh = near ?: part.mesh
        val stretches = if (near == null) body.stretches else detailStretches
        val offset = stretches?.get(outfit * 2) ?: if (near == null) part.offset else 0
        val size = stretches?.let { it[outfit * 2 + 1] - offset } ?: near?.numIndices ?: part.size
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

    /** How far ahead of its middle it begins */
    val bow: Float get() = bounds.max.z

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
        /** How far guns are thrown back, as a share of half the ship's breadth, and when they are run out again. Crews took longer, but nobody looks that long. */
        const val RECOIL = 0.34f
        const val RUN_OUT_SECONDS = 1.6f
    }
}

/**
 *  Loads unit models on first use. A model that cannot be read is reported once and its unit falls back to the sprite.
 *
 *  Up close, units change to their detailed mesh. Those are loaded a few at a time so that no frame takes long (until then the simple mesh is shown),
 *  and the ones not in view go first when they take more than [DETAIL_MEMORY]. The same goes for the plain meshes and [BODY_MEMORY].
 */
class UnitModels : Disposable {
    private val names = UnitModelNames()
    private val models = HashMap<String, UnitModel?>()
    /** Patterns of cloth, leather, metal and fur */
    private val surface = MapPreloader.texture("$FOLDER/Surface.png")

    val flags = FlagTexture()

    private val clock = UnitModel.Clock()
    /** Nanoseconds spent loading details in this frame */
    private var loading = 0L
    /** Whether shapes were loaded for the last frame, so that there may be more to come */
    val isLoading get() = loading > 0L

    /** To be called once per frame, before drawing */
    fun startFrame() {
        val frame = ++clock.frame
        loading = 0L
        hasLoadedPicture = false
        for (model in models.values) if (model != null && model.pictureBytes > 0 && (!arePicturesWanted || model.lastPictured < frame - PICTURE_FRAMES)) model.dropPictures()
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
                loading += max(1L, System.nanoTime() - start)
            }
            if (model.wantsDetail) Gdx.graphics.requestRendering() // it, or the others, come in the next frames
        }
        return model.detailTriangles > 0
    }

    /** Whether one is close enough to see them. Else all are dropped: in the usual range units take no more memory than without them. */
    internal var arePicturesWanted = false
    internal var pictureBudget = 0

    /** To be called for units in view, nearest first. One a frame, which is read and handed on as it is. Those for whom there is no room keep the colours of their mesh. */
    internal fun obtainPictures(model: UnitModel) {
        if (!arePicturesWanted) return
        model.lastPictured = clock.frame
        if (model.wantsPictures) {
            if (hasLoadedPicture || models.values.sumOf { it?.pictureBytes ?: 0 } + UnitPictures.USUAL_BYTES > pictureBudget) return
            model.loadPictures()
            hasLoadedPicture = true
            Gdx.graphics.requestRendering()
        }
        if (model.lastFaded != clock.frame && model.fadePictures(Gdx.graphics.deltaTime)) Gdx.graphics.requestRendering()
        model.lastFaded = clock.frame
    }
    private var hasLoadedPicture = false

    /** Whether a model has the simple shape it needs to join the [Crowd]. Those are made a few per frame, too. */
    fun obtainFarShape(model: UnitModel, isFarther: Boolean): Boolean {
        if (model.hasFarShape(isFarther)) return true
        if (loading < SHAPING_NANOS) {
            val start = System.nanoTime()
            model.makeFarShape(isFarther)
            loading += System.nanoTime() - start
        } else Gdx.graphics.requestRendering()
        return model.hasFarShape(isFarther)
    }

    init {
        surface.setFilter(TextureFilter.MipMapLinearLinear, TextureFilter.Linear)
        surface.setWrap(TextureWrap.Repeat, TextureWrap.Repeat)
    }

    /** Whether [find] would have to read files for this unit */
    fun isUnread(unit: ForeignMapUnitView, isAboard: Boolean = unit.isEmbarked()): Boolean {
        val name = nameOf(unit, isAboard)
        return name != null && name !in models
    }

    /** @param isAboard Whether it is to be seen in its boat, wherever it is in the game */
    fun find(unit: ForeignMapUnitView, isAboard: Boolean = unit.isEmbarked()): UnitModel? {
        // Both remember what is not there, too: getOrPut would look for it again every time
        val name = nameOf(unit, isAboard) ?: return null
        if (name !in models) models[name] = load(name)
        return models[name]
    }

    /** Models being read by another thread. `null` in the end if that did not work: then [load] tries again and tells. */
    private val ahead = LinkedHashMap<String, FutureTask<ModelData?>>()

    /** For a unit that may soon be in view: has its files read, so that [find] is quick */
    fun readAhead(unit: ForeignMapUnitView, isAboard: Boolean) {
        val name = nameOf(unit, isAboard) ?: return
        if (name in models || name in ahead) return
        // The view may have gone elsewhere before they were needed
        if (ahead.size >= MOST_AHEAD) ahead.remove(ahead.entries.firstOrNull { it.value.isDone }?.key ?: return)
        val file = fileOf(name)
        val task = FutureTask { try { PackedModel.load(file) } catch (_: Throwable) { null } }
        ahead[name] = task
        Concurrency.run("Unit model") { task.run() }
    }

    private fun nameOf(unit: ForeignMapUnitView, isAboard: Boolean): String? =
        names.find(unit.name, unit.getBaseUnit().replaces, unit.civName, unit.civ().getStyle(), unit.civ().getEraNumber(), isAboard, unit.isCivilian())

    private fun load(name: String): UnitModel? = try {
        // If nobody has begun with it yet, it is read here and now
        UnitModel(fileOf(name), clock, ahead.remove(name)?.let { it.run(); it.get() })
    } catch (ex: Throwable) { // too little memory should cost one model, not the map
        Log.error("Cannot load 3D model $name", ex)
        null
    }

    private fun fileOf(name: String) = UnitModelNames.fileOf(name)

    override fun dispose() {
        for (model in models.values) model?.dispose()
        models.clear()
        ahead.clear()
        surface.dispose()
        flags.dispose()
    }

    /** Once per frame, before drawing any unit */
    fun bindSurface(shader: ShaderProgram) {
        if (shader.hasUniform("u_flags")) {
            flags.bind()
            shader.setUniformi("u_flags", FlagTexture.UNIT)
        }
        if (!shader.hasUniform("u_surface")) return // Economy quality does without
        surface.bind(SURFACE_UNIT)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        shader.setUniformi("u_surface", SURFACE_UNIT)
        if (shader.hasUniform("u_picture")) {
            shader.setUniformi("u_picture", PICTURE_UNIT)
            shader.setUniformi("u_relief", PICTURE_UNIT + 1)
        }
    }

    companion object {
        const val FOLDER = "Models3D"
        internal const val LAST_ERA_OF_OARS = 2 // Medieval
        internal const val LAST_ERA_OF_SAIL = 3 // Renaissance

        /** Time per frame for loading details. No more are started once it is used up, so there is always at least one. */
        private const val LOADING_NANOS = 2_000_000L
        /** How long pictures stay after their unit has left the view */
        private const val PICTURE_FRAMES = 90
        /** Read but not yet in view, some 150 KB each */
        private const val MOST_AHEAD = 24
        /** The same for simple shapes, about 1 ms each. Until then units are drawn one by one. */
        private const val SHAPING_NANOS = 1_000_000L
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
        /** This and the next, for units with pictures of their own. 0 to 9 are in use; MetalANGLE and desktops have at least 16. */
        internal const val PICTURE_UNIT = 10

        fun setNationColors(shader: ShaderProgram, outer: Color, inner: Color) {
            shader.setUniformf("u_nation1", outer.r, outer.g, outer.b)
            shader.setUniformf("u_nation2", inner.r, inner.g, inner.b)
        }
    }
}
