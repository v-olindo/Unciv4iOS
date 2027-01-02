package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Hair, beards, manes and fur as cards: strips with pictures of many strands, over a smooth cap that belongs to the body. Written down in docs/ios-port/PBR-materials.md, "Hair".
 *
 *  A program of its own, as one that leaves out pixels keeps a phone's GPU from skipping what is hidden, and would slow down everything drawn with it. The vertices are placed by the same lines as the body.
 *  The map is drawn into a buffer without multisampling, so alpha-to-coverage would do nothing. Instead each person's cards are drawn twice: what is mostly covered with its depth, and then
 *  the soft edges over that, blended and without depth. After Scheuermann, "Practical Real-Time Hair Rendering and Shading", 2004; so is the light: two highlights along the strand after Kajiya and Kay, 1989,
 *  one at the surface in the colour of the sun, moved towards the tip, and one in the colour of the hair, moved towards the root.
 */
internal object HairShader {
    const val FRAGMENT = """
uniform vec4 u_tint;
uniform float u_alpha;
uniform float u_sunlit;
uniform float u_soft;        // 0: what is mostly covered, 1: the rest
uniform float u_pictured;
uniform sampler2D u_picture; // colour; how much is covered
uniform sampler2D u_relief;  // the way of the strand in the picture, hollows, a number of its own for each strand
varying vec3 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec3 v_surface;
varying vec2 v_matter;
float shine(vec3 strand, vec3 half_, float power) {
    float along = dot(strand, half_);
    return smoothstep(-1.0, 0.0, along) * pow(max(1.0 - along * along, 0.0), power * 0.5);
}
void main() {
    vec4 picture = texture2D(u_picture, v_surface.xy, -1.0);
    // They come in with the other pictures. Until then there is only the cap.
    float covered = picture.a * u_pictured;
    if (u_soft > 0.5 ? covered >= CORE || covered < 0.03 : covered < CORE) discard;
    vec4 strand = texture2D(u_relief, v_surface.xy, -0.5);
    vec3 normal = normalize(v_normal);

    // The strand lies on its card as in the picture, whichever way that is turned. Rows of the picture run downwards.
    vec3 px = dFdx(v_world);
    vec3 py = dFdy(v_world);
    vec2 tx = dFdx(v_surface.xy);
    vec2 ty = dFdy(v_surface.xy);
    float side = tx.x * ty.y - tx.y * ty.x < 0.0 ? -1.0 : 1.0;
    vec3 across = (px * ty.y - py * tx.y) * side;
    vec3 rootwards = (px * ty.x - py * tx.x) * side;
    vec2 way = strand.xy * 2.0 - 1.0;
    vec3 along = across * (way.x * inversesqrt(max(dot(across, across), 1.0e-30))) + rootwards * (way.y * inversesqrt(max(dot(rootwards, rootwards), 1.0e-30)));
    along *= inversesqrt(max(dot(along, along), 1.0e-6));

#ifdef SHADOW_MAP
    float sunlit = sunlitAt(v_world, normal);
#else
    float sunlit = u_sunlit;
#endif
    // No two strands are alike
    vec3 albedo = v_color * picture.rgb;
    albedo *= albedo * (0.70 + 0.60 * strand.a);
    float hollow = 0.25 + 0.75 * strand.z;
    vec3 half_ = normalize(SUN + u_toEye);
    float shift = strand.a * 0.30 - 0.15;
    float smooth_ = 1.0 - v_matter.x;
    vec3 first = vec3(0.045 + 0.10 * smooth_) * shine(normalize(along - normal * (0.16 + shift)), half_, 60.0 + 200.0 * smooth_);
    vec3 second = albedo * 0.90 * shine(normalize(along + normal * (0.20 + shift)), half_, 14.0);
    float toSun = dot(normal, SUN);
    // Light finds its way around and through: softer than on a solid thing
    float wrapped = clamp(0.25 + 0.75 * toSun, 0.0, 1.0);
    vec3 light = (albedo * wrapped + (first + second) * clamp(toSun * 2.0 + 0.6, 0.0, 1.0)) * hollow * vec3(3.02, 2.48, 1.74) * (0.15 + 0.85 * sunlit);
    light += albedo * mix(vec3(0.30, 0.27, 0.24), vec3(0.50, 0.66, 0.94), normal.y * 0.5 + 0.5) * hollow;
    // Against the light its edge glows
    float rim = 1.0 - clamp(dot(normal, u_toEye), 0.0, 1.0);
    light += (albedo * 0.9 + 0.015) * rim * rim * (0.4 + 0.6 * sunlit);
    float alpha = u_soft > 0.5 ? covered : 1.0;
    gl_FragColor = vec4(aired(mix(toned(light), u_tint.rgb, u_tint.a)), u_alpha * alpha);
}
"""

    const val DEFINES = "#define MATERIAL\n#define CORE 0.55\n"
}
