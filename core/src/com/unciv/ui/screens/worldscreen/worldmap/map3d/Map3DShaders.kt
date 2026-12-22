package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingShader
import com.unciv.utils.DebugUtils

/**
 *  All GLSL of the 3D map. GLSL ES 1.00 without extensions, which is what the iOS build's GLES 2 context (MetalANGLE) accepts and desktop GL
 *  compiles too.
 */
/** @param isEconomical Leave out what costs many texture reads per pixel */
class Map3DShaders(val isEconomical: Boolean) : Disposable {
    val terrain = compile("terrain", TERRAIN_VERTEX, TERRAIN_FRAGMENT)
    val backdrop = compile("backdrop", BACKDROP_VERTEX, BACKDROP_FRAGMENT)
    val prop = compile("prop", PROP_VERTEX, PROP_FRAGMENT)
    val decal = compile("decal", DECAL_VERTEX, DECAL_FRAGMENT)
    val billboard = compile("billboard", BILLBOARD_VERTEX, BILLBOARD_FRAGMENT)
    val model = compile("model", MODEL_VERTEX, MODEL_FRAGMENT)
    val building = compile("building", BuildingShader.VERTEX, BuildingShader.FRAGMENT)
    val ground = compile("ground", "#define GROUND\n" + BuildingShader.VERTEX, "#define GROUND\n" + BuildingShader.FRAGMENT)

    override fun dispose() {
        for (shader in listOf(terrain, backdrop, prop, decal, billboard, model, building, ground)) shader.dispose()
    }

    private fun compile(name: String, vertex: String, fragment: String): ShaderProgram {
        val shader = ShaderProgram(PRECISION_VERTEX + SCENE + vertex, (if (isEconomical) "#define ECONOMY\n" else "") + PRECISION_FRAGMENT + SCENE + VIGNETTE + fragment + (if (DebugUtils.BREAK_3D_MAP) "#error broken on purpose" else ""))
        if (!shader.isCompiled) throw IllegalStateException("3D map shader '$name' failed to compile:\n${shader.log}")
        return shader
    }

