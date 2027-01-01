package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FarShape
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 *  Not a test: writes a table of what each unit model is made of, for docs/ios-port/Unit-models.md. Columns: name, figures of a unit, triangles of one figure as seen from afar and in detail
 *  (each with all outfits, of which it wears one), bytes of both meshes on the GPU
 *  and of the file, then triangles that one figure shows in each of the three outfits: of the mesh seen from afar, and of the shape made from it for the crowd.
 *
 *  `COUNTS_OUT=/absolute/file.csv ./gradlew :tests:test --tests '*ModelCounter*' --rerun`
 */
@RunWith(GdxTestRunner::class)
class ModelCounter {
    @Test
    fun count() {
        val out = System.getenv("COUNTS_OUT")
        assumeTrue(out != null)
        fun triangles(mesh: ModelMesh) = mesh.parts.single().indices.size / 3
        fun bytes(mesh: ModelMesh) = mesh.vertices.size * 4 + mesh.parts.single().indices.size * 2
        /** Triangles of each of the three outfits */
        fun shown(mesh: ModelMesh) = List(3) { k -> mesh.parts.single().indices.toList().chunked(3).count { t ->
            val mask = (java.lang.Float.floatToRawIntBits(mesh.vertices[(t[0].toInt() and 0xFFFF) * 7 + 5]) ushr 24) shr 3
            mask == 0 || mask and (1 shl k) != 0
        } }
        fun crowdOf(mesh: ModelMesh, data: com.badlogic.gdx.graphics.g3d.model.data.ModelData): String {
            val bones = data.nodes.first { it.id == "figure" }.parts[0].bones
            val passing = (0 until bones.size).filter { bones.getKeyAt(it) in setOf("flash", "smoke", "shot") }
            return FarShape.of(mesh.vertices, mesh.parts.single().indices, passing).joinToString("/") { (it.lastingIndices.size / 3).toString() }
        }
        File(out!!).printWriter().use { table ->
            table.println("name,figures,far,near,far_bytes,near_bytes,file_bytes,shown,crowd")
            for (file in Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION).sortedBy { it.name() }) {
                val data = PackedModel.load(file)
                val near = if (PackedModel.hasDetail(file)) PackedModel.loadDetail(file) else null
                val far = data.meshes[0]
                table.println(listOf(file.nameWithoutExtension(), data.nodes.count { it.id.startsWith("slot") }, triangles(far), near?.let(::triangles) ?: 0,
                    bytes(far), near?.let(::bytes) ?: 0, file.length(), shown(far).joinToString("/"), crowdOf(far, data)).joinToString(","))
            }
        }
    }
}
