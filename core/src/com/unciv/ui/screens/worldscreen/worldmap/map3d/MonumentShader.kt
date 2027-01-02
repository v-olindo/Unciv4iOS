package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Draws [Monuments]: world wonders, each with a picture of its own of what it is made of and how its surface lies, both baked from a much finer model.
 *  The normals in it are those of the world, as wonders are never turned, so neither tangents nor derivatives are needed.
 */
internal object MonumentShader {
    const val VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;
attribute vec2 a_texCoord0;
attribute vec4 a_matter;     // x: metal or not, y: 1 for what is built, less where its ground runs out
uniform mat4 u_projView;
uniform float u_offsetX;
uniform vec4 u_slot;         // where its pictures are in the sheet of all wonders, and how large
varying vec3 v_world;
varying vec3 v_normal;
varying vec2 v_texCoord;
varying vec2 v_matter;
varying vec2 v_fog;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_world = vec3(a_position.x, a_position.y * risen(v_fog.r) * u_rise, a_position.z);
    v_normal = a_normal.xyz * 2.0 - 1.0;
    v_texCoord = a_texCoord0 * u_slot.zw + u_slot.xy;
    v_matter = a_matter.xy;
    gl_Position = u_projView * vec4(v_world.x + u_offsetX, v_world.yz, 1.0);
}
"""

    /** The same light as for the physical materials of other buildings, see docs/ios-port/PBR-materials.md */
    private const val LIGHT = """
// albedo: linear. ao: how much of the sky the place sees. bounce: light from the sunny ground before a wall
vec3 physicalLight(vec3 albedo, vec3 normal, float rough, float metal, float sunlit, float ao, vec3 bounce) {
    vec3 middle = normalize(SUN + u_toEye);
    float lh = max(0.1, dot(SUN, middle));
    float nh = max(dot(normal, middle), 0.0);
    float nv = clamp(abs(dot(normal, u_toEye)), 0.05, 1.0);
    vec3 mirror = mix(vec3(0.04), albedo, metal);
    vec3 dull = albedo * (1.0 - metal);
    vec3 sun = vec3(3.02, 2.48, 1.74) * (max(dot(normal, SUN), 0.0) * sunlit);
    // GGX with Fresnel and shadowing folded into the divisor: after Zioma, "Optimizing PBR for Mobile", 2015
    float a = rough * rough;
    float a2 = a * a;
    float q = nh * nh * (a2 - 1.0) + 1.0;
    float shine = min(a2 / (4.0 * max(0.1, lh * lh) * (rough + 0.5) * q * q), 40.0) * (3.0 - 2.0 * smoothstep(0.45, 0.75, rough));
    // The same sky as in lit()
    const vec3 GROUND_LIGHT = vec3(0.30, 0.27, 0.24);
    const vec3 SKY_LIGHT = vec3(0.50, 0.66, 0.94);
    float fill = max(dot(normal, vec3(0.20, 0.30, 0.93)), 0.0);
    vec3 around = (mix(GROUND_LIGHT, SKY_LIGHT, normal.y * 0.5 + 0.5) + vec3(0.24, 0.22, 0.20) * fill + bounce) * ao;
    // What is mirrored: sky, horizon and ground, as blurred as the surface is rough. Karis, "Physically Based Shading on Mobile", 2014
    float y = 2.0 * dot(normal, u_toEye) * normal.y - u_toEye.y;
    float blur = 0.15 + 0.85 * rough;
    float low = 1.0 - abs(y);
    low *= low;
    vec3 mirrored = mix(GROUND_LIGHT, SKY_LIGHT, smoothstep(-blur, blur, y)) + vec3(0.78, 0.82, 0.86) * (low * low * (1.0 - rough) * 0.5);
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    vec3 share = mirror * (-1.04 * a004 + r.z) + (1.04 * a004 + r.w);
    return dull * (1.0 - share) * (sun + around) + mirror * shine * sun + mirrored * share * ao;
}
"""

    const val FRAGMENT = LIGHT + """
uniform sampler2D u_picture; // rgb: square root of the base colour, a: how much of the sky it sees
uniform sampler2D u_surface; // xy: normal to the east and upwards, z: roughness, w: how much of the sun gets there past the rest of the wonder
varying vec3 v_world;
varying vec3 v_normal;
varying vec2 v_texCoord;
uniform sampler2D u_detail;  // r: grass, g: sand, b: rock
varying vec2 v_matter;
varying vec2 v_fog;
void main() {
    // Outside of any branch, or the mip level would be undefined
    vec4 picture = texture2D(u_picture, v_texCoord, -0.5);
    vec4 surface = texture2D(u_surface, v_texCoord, -0.5);
    vec3 pattern = texture2D(u_detail, v_world.xz * 2.6).rgb;
    if (v_fog.r < 0.62) discard;
    // It ends in tongues and patches, like all kinds of land where they meet
    float cover = v_matter.y > 0.99 ? 1.0 : smoothstep(0.36, 0.64, v_matter.y + (pattern.g - 0.5) * 0.45 + (pattern.r - 0.5) * 0.45) * smoothstep(0.0, 0.12, v_matter.y);
    if (cover < 0.02) discard;
    vec2 lie = surface.xy * 2.0 - 1.0;
    vec3 normal = normalize(vec3(lie, sqrt(max(0.0, 1.0 - dot(lie, lie))) * (v_normal.z < 0.0 ? -1.0 : 1.0)));
    vec3 color = picture.rgb * picture.rgb;
#ifndef ECONOMY
    g_inView = smoothstep(0.30, 0.70, v_fog.g);
#endif
    // The sun stands behind the buildings. What lights their fronts is the ground before them, which lies in the sun.
    vec3 bounce = vec3(0.62, 0.54, 0.41) * (max(normal.z, 0.0) * (1.0 - abs(normal.y)));
    float sunlit = min(sunlitAt(v_world, normalize(v_normal)), surface.w);
    vec3 light = physicalLight(color, normal, clamp(surface.z, 0.05, 1.0), v_matter.x, sunlit, picture.a, bounce) * 1.30;
    gl_FragColor = vec4(finished(light, v_fog), cover);
}
"""
}