    companion object {
        /** Bones per model. Four uniform vectors each; GLES 2 guarantees 128 vectors in total. */
        const val MAX_BONES = 24

        private const val PRECISION_VERTEX = """
#ifdef GL_ES
precision highp float;
precision mediump sampler2D;
#endif
"""
        // World coordinates and time need more than mediump's 10 bits
        private const val PRECISION_FRAGMENT = """
#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump sampler2D;
#endif
"""

        /** Shared by every shader so that light, fog of war and paper look the same on everything */
        private const val SCENE = """
uniform sampler2D u_fog;     // r: explored, g: in view now
uniform vec4 u_fogRect;      // world x and z of the texture's origin, texture widths per world unit
const vec3 SUN = vec3(-0.68, 0.72, -0.12); // same as in ShadowCasters

vec2 fogCoord(vec3 world) { return (world.xz - u_fogRect.xy) * u_fogRect.zw; }

// Unexplored land lies flat, so no mountain gives itself away
float risen(float explored) { return smoothstep(0.42, 0.75, explored); }

// Warm sun, cool sky. sunlit: 0 in the shadow of something
vec3 lightOn(vec3 normal, float sunlit) {
    float sun = max(dot(normal, SUN), 0.0) * sunlit;
    // A weak light from the player's side keeps faces and housefronts from going dark
    float fill = max(dot(normal, vec3(0.20, 0.30, 0.93)), 0.0);
    return vec3(0.99, 0.90, 0.75) * sun + vec3(0.26, 0.24, 0.22) * fill + mix(vec3(0.32, 0.31, 0.33), vec3(0.36, 0.42, 0.52), normal.y * 0.5 + 0.5);
}

// Colour grading: a little more contrast and saturation
vec3 graded(vec3 color) {
    color = mix(vec3(dot(color, vec3(0.30, 0.59, 0.11))), color, 1.02);
    color = clamp(color, 0.0, 1.0);
    return mix(color, color * color * (3.0 - 2.0 * color), 0.25);
}

// Land seen before but not in view now turns into a drawing on the map
vec3 drawing(vec3 color) {
    float light = dot(color, vec3(0.30, 0.59, 0.11));
    vec3 drawn = mix(vec3(0.33, 0.27, 0.20), vec3(0.88, 0.79, 0.61), smoothstep(0.05, 0.85, light));
    return mix(drawn, color * 0.8, 0.28);
}
vec3 remembered(vec3 color, float inView) { return mix(drawing(color), color, smoothstep(0.30, 0.70, inView)); }

// Texture coordinates may only be scaled by multiples of 1/4: that keeps the pattern unbroken where the world wraps around
vec4 fineDetail(vec2 at, sampler2D detail) { return texture2D(detail, at * 2.0); }
vec4 broadDetail(vec2 at, sampler2D detail) { return texture2D(detail, at * 0.5 + 0.37); }
vec3 paper(vec4 fine, vec4 broad) {
    return mix(vec3(0.72, 0.61, 0.43), vec3(0.87, 0.78, 0.60), broad.a) * (0.93 + 0.10 * fine.r);
}
"""

        /** Darker towards the corners of the view, which leads the eye to the middle */
        private const val VIGNETTE = """
uniform vec4 u_view;         // left and lower edge in pixels, 1 / size in pixels
float vignette() {
    vec2 at = (gl_FragCoord.xy - u_view.xy) * u_view.zw - 0.5;
    return 1.0 - 0.45 * dot(at, at) * dot(at, at) * 2.0;
}
// The air between here and the far edge of the view, which is always at the top
vec3 aired(vec3 color) {
    float far = smoothstep(0.50, 1.05, (gl_FragCoord.y - u_view.y) * u_view.w);
    return mix(color * vignette(), vec3(0.70, 0.77, 0.83), far * 0.24);
}
"""

        private const val TERRAIN_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_shape;      // normal x and z, river distance, distance to hexagon edge
attribute vec4 a_color;
attribute vec4 a_material;   // grass, sand, rock, snow
attribute vec2 a_tile;
uniform mat4 u_projView;
uniform float u_offsetX;
uniform vec2 u_tilesSize;
uniform vec3 u_tilesOrigin;  // world x of column 0, latitude of row 0, parity of column 0
varying vec2 v_local;        // relative to the tile's centre
varying vec4 v_world;        // position before flattening; w: height, negative under water
varying vec4 v_shape;
varying vec4 v_color;
varying vec4 v_material;
varying vec4 v_coords;       // fog, tile

void main() {
    v_coords = vec4(fogCoord(a_position), (a_tile + 0.5) / u_tilesSize);
    float rise = risen(texture2D(u_fog, v_coords.xy).r);
    v_world = vec4(a_position, a_position.y);
    v_shape = vec4((a_shape.xy * 2.0 - 1.0) * rise, a_shape.zw);
    v_color = a_color;
    v_material = a_material;
    float latitude = u_tilesOrigin.y + 2.0 * a_tile.y + mod(a_tile.x + u_tilesOrigin.z, 2.0);
    v_local = a_position.xz - vec2(u_tilesOrigin.x + 1.5 * a_tile.x, -0.8660254 * latitude);
    gl_Position = u_projView * vec4(a_position.x + u_offsetX, max(a_position.y, 0.0) * rise, a_position.z, 1.0);
}
"""

        private const val TERRAIN_FRAGMENT = """
uniform sampler2D u_detail;  // r: grass, g: sand ripples, b: rock cracks, a: soft clouds
uniform sampler2D u_tiles;   // see TilePaintTexture
varying vec2 v_local;
uniform vec2 u_detailScale;
uniform float u_time;
uniform float u_grid;
uniform float u_near;        // 1 near, 0 from afar, where fine detail turns into noise
uniform sampler2D u_shadow;
uniform vec4 u_shadowRect;
varying vec4 v_world;
varying vec4 v_shape;
varying vec4 v_color;
varying vec4 v_material;
varying vec4 v_coords;

// Which of the tile's six sides a point is nearest to
float sideOf(vec2 local) { return mod(floor(atan(-local.y, local.x) / 1.0471976 + 6.0), 6.0); }
// Whether bit number [side] is set in a byte
float hasEdge(float edges, float side) { return mod(floor(floor(edges * 255.0 + 0.5) / exp2(side) + 0.001), 2.0); }

void main() {
    vec2 at = v_world.xz * u_detailScale;
    // Mipmapped textures must be read outside of every branch: the mip level comes from the neighbouring pixels,
    // and is undefined (in GLSL ES and in Metal) where those take another path. u_fog and u_tiles have no mipmaps.
    vec4 fine = fineDetail(at, u_detail);
    vec4 broad = broadDetail(at, u_detail);
    // Waves. The broad pattern bends the finer ones, so that they do not repeat visibly.
    float drift = u_time * 0.010;
    vec2 bend = (broad.ra - 0.5) * 0.22;
    float waveA = texture2D(u_detail, at * 0.75 + bend + vec2(drift, drift * 0.6)).a;
#ifdef ECONOMY
    float ripple = waveA - 0.5;
    float glint = 0.0;
#else
    float waveB = texture2D(u_detail, at * 1.25 - bend + vec2(-drift * 0.9, drift * 0.5) + 0.5).a;
    float ripple = waveA - waveB;
    // The sun catches only a crest here and there
    float glint = texture2D(u_detail, at * 3.0 + bend * 2.0 + vec2(drift * 1.7, -drift)).a * texture2D(u_detail, at * 2.25 - bend - vec2(drift, drift * 1.4)).a;
#endif
    vec2 fog = texture2D(u_fog, v_coords.xy).rg;
    float shadow = texture2D(u_shadow, (v_world.xz - u_shadowRect.xy) * u_shadowRect.zw).a;

    // Land
    vec3 normal = vec3(v_shape.x, sqrt(max(0.0, 1.0 - dot(v_shape.xy, v_shape.xy))), v_shape.y);
    float steep = smoothstep(0.80, 0.55, normal.y);
    vec4 material = v_material;
    vec3 land = v_color.rgb;
    land = mix(land, vec3(0.44, 0.41, 0.36), steep * (1.0 - material.w) * 0.75);
    material.z = max(material.z, steep);
    // Layers of rock, bent and broken
    float strata = sin(v_world.w * 34.0 + broad.a * 7.0 + fine.b * 2.2) * 0.5 + sin(v_world.w * 81.0 + broad.r * 5.0) * 0.28;
    land *= 1.0 + strata * steep * (1.0 - material.w) * 0.17;
    float pattern = material.x * (fine.r - 0.5) * 0.26
                  + material.y * (fine.g - 0.5) * 0.20
                  + material.z * (fine.b - 0.5) * 0.60
                  + material.w * (fine.a - 0.5) * 0.22;
    land *= 1.0 + pattern + (broad.a - 0.5) * 0.18;
    // Drier and lusher patches in the grass
    land = mix(land, land * vec3(1.12, 1.03, 0.86), material.x * smoothstep(0.45, 0.85, broad.r) * 0.6);
    // Bare earth shows through where the grass is thin
    land = mix(land, vec3(0.47, 0.38, 0.25) * (0.85 + 0.3 * fine.r), material.x * smoothstep(0.62, 0.95, broad.g * 0.5 + broad.a * 0.5 + (fine.r - 0.5) * 0.45) * 0.30);
    // Snow settles on high ground, less on cliffs
    float snow = smoothstep(0.92, 1.12, v_world.w + (fine.b - 0.5) * 0.45 - steep * 0.12);
    land = mix(land, vec3(0.80, 0.83, 0.89), snow);
    // Beach, but not around marsh pools or river banks
    float beach = smoothstep(0.075, 0.015, v_world.w + (fine.a - 0.5) * 0.05) * step(0.99, v_shape.z);
    land = mix(land, vec3(0.82, 0.75, 0.58) * (0.9 + 0.2 * fine.g), beach * (1.0 - material.w) * 0.85);
    // Where the last wave has been
    land *= 1.0 - 0.30 * smoothstep(0.022, 0.006, v_world.w + (fine.a - 0.5) * 0.02) * step(0.99, v_shape.z) * (1.0 - material.w);
    float bank = smoothstep(0.75, 0.35, v_shape.z);
    land = mix(land, land * vec3(0.72, 0.80, 0.62), bank * 0.7);
    // Mud at the water's edge
    land = mix(land, vec3(0.42, 0.35, 0.25), smoothstep(0.50, 0.42, v_shape.z + (fine.a - 0.5) * 0.10) * 0.55);
    land *= lightOn(normal, v_color.a * (1.0 - 0.92 * shadow));

    // Water
    float depth = max(-v_world.w, 0.0);
    float river = smoothstep(0.40, 0.31, v_shape.z + (fine.a - 0.5) * 0.10);
    float wet = max(smoothstep(0.0, 0.012, depth), river);
    vec3 color = land;
    vec3 memory = drawing(land);
    if (wet > 0.0) {
        float deep = smoothstep(0.10, 0.62, depth);
        // Turquoise over sand, then teal, then the blue of the open sea, each fading into the next
        vec3 water = mix(vec3(0.36, 0.67, 0.64), vec3(0.17, 0.48, 0.55), smoothstep(0.0, 0.17, depth));
        water = mix(water, vec3(0.075, 0.27, 0.42), deep);
        water = mix(water, vec3(0.17, 0.42, 0.48), river * (1.0 - deep) * smoothstep(0.10, 0.0, depth) * 0.8);
        water = mix(water, v_color.rgb * vec3(0.60, 0.82, 0.78), (1.0 - smoothstep(0.0, 0.13, depth)) * 0.40 * (1.0 - river));
        // v_color.a: where the wind ruffles the sea, in patches much larger than a tile
        water *= 0.93 + 0.13 * ripple + (broad.a - 0.5) * 0.08 + 0.12 * v_color.a;
        water += vec3(1.0, 0.97, 0.90) * smoothstep(0.52, 0.80, glint) * smoothstep(0.45, 0.85, v_color.a) * 0.22 * u_near * smoothstep(0.03, 0.12, depth);
        float foam = smoothstep(0.020, 0.0, depth) * 0.70;
#ifndef ECONOMY
        // Foam lines roll towards the shore
        float roll = sin(depth * 95.0 + u_time * 1.1 + waveA * 7.0);
        foam = max(foam, smoothstep(0.085, 0.0, depth) * smoothstep(0.45, 1.05, roll + (fine.r - 0.5) * 0.9) * 0.75);
#endif
        water = mix(water, vec3(0.93, 0.97, 0.96), foam * 0.60 * (1.0 - river));
        color = mix(land, water, wet);
        // On the drawn map, a wash of ink that darkens out to sea
        vec3 wash = mix(vec3(0.60, 0.63, 0.55), vec3(0.42, 0.50, 0.49), deep) * (0.96 + 0.10 * broad.a);
        wash = mix(wash, vec3(0.38, 0.38, 0.33), smoothstep(0.030, 0.006, depth) * 0.45);
        memory = mix(memory, wash, wet);
    }

    color = mix(memory, graded(color), smoothstep(0.30, 0.70, fog.g));

    // Everything painted on the ground: lens tint, hex grid, highlights. Most tiles have none of it.
    vec4 marks = texture2D(u_tiles, v_coords.zw + vec2(0.0, 0.25));
    vec4 highlight = vec4(0.0);
    float cover = 0.0;
    if (marks.a > 0.5) {
        vec4 lens = texture2D(u_tiles, v_coords.zw + vec2(0.0, 0.5));
        highlight = texture2D(u_tiles, v_coords.zw);
        color = mix(color, lens.rgb, lens.a * 0.9);
        float edge = v_shape.w;
        vec4 lensLine = texture2D(u_tiles, v_coords.zw + vec2(0.0, 0.75));  // a: edges to draw, hatching
        if (lensLine.a > 0.0) {
            // Diagonals a quarter of a tile apart, parallel to one of its sides, so they carry on in the next tile
            float across = abs(fract(dot(v_local, vec2(0.8660254, 0.5)) / 0.4330127) - 0.5);
            float line = hasEdge(lensLine.a, 6.0) * smoothstep(0.085, 0.045, across) * 0.75;
            float border = smoothstep(0.900, 0.920, edge) * smoothstep(0.975, 0.955, edge);
            line = max(line, border * hasEdge(lensLine.a, sideOf(v_local)));
            color = mix(color, lensLine.rgb, line);
        }
        color = mix(color, vec3(0.98, 0.95, 0.85), smoothstep(0.965, 0.99, edge) * step(0.5, marks.g) * u_grid);
        float rim = smoothstep(0.925, 0.955, edge);
        float outline = 0.0;
        float range = 0.0;
        if (rim > 0.0) {
            float side = sideOf(v_local);
            outline = hasEdge(marks.r, side);
            range = hasEdge(marks.b, side);
        }
        cover = highlight.a * (0.24 + 0.50 * rim * outline);
        color = mix(color, highlight.rgb, cover);
        color = mix(color, vec3(1.0), rim * range * 0.85);
    }

    // Ragged, inked edge between the map and the blank paper
    float known = fog.r + (broad.a - 0.5) * 0.22 + (fine.a - 0.5) * 0.12;
    if (known < 0.66) {
        vec3 blank = paper(fine, broad) * mix(1.0, 0.70, smoothstep(0.12, 0.56, known));
        color = mix(blank, color, smoothstep(0.56, 0.66, known));
        // Tiles only guessed at can still be selected
        color = mix(color, highlight.rgb, cover * smoothstep(0.62, 0.52, known));
    }
    gl_FragColor = vec4(aired(color), 1.0);
}
"""

        /** Blank paper under and around the map */
        private const val BACKDROP_VERTEX = """
attribute vec3 a_position;
uniform mat4 u_projView;
varying vec2 v_at;
void main() {
    v_at = a_position.xz;
    gl_Position = u_projView * vec4(a_position, 1.0);
}
"""
        private const val BACKDROP_FRAGMENT = """
uniform sampler2D u_detail;
uniform vec2 u_detailScale;
varying vec2 v_at;
void main() {
    vec2 at = v_at * u_detailScale;
    gl_FragColor = vec4(aired(paper(fineDetail(at, u_detail), broadDetail(at, u_detail))), 1.0);
}
"""

        private const val PROP_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;
attribute vec4 a_color;      // a: how much it bends in the wind, from 0 to 0.49, or from 0.51 to 1 if it has leaves
uniform mat4 u_projView;
uniform float u_offsetX;
uniform float u_time;
uniform sampler2D u_tiles;
uniform vec2 u_tilesSize;
uniform vec3 u_tilesOrigin;
varying vec3 v_color;
varying vec2 v_fog;
varying vec2 v_grain;
varying float v_rim;         // of leafy things: how much the surface turns away from the viewer. Negative for everything else.
uniform vec3 u_toEye;

// How far the wood around here has made way for a unit
float parting() {
    float column = floor((a_position.x - u_tilesOrigin.x) / 1.5 + 0.5);
    float first = u_tilesOrigin.y + mod(column + u_tilesOrigin.z, 2.0);
    float row = floor((-a_position.z / 0.8660254 - first) * 0.5 + 0.5);
    vec2 middle = vec2(u_tilesOrigin.x + 1.5 * column, -0.8660254 * (first + 2.0 * row));
    // The upper bit of the byte says something else
    float level = mod(floor(texture2D(u_tiles, (vec2(column, row) + 0.5) / u_tilesSize + vec2(0.0, 0.25)).g * 255.0 + 0.5), 128.0) / 127.0;
    return level * smoothstep(0.80, 0.62, distance(a_position.xz, middle));
}

void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    vec3 at = a_position;
    // a_normal.w: height above the ground of what can make way, 0 for everything else
    if (a_normal.w > 0.0) at.y -= (a_normal.w * 1.275 + 0.15) * parting();
    float leafy = step(0.505, a_color.a);
    float sway = (a_color.a - leafy * 0.51) * 2.04;
    // Slanted, so that upright walls get some of the pattern too. Leaves are finer.
    v_grain = vec2(a_position.x + a_position.y * 0.7, a_position.z - a_position.y * 0.9) * (1.1 + leafy * 1.7);
    v_rim = leafy > 0.5 ? 1.0 - dot(normalize(a_normal.xyz * 2.0 - 1.0), u_toEye) : -8.0;
    at.y *= risen(v_fog.r);
    at.x += sin(u_time * 1.7 + a_position.x * 1.3 + a_position.z * 2.1) * 0.022 * sway;
    v_color = a_color.rgb * lightOn(a_normal.xyz * 2.0 - 1.0, 1.0);
    gl_Position = u_projView * vec4(at.x + u_offsetX, at.yz, 1.0);
}
"""
        private const val PROP_FRAGMENT = """
uniform sampler2D u_detail;
varying vec3 v_color;
varying vec2 v_fog;
varying vec2 v_grain;
varying float v_rim;
void main() {
    vec3 color = v_color;
#ifndef ECONOMY
    // Weathering: without it, scenery looks like plastic
    vec4 grain = texture2D(u_detail, v_grain);
    float leaves = grain.b * 0.75 + grain.r * 0.25;
    // Twigs stick out and the sky shows between them. From afar the pattern averages out and the outline is smooth again.
    if (leaves < (v_rim - 0.40) * 1.35) discard;
    float leafy = step(-1.0, v_rim);
    color *= 1.0 + mix((grain.b - 0.55) * 0.24 + (grain.r - 0.5) * 0.24, (leaves - 0.60) * 1.25, leafy);
#endif
    if (v_fog.r < 0.62) discard;
    gl_FragColor = vec4(aired(remembered(graded(color), v_fog.g)), 1.0);
}
"""

        /** Ribbons lying on the ground: borders, roads, fields */
        private const val DECAL_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_color;
uniform mat4 u_projView;
uniform float u_offsetX;
varying vec4 v_color;
varying vec2 v_fog;
varying vec2 v_shadow;
uniform vec4 u_shadowRect;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_shadow = (a_position.xz - u_shadowRect.xy) * u_shadowRect.zw;
    v_color = a_color;
    vec4 at = vec4(a_position.x + u_offsetX, a_position.y * risen(v_fog.r), a_position.z, 1.0);
    gl_Position = u_projView * at;
    // Nudge towards the eye so the ground's coarser triangles do not poke through
    vec4 nearer = u_projView * (at + vec4(0.0, 0.10, 0.10, 0.0));
    gl_Position.z = nearer.z / nearer.w * gl_Position.w;
}
"""
        private const val DECAL_FRAGMENT = """
uniform sampler2D u_shadow;
uniform float u_shading;     // 0 for arrows, which are not part of the world
varying vec4 v_color;
varying vec2 v_fog;
varying vec2 v_shadow;
void main() {
    float shadow = texture2D(u_shadow, v_shadow).a * u_shading;
    if (v_fog.r < 0.60) discard;
    gl_FragColor = vec4(aired(remembered(graded(v_color.rgb * mix(vec3(1.0), vec3(0.50, 0.54, 0.62), shadow)), v_fog.g)), v_color.a);
}
"""

        private const val BILLBOARD_VERTEX = """
attribute vec3 a_position;
attribute vec3 a_offset;     // right, up, and how far towards the eye for depth testing
attribute vec2 a_texCoord0;
attribute vec4 a_color;
uniform mat4 u_projView;
uniform float u_offsetX;
uniform vec3 u_up;
uniform vec3 u_toEye;
varying vec2 v_texCoord;
varying vec4 v_color;
varying vec2 v_fog;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_texCoord = a_texCoord0;
    v_color = a_color;
    vec3 at = a_position + u_up * a_offset.y;
    at.x += a_offset.x + u_offsetX;
    gl_Position = u_projView * vec4(at, 1.0);
    vec4 nearer = u_projView * vec4(at + u_toEye * a_offset.z, 1.0);
    gl_Position.z = nearer.z / nearer.w * gl_Position.w;
}
"""
        private const val BILLBOARD_FRAGMENT = """
