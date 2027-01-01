package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Buildings, streets and rails of physical materials: how rough each pixel is, whether it is metal, and the relief of its stones and tiles.
 *  The vertices are those of [BuildingShader]. Written down in docs/ios-port/PBR-materials.md; tools/materials3d/shade.py has the same formulas.
 *
 *  Put before [Map3DShaders]' other parts by `#define MATERIAL`.
 */
internal object MaterialShader {
    /** rgb: square root of the base colour, without the colour of the house; a: 1 where that applies, 0 where something else shows, such as mortar, wood or glass */
    const val COLORS = "Models3D/MaterialsA.ktx"
    /** Normal x and y, roughness, and how much of the sky small hollows see */
    const val RELIEF = "Models3D/MaterialsB.ktx"

    /** Has to come first in a shader. Without it everything is as flat as its triangles. */
    const val EXTENSION = """
#ifdef GL_ES
#extension GL_OES_standard_derivatives : enable
#endif
"""

    /** Also for units that have pictures of their own */
    const val BUMPED = """
#if !defined(GL_ES) || defined(GL_OES_standard_derivatives)
// The relief lies on the surface as the picture does, whichever way that is turned
vec3 bumped(vec3 normal, vec3 world, vec2 at, vec2 bump) {
    vec3 px = dFdx(world);
    vec3 py = dFdy(world);
    vec2 tx = dFdx(at);
    vec2 ty = dFdy(at);
    float side = tx.x * ty.y - tx.y * ty.x < 0.0 ? -1.0 : 1.0;
    vec3 along = (px * ty.y - py * tx.y) * side;
    // Rows of the picture run downwards
    vec3 up = (px * ty.x - py * tx.x) * side;
    // They are tiny, some 1.0e-14 when squared
    return normalize(normal * sqrt(max(0.05, 1.0 - dot(bump, bump))) + along * (bump.x * inversesqrt(max(dot(along, along), 1.0e-30))) + up * (bump.y * inversesqrt(max(dot(up, up), 1.0e-30))));
}
#else
vec3 bumped(vec3 normal, vec3 world, vec2 at, vec2 bump) { return normal; }
#endif
"""

    private const val PATCH = """
uniform sampler2D u_relief;
varying vec3 v_matter;       // factor on the roughness, 1 for metal, 1 for what has no material yet

${BUMPED}"""

    /** Also for units, see [UnitMaterials] */
    const val LIGHT = """
// albedo: linear. ao: how much of the sky the place sees, hollow: how much its own relief leaves of that. bounce: light from the sunny ground before a wall
vec3 physical(vec3 albedo, vec3 normal, float rough, float metal, float sunlit, float ao, float hollow, vec3 bounce) {
    vec3 toEye = u_toEye;
    vec3 half_ = normalize(SUN + toEye);
    float lh = max(0.1, dot(SUN, half_));
    float nl = max(dot(normal, SUN), 0.0);
    float nh = max(dot(normal, half_), 0.0);
    float nv = clamp(abs(dot(normal, toEye)), 0.05, 1.0);
    vec3 mirror = mix(vec3(0.04), albedo, metal);
    vec3 dull = albedo * (1.0 - metal);

    // Hollows lie in the shade unless the sun looks straight into them
    float shaded = clamp(nl + 2.0 * hollow * hollow - 1.0, 0.0, 1.0);
    vec3 sun = vec3(3.02, 2.48, 1.74) * (nl * shaded * sunlit * (0.7 + 0.3 * ao));
    // GGX with Fresnel and shadowing folded into the divisor: after Zioma, "Optimizing PBR for Mobile", 2015
    float a = rough * rough;
    float a2 = a * a;
    float q = nh * nh * (a2 - 1.0) + 1.0;
    float shine = min(a2 / (4.0 * max(0.1, lh * lh) * (rough + 0.5) * q * q), 40.0);

    // The same sky as in lit()
    const vec3 GROUND_LIGHT = vec3(0.30, 0.27, 0.24);
    const vec3 SKY_LIGHT = vec3(0.50, 0.66, 0.94);
    float seen = ao * hollow;
    float fill = max(dot(normal, vec3(0.20, 0.30, 0.93)), 0.0);
    vec3 around = (mix(GROUND_LIGHT, SKY_LIGHT, normal.y * 0.5 + 0.5) + vec3(0.24, 0.22, 0.20) * fill) * seen + bounce * ao;

    // What is mirrored: the sky, brightest at the horizon, and the ground, as blurred as the surface is rough
    float y = 2.0 * dot(normal, toEye) * normal.y - toEye.y;
    float blur = 0.15 + 0.85 * rough;
    float low = 1.0 - abs(y);
    low *= low;
    vec3 mirrored = mix(GROUND_LIGHT, SKY_LIGHT, smoothstep(-blur, blur, y)) + vec3(0.78, 0.82, 0.86) * (low * low * (1.0 - rough) * 0.5);
    // Karis, "Physically Based Shading on Mobile", 2014
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    vec3 share = mirror * (-1.04 * a004 + r.z) + (1.04 * a004 + r.w);

    // Smooth things mirror three times the sun they should: at the size of a town, a true glint is lost within its pixel
    shine *= 3.0 - 2.0 * smoothstep(0.45, 0.75, rough);

    return dull * (1.0 - share) * (sun + around) + mirror * shine * sun + mirrored * share * seen;
}
"""

