package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Draws textured buildings. A plain first version; the work on buildings (branch claude/3d-buildings) owns this file. */
internal object BuildingShader {
    /** Trim sheet: strips that repeat along u. rgb: colour, a: gloss. Bound to texture unit 5. */
    const val ATLAS = "Models3D/Buildings.png"

    const val VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;
attribute vec2 a_texCoord0;
attribute vec4 a_color;      // tint, a: how much of the sky it sees
uniform mat4 u_projView;
uniform float u_offsetX;
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec2 v_texCoord;
varying vec2 v_fog;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_color = a_color;
    v_normal = a_normal.xyz * 2.0 - 1.0;
    v_world = vec3(a_position.x, a_position.y * risen(v_fog.r), a_position.z);
    v_texCoord = vec2(a_texCoord0.x * 16.0, a_texCoord0.y);
    gl_Position = u_projView * vec4(v_world.x + u_offsetX, v_world.yz, 1.0);
}
"""

    const val FRAGMENT = """
uniform sampler2D u_atlas;
varying vec4 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec2 v_texCoord;
varying vec2 v_fog;
void main() {
    vec4 surface = texture2D(u_atlas, v_texCoord);
    if (v_fog.r < 0.62) discard;
    vec3 normal = normalize(v_normal);
    gl_FragColor = vec4(finished(lit(surface.rgb * v_color.rgb, normal, sunlitAt(v_world, normal), v_color.a, surface.a, u_toEye), v_fog), 1.0);
}
"""
}
