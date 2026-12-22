package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.Texture.TextureWrap
import com.badlogic.gdx.graphics.VertexAttributes
import com.badlogic.gdx.graphics.g3d.Model
import com.badlogic.gdx.graphics.g3d.ModelInstance
import com.badlogic.gdx.graphics.g3d.loader.G3dModelLoader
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
    fun find(unit: String, nation: String, style: String, replaces: String?): String? {
        val culture = style.ifEmpty { cultureOf(nation) }
        for (name in listOfNotNull(unit, replaces)) {
            val candidates = listOfNotNull("$name-$nation", culture?.let { "$name-$it" }, name)
            candidates.firstOrNull(exists)?.let { return it }
        }
        return null
    }
}

/** One loaded model, shared by every unit using it */
class UnitModel(private val model: Model) : Disposable {
    private val instance = ModelInstance(model)
    private val controller = AnimationController(instance)
    private val parts = instance.nodes.first { it.id == "figure" }.parts
    private val part: NodePart = parts.first()
    private val detailed: NodePart = parts.last()

    /** Whether it is seen close enough for the detailed mesh, if it has one */
    var isClose = false
    private val shown get() = if (isClose) detailed.meshPart else part.meshPart
    private val boneValues = FloatArray(part.bones.size * 16)

    /** Where each figure of the unit stands, relative to the unit. Set by the model's "slot" nodes. */
    val formation: List<Vector3> = instance.nodes.filter { it.id.startsWith("slot") }.map { it.translation }.ifEmpty { listOf(Vector3()) }

    /** Long models, such as ships and chariots, rest with their side to the player */
    val isBroadside = instance.getNode("broadside") != null

    private val bounds = measure()
    val height get() = bounds.max.y

    init {
        require(part.bones.size <= Map3DShaders.MAX_BONES) { "Model has ${part.bones.size} bones, the shader takes ${Map3DShaders.MAX_BONES}" }
    }

    val triangles get() = shown.size / 3
    val vertices get() = shown.mesh.numVertices

    /** Poses the figure. Models without this animation keep their pose. */
    fun pose(animation: String, time: Float) {
        val found = instance.getAnimation(animation) ?: return
        if (controller.current?.animation !== found) controller.setAnimation(animation, -1)
        controller.current.time = time.mod(found.duration)
        controller.update(0f)
        for ((i, bone) in part.bones.withIndex()) System.arraycopy(bone.`val`, 0, boneValues, i * 16, 16)
    }

    fun draw(shader: ShaderProgram, world: Matrix4) {
        shader.setUniformMatrix("u_world", world)
        shader.setUniformMatrix4fv("u_bones[0]", boneValues, 0, boneValues.size)
        shown.mesh.render(shader, GL20.GL_TRIANGLES, shown.offset, shown.size)
    }

    /** Size at rest, without what only appears for a moment: flashes, smoke and shots */
    private fun measure(): BoundingBox {
        val hidden = part.bones.indices.filter { part.invBoneBindTransforms.getKeyAt(it).id in PASSING }
        val mesh = part.meshPart.mesh
        val stride = mesh.vertexSize / 4
        val boneAt = mesh.getVertexAttribute(VertexAttributes.Usage.BoneWeight).offset / 4
        val vertices = FloatArray(mesh.numVertices * stride)
        mesh.getVertices(vertices)
        val out = BoundingBox().inf()
        for (at in vertices.indices step stride)
            if (vertices[at + boneAt].toInt() !in hidden) out.ext(vertices[at], vertices[at + 1], vertices[at + 2])
        return out
    }

    /** Width and depth on the map when turned by [heading] degrees */
    fun footprint(heading: Float, out: Vector2): Vector2 {
        val sin = abs(MathUtils.sinDeg(heading))
        val cos = abs(MathUtils.cosDeg(heading))
        return out.set(bounds.width * cos + bounds.depth * sin, bounds.width * sin + bounds.depth * cos)
    }

    override fun dispose() = model.dispose()

    companion object {
        private val PASSING = setOf("flash", "smoke", "shot")

    }
}

/** Loads unit models on first use. A model that cannot be read is reported once and its unit falls back to the sprite. */
class UnitModels : Disposable {
    // JsonReader and G3dModelLoader parse by hand; nothing here relies on reflection
    private val loader = G3dModelLoader(JsonReader())
    private val cultures = HashMap<String, String>()
    private val lookup = UnitModelLookup({ packed(it).exists() || text(it).exists() }, cultures::get)
    private val names = HashMap<String, String?>()
    private val models = HashMap<String, UnitModel?>()
    private val surface = Texture(Gdx.files.internal("$FOLDER/Surface.png"), true)

    /** Whether units are seen close enough to draw them in detail */
    var isClose = false
        set(value) {
            field = value
            for (model in models.values) model?.isClose = value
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
        val name = names.getOrPut("$base-$nation") {
            lookup.find(base, nation, unit.civ().getStyle(), replaces)
        } ?: return null
        return models.getOrPut(name) { load(name)?.also { it.isClose = isClose } }
    }

    private fun load(name: String): UnitModel? = try {
        val packed = packed(name)
        UnitModel(if (packed.exists()) Model(PackedModel.load(packed)) else loader.loadModel(text(name)))
    } catch (ex: Exception) {
        Log.error("Cannot load 3D model $name", ex)
        null
    }

    private fun packed(name: String) = Gdx.files.internal("$FOLDER/Units/$name.${PackedModel.EXTENSION}")

    /** Models made by hand may come in libGDX's own format */
    private fun text(name: String) = Gdx.files.internal("$FOLDER/Units/$name.g3dj")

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

        /** Out of the way of the textures the map uses */
        private const val SURFACE_UNIT = 5

        fun setNationColors(shader: ShaderProgram, outer: Color, inner: Color) {
            shader.setUniformf("u_nation1", outer.r, outer.g, outer.b)
            shader.setUniformf("u_nation2", inner.r, inner.g, inner.b)
        }
    }
}