    const val VERTEX = "#define MATERIAL\n" + BuildingShader.VERTEX

    /** With GROUND: streets, roads and rails. With PLAIN: without relief and reflections, as from high above, and for the benchmark to tell what those cost. */
    const val FRAGMENT = "#ifdef GROUND\n" + BuildingShader.PAINTED_AT + "#endif\n" + PATCH + LIGHT + """
uniform sampler2D u_atlas;
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec2 v_texCoord;
varying vec2 v_fog;
#ifdef FADING
uniform vec2 u_part;
#endif
void main() {
    // Outside of any branch, or the mip level would be undefined
    vec4 surface = texture2D(u_atlas, v_texCoord, -0.5);
#ifndef PLAIN
    vec4 relief = texture2D(u_relief, v_texCoord, -0.5);
    vec3 normal = bumped(normalize(v_normal), v_world, v_texCoord, relief.xy * 2.0 - 1.0);
#else
    vec3 normal = normalize(v_normal);
#endif
    if (v_fog.r < 0.62) discard;
#ifdef FADING
    float threshold = fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))));
    if (threshold < u_part.x || threshold >= u_part.y) discard;
#endif
#ifdef GROUND
    // Lines thinner than a pixel would shimmer while the map moves
    if (abs(v_texCoord.y - u_asphalt.x) < u_asphalt.y) surface.rgb = mix(vec3(0.39, 0.40, 0.42), surface.rgb, u_asphalt.z);
#endif
    vec3 color = surface.rgb * mix(vec3(1.0), v_color.rgb, surface.a);
    // What still has a colour for the old light: as there, less pure
#ifdef GROUND
    color = mix(color, mix(vec3(dot(color, vec3(0.32, 0.58, 0.10))), color, 0.80), v_matter.z);
#else
    color = mix(color, mix(vec3(dot(color, vec3(0.32, 0.58, 0.10))) * vec3(1.04, 1.00, 0.94), color, 0.76), v_matter.z);
#endif
    color *= color;
#ifdef GROUND
    float sunlit = groundSunlitAt(v_world, normalize(v_normal));
    float ao = openSkyAt(v_world);
    const vec3 bounce = vec3(0.0);
#else
    float sunlit = sunlitAt(v_world, normalize(v_normal));
    float ao = v_color.a * (0.35 + 0.65 * v_color.a);
    // The sun stands behind the houses. What lights their fronts is the ground before them, which lies in the sun. The old light had that only for bright walls.
    vec3 bounce = mix(vec3(0.62, 0.54, 0.41), color * vec3(0.52, 0.45, 0.33), v_matter.z) * (max(normal.z, 0.0) * (1.0 - abs(normal.y)));
#endif
#ifdef PLAIN
    vec3 light = lit(sqrt(color), normal, sunlit, ao * 0.93, 0.0, u_toEye) + color * bounce * ao;
#else
    vec3 light = physical(color, normal, clamp(relief.z * v_matter.x, 0.05, 1.0), v_matter.y * surface.a, sunlit, ao, relief.w, bounce);
#endif
    // Measured colours are darker than those the rest of the world was painted with by eye: with this, limestone in the sun is as bright as on photographs
    light *= mix(1.30, 1.0, v_matter.z);
#ifdef GROUND
    // Where it runs out, the grass comes through its dark places first
    float cover = clamp(v_color.a + (dot(surface.rgb, vec3(0.33)) - 0.5) * 5.0 * v_color.a * (1.0 - v_color.a), 0.0, 1.0);
    gl_FragColor = vec4(paintedAt(finished(light, v_fog), v_world.xz), cover);
#else
    gl_FragColor = vec4(finished(light, v_fog), 1.0);
#endif
}
"""
}
