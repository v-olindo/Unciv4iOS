package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Units of physical materials. Written down in docs/ios-port/PBR-materials.md, "Units"; tools/models3d/matter.py writes what this reads.
 *
 *  A figure is a hundred pixels tall at most and has some ten thousand triangles, so its form and its shade are in its vertices, finer than any picture could hold them.
 *  What was missing is how each thing answers to the light. So there are no new textures: each vertex says what it is made of,
 *  by the kind of material it had already (`v_surface.z`, which also chooses the pattern in Surface.png), and a byte that was free.
 */
internal object UnitMaterials {
    /** Roughness by which sailcloth is known: nothing else has it. `canvas` in tools/models3d/matter.py. */
    const val CANVAS = "0.8125"
    const val CANVAS_CODE = "13.0"

    /**
     *  code: 0 for what its kind usually is, 1 to 15 for something that is not metal, as rough as code / 16, 16 to 31 for metal as rough as (code - 15) / 16.
     *  @see com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
     */
    const val VERTEX = """
#ifdef MATERIAL
varying vec2 v_matter;       // roughness, 1 for metal
vec2 matterOf(float material, float code) {
    if (code > 15.5) return vec2((code - 15.0) / 16.0, 1.0);
    if (code > 0.5) return vec2(code / 16.0, 0.0);
    // cloth, skin, leather and wood, metal, fur, paint
    return material < 0.5 ? vec2(0.92, 0.0) : material < 1.5 ? vec2(0.52, 0.0) : material < 2.5 ? vec2(0.62, 0.0) :
        material < 3.5 ? vec2(0.36, 1.0) : material < 4.5 ? vec2(0.90, 0.0) : vec2(0.45, 0.0);
}
#endif
"""

    /** In place of `lit` and of what was painted on metal. is, isSkin, grain, relief, base, normal and sunlit are those of `MODEL_FRAGMENT`. */
    const val LIGHT = """
    float rough = clamp(v_matter.x - grain * (is.y * 0.5 + is.z * 0.25), 0.10, 1.0);
    float metal = v_matter.y;
    // Triangles are as small as pixels here. Where the surface turns within a pixel, its glint is spread, or armour would sparkle while it moves:
    // after Tokuyoshi and Kaplanyan, "Improved Geometric Specular Antialiasing", 2019
    rough = sqrt(sqrt(rough * rough * rough * rough + bend(v_normal)));
    // Beaten: dents tilt the mirror
    normal = normalize(normal + vec3(0.60, 0.0, 0.45) * (relief * metal));
    vec3 albedo = base * base;
    // A mirror shows the meadow and the sky, which are darker than the white that armour was painted with
    albedo = mix(albedo, min(albedo * METAL_LIGHT, vec3(0.96)), metal);
    // From the sunny ground in front of them, as for walls
    vec3 bounce = vec3(0.31, 0.27, 0.20) * (max(normal.z, 0.0) * (1.0 - abs(normal.y)));
    vec3 light = physical(albedo, normal, rough, metal, sunlit, 1.0, hollow, bounce);
"""

    const val FUNCTIONS = """
varying vec2 v_matter;
#define METAL_LIGHT 1.7
#if !defined(GL_ES) || defined(GL_OES_standard_derivatives)
float bend(vec3 normal) {
    vec3 x = dFdx(normal);
    vec3 y = dFdy(normal);
    return min(0.5 * (dot(x, x) + dot(y, y)), 0.18);
}
#else
float bend(vec3 normal) { return 0.0; }
#endif
"""
}
