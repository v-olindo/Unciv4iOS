package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Draws textured buildings, and with GROUND defined what is laid on the ground around them: pavements, roads, fields */
internal object BuildingShader {
    /** Trim sheet: strips that repeat along u. rgb: colour, a: gloss. Bound to texture unit 5. Made by tools/buildings3d/textures.py. */
    const val ATLAS = "Models3D/Buildings.png"

    const val VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;
attribute vec2 a_texCoord0;
attribute vec4 a_color;      // tint, a: how much of the sky it sees; on the ground how opaque it is
uniform mat4 u_projView;
uniform float u_offsetX;
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec2 v_texCoord;
varying vec2 v_fog;
#ifdef MATERIAL
varying vec3 v_matter;
#endif
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
#ifdef MATERIAL
    // See matter() in tools/materials3d/atlas.py
    float matter = floor(a_normal.w * 255.0 + 0.5);
    float metal = step(127.5, matter);
    v_matter = matter < 0.5 ? vec3(1.0, 0.0, 1.0) : vec3((matter - 128.0 * metal) / 64.0, metal, 0.0);
#endif
    // See BuildingBatch for the ranges
    v_color = vec4(a_color.rgb * 1.25, a_color.a);
    v_normal = a_normal.xyz * 2.0 - 1.0;
#ifdef GROUND
    v_color.a *= u_rise;
    v_world = vec3(a_position.x, a_position.y * risen(v_fog.r), a_position.z);
#else
    v_world = vec3(a_position.x, a_position.y * risen(v_fog.r) * u_rise, a_position.z);
#endif
    v_texCoord = a_texCoord0 * vec2(16.0, 2.00003);
    vec4 at = vec4(v_world.x + u_offsetX, v_world.yz, 1.0);
    gl_Position = u_projView * at;
#ifdef GROUND
    // Nudge towards the eye so the ground's coarser triangles do not poke through
    vec4 nearer = u_projView * (at + vec4(0.0, 0.10, 0.10, 0.0));
    gl_Position.z = nearer.z / nearer.w * gl_Position.w;
#endif
}
"""

    /** For what lies on the ground: the marks painted on the tile below */
    const val PAINTED_AT = Map3DShaders.PAINT + """
uniform vec2 u_tilesSize;
uniform vec3 u_tilesOrigin;
// The strip with asphalt: its middle and half its width between the verges; and how much of its lines is seen
uniform vec3 u_asphalt;

// The tile a place lies on, the marks on it and all: see HexGrid3D.tileAt
vec3 paintedAt(vec3 color, vec2 at) {
    float longitude = (at.x - u_tilesOrigin.x) / 1.5;
    float latitude = -at.y / 0.8660254 - u_tilesOrigin.y;
    // Of the two columns beside it, each with the nearest tile in it, the one that is nearer
    float left = floor(longitude);
    vec2 best = vec2(0.0);
    vec2 local = vec2(9.0);
    for (int i = 0; i < 2; i++) {
        float column = left + float(i);
        float first = mod(column + u_tilesOrigin.z, 2.0);
        float row = floor((latitude - first) * 0.5 + 0.5);
        vec2 from = vec2((longitude - column) * 1.5, -(latitude - first - 2.0 * row) * 0.8660254);
        if (dot(from, from) < dot(local, local)) {
            local = from;
            best = vec2(column, row);
        }
    }
    vec2 side = abs(local);
    float edge = max(side.y, side.x * 0.8660254 + side.y * 0.5) / 0.8660254;
    vec4 mark;
    return painted(color, (best + 0.5) / u_tilesSize, local, edge, mark);
}
"""

    const val FRAGMENT = "#ifdef GROUND\n" + PAINTED_AT + """
#endif
uniform sampler2D u_atlas;
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec2 v_texCoord;
varying vec2 v_fog;
#ifdef FADING
uniform vec2 u_part;         // from where to where in an even spread of thresholds this is drawn
#endif
void main() {
    // Outside of any branch, or the mip level would be undefined
    vec4 surface = texture2D(u_atlas, v_texCoord, -0.2);
    if (v_fog.r < 0.62) discard;
#ifdef FADING
    float threshold = fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))));
    if (threshold < u_part.x || threshold >= u_part.y) discard;
#endif
    vec3 normal = normalize(v_normal);
#ifdef GROUND
    // Lines thinner than a pixel would shimmer while the map moves
    if (abs(v_texCoord.y - u_asphalt.x) < u_asphalt.y) surface.rgb = mix(vec3(0.39, 0.40, 0.42), surface.rgb, u_asphalt.z);
    // Ripe wheat and young crops are paler than one thinks
    vec3 laid = surface.rgb * v_color.rgb;
    laid = mix(vec3(dot(laid, vec3(0.32, 0.58, 0.10))), laid, 0.80);
    vec3 color = finished(lit(laid, normal, groundSunlitAt(v_world, normal), openSkyAt(v_world), 0.0, u_toEye), v_fog);
    // Where it runs out, the grass comes through its dark places first
    float cover = clamp(v_color.a + (dot(surface.rgb, vec3(0.33)) - 0.5) * 5.0 * v_color.a * (1.0 - v_color.a), 0.0, 1.0);
    gl_FragColor = vec4(paintedAt(color, v_world.xz), cover);
#else
    // Tiles, plaster and paint in the open are never pure colours, and corners keep more of the dark than ray casting says
    vec3 worn = surface.rgb * v_color.rgb;
    worn = mix(vec3(dot(worn, vec3(0.32, 0.58, 0.10))) * vec3(1.04, 1.00, 0.94), worn, 0.76);
    // Sunlit ground lights the fronts from below, or doors and windows would drown in the shade
    vec3 bounce = worn * worn * vec3(0.52, 0.45, 0.33) * max(normal.z, 0.0) * (1.0 - abs(normal.y)) * v_color.a;
    gl_FragColor = vec4(finished(lit(worn, normal, sunlitAt(v_world, normal), v_color.a * (0.35 + 0.65 * v_color.a), surface.a, u_toEye) + bounce, v_fog), 1.0);
#endif
}
"""
}
