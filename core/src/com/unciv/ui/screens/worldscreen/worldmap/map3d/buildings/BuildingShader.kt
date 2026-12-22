package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

/** GLSL of buildings and of what is laid on the ground around them. Light, fog and grading come from the snippets every shader shares. */
internal object BuildingShader {
    const val VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;
attribute vec2 a_texCoord0;
attribute vec4 a_color;      // a: open sky above, 0 to 1; on the ground: opacity
uniform mat4 u_projView;
uniform float u_offsetX;
uniform vec3 u_toEye;
varying vec2 v_texCoord;
varying vec3 v_color;
varying vec3 v_sun;
varying vec3 v_sky;
varying vec4 v_fog;          // fog, shine, opacity
varying vec3 v_at;
void main() {
    vec2 fog = texture2D(u_fog, fogCoord(a_position)).rg;
    vec3 normal = a_normal.xyz * 2.0 - 1.0;
    v_texCoord = a_texCoord0 * vec2(16.0, 2.00003);
    v_color = a_color.rgb * 1.25;
    v_sky = lightOn(normal, 0.0);
    v_sun = lightOn(normal, 1.0) - v_sky;
    v_at = a_position;
    vec4 at = vec4(a_position.x + u_offsetX, a_position.y * risen(fog.r), a_position.z, 1.0);
    gl_Position = u_projView * at;
#ifdef GROUND
    v_fog = vec4(fog, 0.0, a_color.a);
    // Nudge towards the eye so the ground's coarser triangles do not poke through
    vec4 nearer = u_projView * (at + vec4(0.0, 0.10, 0.10, 0.0));
    gl_Position.z = nearer.z / nearer.w * gl_Position.w;
#else
    v_sky *= a_color.a;
    v_sun *= 0.65 + 0.35 * a_color.a;
    v_fog = vec4(fog, pow(max(dot(normal, normalize(SUN + u_toEye)), 0.0), 12.0), 1.0);
#endif
}
"""
    const val FRAGMENT = """
uniform sampler2D u_atlas;   // rgb: colour, a: gloss
uniform sampler2D u_shadow;
uniform vec4 u_shadowRect;
varying vec2 v_texCoord;
varying vec3 v_color;
varying vec3 v_sun;
varying vec3 v_sky;
varying vec4 v_fog;
varying vec3 v_at;
void main() {
    // Sharper than usual: details are few pixels large
    vec4 surface = texture2D(u_atlas, v_texCoord, -0.6);
    if (v_fog.r < 0.62) discard;
    float sunlit = 1.0;
#ifdef GROUND
    sunlit = 1.0 - 0.85 * texture2D(u_shadow, (v_at.xz - u_shadowRect.xy) * u_shadowRect.zw).a;
#endif
    vec3 color = surface.rgb * v_color * (v_sky + v_sun * sunlit);
    color += vec3(1.0, 0.94, 0.80) * surface.a * v_fog.b * sunlit * 0.55;
    gl_FragColor = vec4(remembered(graded(color), v_fog.g) * vignette(), v_fog.a);
}
"""
}
