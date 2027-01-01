package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Units of physical materials: each corner of a model says what it is made of (models/Matter.kt), and with that how rough it is, whether it is metal,
 *  and which of eight patterns lies on it, modelled and baked by tools/models3d/surfaces.py. Economy quality does without.
 *
 *  The light is that of [MaterialShader] for buildings (docs/ios-port/PBR-materials.md): the same formulas with the same numbers.
 *  What is different: reliefs come from heights, by looking a little way towards the sun, as there is no room for a tangent in a vertex.
 */
internal object UnitShader {
    /** For the vertex shaders of single models and of the crowd. Sixteen uniform vectors, so that bones and all stay within what phones have. */
    const val MATTER_OF = """
uniform vec4 u_matter[16]; // roughness; pattern + 16 for metal; repetitions of it; strength of its relief in hundredths + that of its depths
varying vec4 v_matter;     // roughness, metal, strength of the relief and of the depths
varying float v_pattern;   // 0 to 7, 8: none
float matterOf(float number) {
    vec4 m = u_matter[int(clamp(number * 127.0 + 0.5, 0.0, 15.0))];
    float metal = step(15.5, m.y);
    v_pattern = m.y - 16.0 * metal;
    v_matter = vec4(m.x, metal, floor(m.w) * 0.01, fract(m.w));
    return m.z;
}
"""

    const val LIGHT = """
uniform sampler2D u_surface;  // weave, leather, beaten metal, fur
uniform sampler2D u_surface2; // quilt, mail, lames, grain of wood
varying vec4 v_matter;
varying float v_pattern;

#ifndef CROWD
uniform float u_pictured;     // 1: modelled and baked in Blender with pictures of its own, see tools/models3d/studio
uniform sampler2D u_picture;  // its colours
uniform sampler2D u_relief;   // red, green: normals against the surface, blue: hollows
// Which way the picture lies on the surface follows from how both change from pixel to pixel (after Mikkelsen)
vec3 embossed(vec3 normal, vec2 slope) {
#if !defined(GL_ES) || defined(GL_OES_standard_derivatives)
    vec3 px = dFdx(v_world);
    vec3 py = dFdy(v_world);
    vec2 ux = dFdx(v_surface.xy);
    vec2 uy = dFdy(v_surface.xy);
    vec3 a = cross(py, normal);
    vec3 b = cross(normal, px);
    vec3 along = a * ux.x + b * uy.x;
    vec3 down = a * ux.y + b * uy.y;
    float size = max(dot(along, along), dot(down, down));
    if (size <= 0.0) return normal;
    size = inversesqrt(size);
    // Up in the picture is towards smaller coordinates
    return normalize(along * (slope.x * size) - down * (slope.y * size) + normal * sqrt(max(0.06, 1.0 - dot(slope, slope))));
#else
    return normal;
#endif
}
#endif

// albedo: linear. hollow: how much of the sky its own relief leaves. skin: 0 or 1
vec3 physical(vec3 albedo, vec3 normal, float rough, float metal, float sunlit, float hollow, float skin) {
    vec3 toEye = u_toEye;
    vec3 half_ = normalize(SUN + toEye);
    float lh = max(0.1, dot(SUN, half_));
    float toSun = dot(normal, SUN);
    float nl = max(toSun, 0.0);
    float nh = max(dot(normal, half_), 0.0);
    float nv = clamp(abs(dot(normal, toEye)), 0.05, 1.0);
    vec3 mirror = mix(vec3(0.04), albedo, metal);
    vec3 dull = albedo * (1.0 - metal);
    vec3 sun = vec3(3.02, 2.48, 1.74) * sunlit;
    vec3 direct = sun * (nl * clamp(nl + 2.0 * hollow * hollow - 1.0, 0.0, 1.0));
    // Light goes a little way into skin and comes out red where the surface turns away from the sun
    direct += skin * sun * vec3(0.85, 0.40, 0.25) * (clamp((toSun + 0.45) / 1.45, 0.0, 1.0) - nl) * hollow * hollow;
    // GGX with Fresnel and shadowing folded into the divisor, after Zioma
    float a2 = rough * rough * rough * rough;
    float q = nh * nh * (a2 - 1.0) + 1.0;
    float shine = min(a2 / (4.0 * max(0.1, lh * lh) * (rough + 0.5) * q * q), 12.0);

    const vec3 GROUND_LIGHT = vec3(0.30, 0.27, 0.24);
    const vec3 SKY_LIGHT = vec3(0.50, 0.66, 0.94);
    float fill = max(dot(normal, vec3(0.20, 0.30, 0.93)), 0.0);
    vec3 around = (mix(GROUND_LIGHT, SKY_LIGHT, normal.y * 0.5 + 0.5) + vec3(0.24, 0.22, 0.20) * fill) * hollow;

    // What is mirrored: sky, brightest at the horizon, over sunlit land
    float y = 2.0 * dot(normal, toEye) * normal.y - toEye.y;
    float blur = 0.15 + 0.85 * rough;
    float low = 1.0 - abs(y);
    low *= low;
    vec3 mirrored = mix(vec3(0.34, 0.33, 0.20), SKY_LIGHT * 1.25, smoothstep(-blur, blur, y)) + vec3(0.95, 0.98, 1.00) * (low * low * (1.0 - rough));
    // After Karis
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a004 = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    vec3 share = mirror * (-1.04 * a004 + r.z) + (1.04 * a004 + r.w);
    // Around a figure there is more to mirror than these two: cloud, water, the next man's shield. Without it metal is dull at this size.
    mirrored *= 1.0 + 0.6 * metal;
    return dull * (1.0 - share) * (direct + around) + mirror * shine * sun * nl + mirrored * share * hollow;
}
"""

