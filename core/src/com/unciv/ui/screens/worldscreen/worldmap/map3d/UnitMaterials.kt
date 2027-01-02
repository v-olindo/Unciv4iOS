package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Units of physical materials. Written down in docs/ios-port/PBR-materials.md, "Units"; tools/models3d/matter.py writes what this reads.
 *
 *  A figure is a hundred pixels tall at most and has some ten thousand triangles, so its form and its shade are in its vertices, finer than any picture could hold them.
 *  What was missing is how each thing answers to the light. So there are no new textures: each vertex says what it is made of,
 *  by the kind of material it had already (`v_surface.z`, which also chooses the pattern in Surface.png), and a byte that was free.
 */
internal object UnitMaterials {
    /** Roughness by which sailcloth is known, if it is not that of leather ([LEATHER]), which is as rough. `canvas` in tools/models3d/matter.py. */
    const val CANVAS = "0.8125"
    const val CANVAS_CODE = "13.0"
    /** The kind of material that leather and wood are of */
    const val LEATHER = "2.0"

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
    // cloth, skin, leather and wood, metal, fur, paint. Skin is not as smooth as it is: below 0.75 highlights are made stronger for small things (see `shine`), and people look like wax
    return material < 0.5 ? vec2(0.92, 0.0) : material < 1.5 ? vec2(0.70, 0.0) : material < 2.5 ? vec2(0.62, 0.0) :
        material < 3.5 ? vec2(0.36, 1.0) : material < 4.5 ? vec2(0.90, 0.0) : vec2(0.45, 0.0);
}
#endif
"""

    /** In place of `lit` and of what was painted on metal. is, isSkin, grain, relief, base, normal and sunlit are those of `MODEL_FRAGMENT`. */
    const val LIGHT = """
    float rough = clamp(gloss - grain * (is.y * 0.5 + is.z * 0.25), 0.10, 1.0);
    // What is rougher than any sheet of metal is verdigris or rust on it
    float metal = v_matter.y * (1.0 - smoothstep(0.76, 0.90, gloss));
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
    if (metal > 0.0) light = mix(light, mirrored(albedo, normal, rough, sunlit, hollow), metal);
"""

    const val FUNCTIONS = """
varying vec2 v_matter;
#define PAINTED_SKIN 0.72     // skin rougher than this has its redness, tan and dirt painted on already, as people from Blender have
#define METAL_LIGHT 1.7
// What armour mirrors outdoors. Without an edge in it, as with a mere gradient from ground to sky, metal looks like plastic.
vec3 outdoors(vec3 way, float blur) {
    // Hills and a wood stand before the sky, not as high all round
    float around = way.x * 2.9 - way.z * 2.3;
    float hills = 0.11 + 0.08 * sin(around * 1.7) + 0.05 * sin(around * 4.3 + 1.0);
    vec3 sky = mix(vec3(1.50, 1.42, 1.28), vec3(0.24, 0.40, 0.76), smoothstep(0.05, 0.80, way.y));
    vec3 grass = mix(vec3(0.42, 0.42, 0.20), vec3(0.10, 0.09, 0.055), smoothstep(0.0, 0.75, -way.y));
    vec3 away = mix(vec3(0.075, 0.085, 0.050), sky, smoothstep(hills - blur, hills + blur, way.y));
    return mix(grass, away, smoothstep(-0.03 - blur, -0.03 + blur, way.y));
}
vec3 mirrored(vec3 color, vec3 normal, float rough, float sunlit, float hollow) {
    float facing = max(dot(normal, u_toEye), 0.0);
    vec3 half_ = normalize(SUN + u_toEye);
    float nh = max(dot(normal, half_), 0.0);
    float lh = max(0.1, dot(SUN, half_));
    float a2 = rough * rough * rough * rough;
    float q = nh * nh * (a2 - 1.0) + 1.0;
    float shine = min(a2 / (4.0 * lh * lh * (rough + 0.5) * q * q), 16.0);
    // Schlick: all metals turn white at their rim
    float edge = 1.0 - facing;
    edge *= edge;
    vec3 share = color + (1.0 - color) * (edge * edge * 0.6 * (1.0 - rough));
    vec3 sun = vec3(3.02, 2.48, 1.74) * (max(dot(normal, SUN), 0.0) * sunlit);
    return share * (outdoors(reflect(-u_toEye, normal), 0.03 + 0.95 * rough * rough) * (0.15 + 0.85 * hollow) * (0.72 + 0.28 * sunlit) + shine * sun);
}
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