uniform sampler2D u_texture;
varying vec2 v_texCoord;
varying vec4 v_color;
varying vec2 v_fog;
void main() {
    vec4 color = texture2D(u_texture, v_texCoord) * v_color;
    if (color.a < 0.05 || v_fog.r < 0.60) discard;
    gl_FragColor = vec4(remembered(color.rgb, v_fog.g), color.a);
}
"""

        private const val MODEL_VERTEX = """
attribute vec3 a_position;
attribute vec3 a_normal;
attribute vec4 a_color;      // a: 1 plain, 0.5 first nation colour, 0 second nation colour
attribute vec2 a_boneWeight0;
uniform mat4 u_projView;
uniform mat4 u_world;
uniform mat4 u_bones[$MAX_BONES];
uniform vec3 u_nation1;
uniform vec3 u_nation2;
uniform float u_sunlit;      // 0 in the shadow of scenery
varying vec3 v_color;
void main() {
    mat4 bone = u_world * u_bones[int(a_boneWeight0.x + 0.5)];
    vec3 normal = normalize((bone * vec4(a_normal, 0.0)).xyz);
    vec3 nation = a_color.a > 0.25 ? u_nation1 : u_nation2;
    vec3 base = a_color.a > 0.75 ? a_color.rgb : a_color.rgb * nation;
    v_color = base * lightOn(normal, u_sunlit) * 1.06;
    gl_Position = u_projView * bone * vec4(a_position, 1.0);
}
"""
        private const val MODEL_FRAGMENT = """
uniform vec4 u_tint;
uniform float u_alpha;
varying vec3 v_color;
void main() { gl_FragColor = vec4(aired(graded(mix(v_color, u_tint.rgb, u_tint.a))), u_alpha); }
"""
    }
}

// Compilers drop uniforms that make no difference to the result, and each device's compiler has its own idea of which. libGDX treats setting a
// missing one as an error, so every uniform is set through these.
internal fun ShaderProgram.set(name: String, value: Int) { if (hasUniform(name)) setUniformi(name, value) }
internal fun ShaderProgram.set(name: String, x: Float) { if (hasUniform(name)) setUniformf(name, x) }
internal fun ShaderProgram.set(name: String, x: Float, y: Float) { if (hasUniform(name)) setUniformf(name, x, y) }
internal fun ShaderProgram.set(name: String, x: Float, y: Float, z: Float) { if (hasUniform(name)) setUniformf(name, x, y, z) }
internal fun ShaderProgram.set(name: String, x: Float, y: Float, z: Float, w: Float) { if (hasUniform(name)) setUniformf(name, x, y, z, w) }