    /** What is not a flag. [Map3DShaders] puts it after the uniforms of the model shader. */
    const val MAIN = """
    vec3 normal = normalize(v_normal);
#ifndef CROWD
    // Sampled before the branch: their mipmaps are chosen by the neighbouring pixels
    vec3 picture = texture2D(u_picture, v_surface.xy, -0.5).rgb;
    vec3 relief = texture2D(u_relief, v_surface.xy, -0.5).rgb;
    if (u_pictured > 0.5) normal = embossed(normal, relief.xy * 2.0 - 1.0);
#endif
#ifdef SHADOW_MAP
    float sunlit = sunlitAt(v_world, normal);
#else
    float sunlit = u_sunlit;
#endif
    vec2 ahead = v_surface.xy + vec2(0.012, 0.009);
    vec4 one = clamp(1.0 - abs(v_pattern - vec4(0.0, 1.0, 2.0, 3.0)), 0.0, 1.0);
    vec4 two = clamp(1.0 - abs(v_pattern - vec4(4.0, 5.0, 6.0, 7.0)), 0.0, 1.0);
    float high = dot(one, texture2D(u_surface, v_surface.xy)) + dot(two, texture2D(u_surface2, v_surface.xy));
    float there = dot(one, texture2D(u_surface, ahead)) + dot(two, texture2D(u_surface2, ahead));
    // What stands higher than what lies towards the sun leans that way
    float slope = (high - there) * v_matter.z;
    normal = normalize(normal + (SUN - normal * dot(normal, SUN)) * slope);
    float any = step(v_pattern, 7.5);
    float depth = (high - 0.5) * any * v_matter.w;
    float hollow = clamp(1.0 + 1.3 * depth, 0.25, 1.0);
    // The same pattern much magnified: uneven dye, wear and tarnish
    float worn = (texture2D(u_surface, v_surface.xy * 0.083 + 0.37).g - 0.5) * any;
    float isSkin = clamp(1.0 - abs(v_surface.z - 1.0), 0.0, 1.0);
    float isCloth = clamp(1.0 - abs(v_surface.z), 0.0, 1.0);
    float isFur = clamp(1.0 - abs(v_surface.z - 4.0), 0.0, 1.0);
    vec3 base = v_color * v_color * clamp(1.0 + 0.9 * depth + 0.22 * worn, 0.2, 1.5);
#ifndef CROWD
    if (u_pictured > 0.5) {
        // Hollows that were baked from the modelled detail, never quite black: light gets between hairs
        hollow = 0.22 + 0.78 * sqrt(relief.z);
        base = picture * picture * v_color * v_color;
    }
#endif
    // Less pink than paint makes it; leather, wood and coats of animals less pure
    base *= mix(vec3(1.0), vec3(1.00, 0.91, 0.84), isSkin);
    float isHide = clamp(1.0 - abs(v_surface.z - 2.0), 0.0, 1.0);
    base = mix(base, vec3(1.05, 1.00, 0.91) * dot(base, vec3(0.30, 0.59, 0.11)), 0.24 * isHide + 0.14 * isFur);
    // Polished where hands and straps rub, dull in the dents
    float rough = clamp(v_matter.x - 0.10 * v_matter.y * depth * 2.0 + 0.16 * worn, 0.08, 1.0);
    vec3 light = physical(base, normal, rough, v_matter.y, sunlit, hollow, isSkin);
    // Light from behind picks figures out from the ground, fibres catch it all along the edge
    float rim = 1.0 - clamp(dot(normal, u_toEye), 0.0, 1.0);
    light += (base * 0.8 + 0.04) * rim * rim * rim * (0.5 + 0.5 * normal.y) * (1.0 - v_matter.y);
    light += (isCloth + isFur * 1.6) * (sqrt(base) * 0.10 + 0.012) * rim * rim;
    gl_FragColor = finished(light);
"""
}
