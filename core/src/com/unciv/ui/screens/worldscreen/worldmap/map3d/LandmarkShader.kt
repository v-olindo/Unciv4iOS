package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Draws [Landmarks]: rock, sand, plants, water and glowing lava, by what each vertex says it is made of. How much sky and sun a place gets past the rest of the
 *  landmark is in its vertices, as the sun never moves. The pattern of stone is that of the ground, so that both look like the same world.
 */
internal object LandmarkShader {
    const val VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;
attribute vec4 a_color;      // a: how much of the sky it sees
attribute vec4 a_matter;     // x: how much of the sun, y: 0 where the land shows through at its edge, z: gloss up to 0.5, from there on glow, w: 0 rock, 0.5 sand, 1 plants
uniform mat4 u_projView;
uniform float u_offsetX;
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec4 v_matter;
varying vec2 v_fog;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_color = a_color;
    v_matter = a_matter;
    v_normal = a_normal.xyz * 2.0 - 1.0;
    v_world = vec3(a_position.x, a_position.y * risen(v_fog.r) * u_rise, a_position.z);
    gl_Position = u_projView * vec4(v_world.x + u_offsetX, v_world.yz, 1.0);
}
"""

    const val FRAGMENT = """
#ifdef ECONOMY
uniform sampler2D u_detail;  // r: grass, g: sand, b: rock
#define PATTERN(at) texture2D(u_detail, at).rggb
#else
uniform sampler2D u_ground;  // r: grass, g: soil, b: sand, a: rock
#define PATTERN(at) texture2D(u_ground, at)
#endif
uniform float u_time;
uniform vec2 u_wall;         // how often the pattern repeats along a wall and up it: beds that lie, or that stand on end
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec4 v_matter;
varying vec2 v_fog;
void main() {
    // Outside of any branch, or the mip level would be undefined
    vec4 above = PATTERN(v_world.xz * 1.25);
    vec4 east = PATTERN(vec2(v_world.z * u_wall.x, v_world.y * u_wall.y));
    vec4 south = PATTERN(vec2(v_world.x * u_wall.x + 0.37, v_world.y * u_wall.y));
    if (v_fog.r < 0.62) discard;
    vec3 normal = normalize(v_normal);
    float rock = smoothstep(0.42, 0.08, v_matter.w);
    float green = smoothstep(0.58, 0.92, v_matter.w);
    // Water and ice shine, lava does not, nor the edge between it and the rock
    float gloss = min(v_matter.z, 0.5) * 2.0 * smoothstep(1.5, 1.1, v_color.r / max(v_color.b, 0.01));
    float stone = mix(mix(south.a, east.a, smoothstep(-0.15, 0.15, abs(normal.x) - abs(normal.z))), above.a, smoothstep(0.45, 0.75, normal.y));
    float grain = rock * (stone - 0.45) * 0.42 + green * (above.r - 0.55) * 0.70 + (1.0 - rock - green) * (above.b - 0.5) * 0.30;
    vec3 color = v_color.rgb * (1.0 + grain * (1.0 - gloss));
#ifndef ECONOMY
    g_inView = smoothstep(0.30, 0.70, v_fog.g);
    // Cracks and hollows are deeper than the mesh knows
    float ao = v_color.a * (1.0 + min(grain, 0.0) * 0.8);
#else
    float ao = v_color.a;
#endif
    vec3 light = lit(color, normal, min(sunlitAt(v_world, normal), v_matter.x), ao, gloss, u_toEye);
    light += v_color.rgb * v_color.rgb * max(v_matter.z - 0.5, 0.0) * (3.6 + 1.3 * sin(u_time * 1.3 + v_world.y * 16.0 + above.a * 5.0));
    // Water fades away. Land ends in tongues and patches, like all kinds of land where they meet
    float edge = v_matter.y + (above.g - 0.45) * 0.55 + (above.r - 0.55) * 0.35;
    gl_FragColor = vec4(finished(light, v_fog), v_matter.y > 0.99 ? 1.0 : mix(smoothstep(0.38, 0.62, edge) * smoothstep(0.0, 0.08, v_matter.y), v_matter.y, step(0.10, gloss)));
}
"""
}
