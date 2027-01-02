package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Crowd
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.unciv.utils.DebugUtils

/**
 *  All GLSL of the 3D map. GLSL ES 1.00 without extensions, which is what the iOS build's GLES 2 context (MetalANGLE) accepts and desktop GL
 *  compiles too.
 */
/**
 *  @param isEconomical Leave out what costs many texture reads per pixel
 *  @param hasShadowMap Take shadows from a [ShadowMap] instead of the baked [ShadowMask]
 */
class Map3DShaders(val isEconomical: Boolean, val hasShadowMap: Boolean, val hasMaterials: Boolean = false) : Disposable {
    private val compiled = ArrayList<ShaderProgram>()
    private val terrains = arrayOfNulls<ShaderProgram>(TerrainField.Ground.entries.size * 2)

    /**
     *  The shader for one kind of ground. Each reads only the textures it needs, which is most of what the ground costs.
     *  @param isFar From so far away that the relief of grass and sand cannot be seen
     */
    fun terrain(ground: TerrainField.Ground, isFar: Boolean): ShaderProgram {
        val index = ground.ordinal * 2 + (if (isFar) 1 else 0)
        terrains[index]?.let { return it }
        val parts = (if (ground != TerrainField.Ground.Water) "#define HAS_LAND\n" else "") +
            // Nowhere steep, nor near water, nor as high as snow lies: what those need is left out
            (if (ground == TerrainField.Ground.Land) "#define IS_LEVEL\n" else "") +
            (if (ground == TerrainField.Ground.Shore || ground == TerrainField.Ground.Water) "#define HAS_WATER\n" else "") +
            (if (!isFar || ground == TerrainField.Ground.Heights) "#define HAS_RELIEF\n" else "") +
            (if (ground == TerrainField.Ground.Heights || !isFar && ground == TerrainField.Ground.Shore) "#define HAS_CLIFFS\n" else "")
        return compile("terrain $ground", TERRAIN_VERTEX, parts + TERRAIN_FRAGMENT).also { terrains[index] = it }
    }

    /** All kinds of ground at once, for when so many chunks are in view that a call for each kind in each of them costs more than the textures it saves */
    val farTerrain by lazy { compile("far terrain", TERRAIN_VERTEX, "#define HAS_LAND\n#define HAS_WATER\n" + TERRAIN_FRAGMENT) }

    /** For the benchmark, see [DrawStages.Stage.GroundShading] */
    val flatTerrain by lazy { compile("flat terrain", TERRAIN_VERTEX, FLAT_FRAGMENT) }
    /** The same for [DrawStages.Stage.Smoothing] */
    val copying by lazy { compile("copying", SMOOTHING_VERTEX, COPY_FRAGMENT) }

    val backdrop = compile("backdrop", BACKDROP_VERTEX, BACKDROP_FRAGMENT)
    val prop = compile("prop", PROP_VERTEX, PROP_FRAGMENT)
    val decal = compile("decal", DECAL_VERTEX, DECAL_FRAGMENT)
    val range = compile("range", RANGE_VERTEX, RANGE_FRAGMENT)
    val outline = compile("outline", OUTLINE_VERTEX, OUTLINE_FRAGMENT)
    val billboard = compile("billboard", BILLBOARD_VERTEX, BILLBOARD_FRAGMENT)
    private val unitMaterial = if (hasMaterials) "#define MATERIAL\n" else ""
    val model = compile("model", unitMaterial + MODEL_VERTEX, unitMaterial + MODEL_FRAGMENT)
    /** Many of them in one mesh, see models.Crowd */
    val crowd = compile("crowd", unitMaterial + CROWD_VERTEX, "$unitMaterial#define CROWD\n$MODEL_FRAGMENT")
    private val buildingVertex = if (hasMaterials) MaterialShader.VERTEX else BuildingShader.VERTEX
    private val buildingFragment = if (hasMaterials) MaterialShader.FRAGMENT else BuildingShader.FRAGMENT
    val building = compile("building", buildingVertex, buildingFragment)
    /** While one kind of buildings takes the place of the other. By itself, as a shader that leaves out pixels is slower for all of them on a phone. Economy shows only one kind. */
    val buildingFading = if (isEconomical) null else compile("fading building", buildingVertex, "#define FADING\n$buildingFragment")
    /** Natural wonders, see [Landmarks] */
    val landmark by lazy { compile("landmark", LandmarkShader.VERTEX, LandmarkShader.FRAGMENT) }
    val smoothing = compile("smoothing", SMOOTHING_VERTEX, SMOOTHING_FRAGMENT)
    val pavement = compile("pavement", "#define GROUND\n$buildingVertex", "#define GROUND\n$buildingFragment")
    /** From high above, and for [DrawStages.Stage.Materials]: the same colours without relief and reflections */
    val plainBuilding = if (hasMaterials) compile("plain building", buildingVertex, "#define PLAIN\n$buildingFragment") else building
    val plainPavement = if (hasMaterials) compile("plain pavement", "#define GROUND\n$buildingVertex", "#define PLAIN\n#define GROUND\n$buildingFragment") else pavement
    // Seen from the sun, for the shadow map
    val groundDepth = if (hasShadowMap) compile("ground depth", GROUND_DEPTH_VERTEX, DEPTH_FRAGMENT) else null
    val propDepth = if (hasShadowMap) compile("prop depth", PROP_DEPTH_VERTEX, PROP_DEPTH_FRAGMENT) else null
    val modelDepth = if (hasShadowMap) compile("model depth", MODEL_DEPTH_VERTEX, DEPTH_FRAGMENT) else null
    val crowdDepth = if (hasShadowMap) compile("crowd depth", CROWD_DEPTH_VERTEX, DEPTH_FRAGMENT) else null

    /** Also those that are otherwise compiled when first needed. @return how many there are */
    fun compileAll(): Int {
        for (ground in TerrainField.Ground.entries) for (isFar in listOf(true, false)) terrain(ground, isFar)
        farTerrain
        landmark
        return compiled.size
    }

    override fun dispose() {
        for (shader in compiled) shader.dispose()
        compiled.clear()
        MapMesh.shadersChanged()
    }

    /** They can use everything in [SCENE], and in fragment shaders [LIGHT] and [VIGNETTE] */
    private fun compile(name: String, vertex: String, fragment: String): ShaderProgram {
        val defines = (if (isEconomical) "#define ECONOMY\n" else "") + (if (hasShadowMap) "#define SHADOW_MAP\n" else "")
        val shader = ShaderProgram(defines + PRECISION_VERTEX + SCENE + vertex, (if (hasMaterials) MaterialShader.EXTENSION else "") + defines + PRECISION_FRAGMENT + SCENE + LIGHT + VIGNETTE + fragment + (if (DebugUtils.BREAK_3D_MAP) "#error broken on purpose" else ""))
        compiled.add(shader)
        if (shader.isCompiled) return shader
        val log = shader.log
        dispose() // As the constructor may be failing, nobody else would
        throw IllegalStateException("3D map shader '$name' failed to compile:\n$log")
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
#ifdef GL_FRAGMENT_PRECISION_HIGH
#define EXACT highp
#endif
#endif
#ifndef EXACT
#define EXACT
#endif
"""

        /** Shared by every shader so that light, fog of war and paper look the same on everything */
        private const val SCENE = """
uniform sampler2D u_fog;     // r: explored, g: in view now
uniform vec4 u_fogRect;      // world x and z of the texture's origin, texture widths per world unit
const vec3 SUN = vec3(-0.735, 0.640, -0.224); // same as in ShadowCasters

vec2 fogCoord(vec3 world) { return (world.xz - u_fogRect.xy) * u_fogRect.zw; }

// Unexplored land lies flat, so no mountain gives itself away
float risen(float explored) { return smoothstep(0.42, 0.75, explored); }
// While a part of the map is new: from 0 to 1 all that stands on it comes out of the ground, and what lies on it appears
uniform float u_rise;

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

// Land seen before but not in view now: the same land in the dusk, with little colour left
vec3 dusky(vec3 color) {
    float light = dot(color, vec3(0.30, 0.59, 0.11));
    return mix(vec3(light) * vec3(0.92, 0.97, 1.08), color, 0.42) * 0.66 + 0.012;
}
vec3 remembered(vec3 color, float inView) { return mix(dusky(color), color, smoothstep(0.30, 0.70, inView)); }

// Texture coordinates may only be scaled by multiples of 1/4: that keeps the pattern unbroken where the world wraps around
vec4 fineDetail(vec2 at, sampler2D detail) { return texture2D(detail, at * 2.0); }
vec4 broadDetail(vec2 at, sampler2D detail) { return texture2D(detail, at * 0.5 + 0.37); }
uniform float u_lap;         // radians per world unit, whole waves around the world
// One pattern would be seen to repeat from afar. Two of them come, go and turn from light to dark in waves much longer than they are.
vec3 paper(vec2 world, vec4 fine, vec4 broad) {
    float x = world.x * u_lap;
    float slowA = sin(x + world.y * 0.23 + 1.7 * sin(world.y * 0.31));
    float slowB = sin(x * 2.0 - world.y * 0.53 + 1.4 * sin(x - world.y * 0.19) + 1.0);
    float stain = 0.5 + (broad.a - 0.5) * slowA + (broad.r - 0.5) * 0.9 * slowB + 0.14 * slowA * slowB;
    // Lines of faded ink, like those of heights on an old map
    float ink = smoothstep(0.10, 0.02, abs(fract(stain * 5.0 + slowA) - 0.5)) * (0.35 + 0.65 * broad.b);
    return mix(vec3(0.72, 0.61, 0.43), vec3(0.87, 0.78, 0.60), clamp(stain, 0.0, 1.0)) * (0.93 + 0.10 * fine.r) * (1.0 - 0.13 * ink);
}
"""

        /**
         *  Light and shadow. Colours come in as they look on screen; [lit] returns amounts of light, which [finished] or [toned] turn into colours again.
         */
        private const val LIGHT = """
uniform vec3 u_toEye;
uniform float u_shadowShift;    // same as u_offsetX
uniform sampler2D u_shadow;     // baked: with a shadow map only the darkness around the foot of things, otherwise their shadows too
uniform vec4 u_shadowRect;
float bakedAt(vec3 world) { return texture2D(u_shadow, (world.xz - u_shadowRect.xy) * u_shadowRect.zw).a; }

// Shadows of clouds drifting over the land, several tiles wide. They give it scale. Whole multiples of the first number keep them
// unbroken where the world wraps around.
#ifdef ECONOMY
float clouds(vec3 world) { return 1.0; }
#else
float g_inView = 1.0;        // 0 where nothing is known to move
uniform vec2 u_clouds;       // radians per world unit, how far they have drifted in radians
float clouds(vec3 world) {
    float x = world.x * u_clouds.x + u_clouds.y;
    float z = world.z * 0.43;
    float cover = sin(x + 1.4 * sin(z * 1.3)) * 0.6 + sin(z + 1.1 * sin(x * 2.0) + 1.0) * 0.5;
    return 1.0 - 0.40 * smoothstep(0.18, 0.72, cover) * g_inView;
}
#endif

// How much of the sun reaches a place, 0 to 1. world: before it is moved to another copy of the world
#ifdef SHADOW_MAP
uniform EXACT sampler2D u_shadowMap;    // a distance in several colours would lose its finer parts in mediump
uniform mat4 u_shadowView;
uniform vec2 u_shadowSize;
float isLit(vec2 texel, float depth) { return step(depth, dot(texture2D(u_shadowMap, texel / u_shadowSize), vec4(1.0, 1.0 / 255.0, 1.0 / 65025.0, 0.0))); }
float sunlitAt(vec3 world, vec3 normal) {
    float cloudy = clouds(world);
    vec3 at = (u_shadowView * vec4(world + vec3(u_shadowShift, 0.0, 0.0) + normal * 0.022 + SUN * 0.012, 1.0)).xyz * 0.5 + 0.5;
    vec2 place = at.xy * u_shadowSize;
    // Four readings, weighted so that the edge moves smoothly
    vec2 corner = floor(place - 0.5) + 0.5;
    vec2 b = place - corner;
    return cloudy * mix(
        mix(isLit(corner, at.z), isLit(corner + vec2(1.0, 0.0), at.z), b.x),
        mix(isLit(corner + vec2(0.0, 1.0), at.z), isLit(corner + vec2(1.0, 1.0), at.z), b.x), b.y
    );
}
float groundSunlitAt(vec3 world, vec3 normal) { return sunlitAt(world, normal); }
float openSkyAt(vec3 world) { return 1.0 - 0.62 * bakedAt(world); }
#else
// Scenery has its shadows in its colours then
float sunlitAt(vec3 world, vec3 normal) { return clouds(world); }
float groundSunlitAt(vec3 world, vec3 normal) { return clouds(world) * (1.0 - 0.92 * bakedAt(world)); }
float openSkyAt(vec3 world) { return 1.0; }
#endif

// albedo: colour of the material. ao: how much of the sky it sees. gloss: 0 matt to 1 glass
vec3 lit(vec3 albedo, vec3 normal, float sunlit, float ao, float gloss, vec3 toEye) {
    float sun = max(dot(normal, SUN), 0.0) * sunlit * mix(1.0, ao, 0.3);
    // Blue from above, warm from the ground; a weak light from the player's side keeps faces and housefronts from going dark
    vec3 sky = mix(vec3(0.30, 0.27, 0.24), vec3(0.50, 0.66, 0.94), normal.y * 0.5 + 0.5);
    float fill = max(dot(normal, vec3(0.20, 0.30, 0.93)), 0.0);
    vec3 light = vec3(3.02, 2.48, 1.74) * sun + (sky + vec3(0.24, 0.22, 0.20) * fill) * ao;
    vec3 color = albedo * albedo * light;
#ifndef ECONOMY
    // Most things are matt
    if (gloss > 0.0) {
        float shine = max(dot(normal, normalize(SUN + toEye)), 0.0);
        color += vec3(1.0, 0.92, 0.78) * sun * gloss * pow(shine, 10.0 + 110.0 * gloss) * 2.4;
        // Never a negative base: pow would return nonsense where a surface faces the viewer exactly
        color += sky * ao * gloss * pow(1.0 - clamp(dot(normal, toEye), 0.0, 1.0), 4.0) * 0.5;
    }
#endif
    return color;
}

// From amounts of light to colours. Bright things lose colour gently instead of being cut off.
vec3 toned(vec3 light) {
    vec3 x = light * 0.56;
    vec3 color = sqrt(clamp(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0));
    // The curve takes some of the colour away; this is a map to be read outdoors
    return clamp(mix(vec3(dot(color, vec3(0.30, 0.59, 0.11))), color, 1.07), 0.0, 1.0);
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
    float far = smoothstep(0.72, 1.06, (gl_FragCoord.y - u_view.y) * u_view.w);
    return mix(color * vignette(), vec3(0.70, 0.77, 0.83), far * 0.20);
}
// The last step for everything in the world. fog: what u_fog says there
vec3 finished(vec3 light, vec2 fog) { return aired(remembered(toned(light), fog.g)); }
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

        /** What is painted on tiles: lens tint, hex grid, highlights. The ground has it, and what is laid on the ground, or fields would hide it. */
        const val PAINT = """
uniform sampler2D u_tiles;   // see TilePaintTexture. No mipmaps, so it may be read inside of branches.
uniform float u_grid;
float g_level = 1.0;         // 0 on steep ground, where hatching would be drawn out into dark streaks
uniform vec3 u_pixel;        // world units per pixel at depth 1, sine of how steeply the camera looks down, pixels per point
uniform float u_wash;        // 1 for lens colours that lie over the land, less where they only tint it

// Which of the tile's six sides a point is nearest to
float sideOf(vec2 local) { return mod(floor(atan(-local.y, local.x) / 1.0471976 + 6.0), 6.0); }
// Whether bit number [side] is set in a byte
float hasEdge(float edges, float side) { return mod(floor(floor(edges * 255.0 + 0.5) / exp2(side) + 0.001), 2.0); }

// How far a point of a tile is from the side it is nearest to, in points on the screen. A side that runs across the screen is seen
// foreshortened. Lines measured like this are as sharp and as wide at any zoom and on any screen.
float pointsFromSide(vec2 local, float side) {
    float angle = (side + 0.5) * 1.0471976;
    vec2 across = vec2(cos(angle), sin(angle));
    float away = 0.8660254 - dot(vec2(local.x, -local.y), across);
    return away * length(vec2(across.x, across.y * u_pixel.y)) * gl_FragCoord.w / (u_pixel.x * u_pixel.z);
}
// How much of a pixel is covered by what reaches so many points from a side
float within(float points, float reach) { return clamp((reach - points) * u_pixel.z + 0.5, 0.0, 1.0); }

// tile: its place in u_tiles. local: relative to its middle. edge: 0 in its middle, 1 along its edge. mark: colour and strength of the highlight
vec3 painted(vec3 color, vec2 tile, vec2 local, float edge, out vec4 mark) {
    mark = vec4(0.0);
    vec4 marks = texture2D(u_tiles, tile + vec2(0.0, 0.25));
    // Most tiles have none of it
    if (marks.a < 0.5) return color;
    vec4 lens = texture2D(u_tiles, tile + vec2(0.0, 0.5));
    vec4 highlight = texture2D(u_tiles, tile);
    // From afar the colours of nations: hills and woods still show, as they would through a glaze
    vec3 glaze = lens.rgb * (0.50 + 0.95 * dot(color, vec3(0.30, 0.59, 0.11)));
    color = mix(color, u_wash < 0.0 ? glaze : lens.rgb, lens.a * 0.9 * abs(u_wash));
    vec4 lensLine = texture2D(u_tiles, tile + vec2(0.0, 0.75));  // a: edges to draw, hatching
    float side = sideOf(local);
    float away = pointsFromSide(local, side);
    if (lensLine.a > 0.0) {
        // Diagonals a quarter of a tile apart, parallel to one of its sides, so they carry on in the next tile
        float across = abs(fract(dot(local, vec2(0.8660254, 0.5)) / 0.4330127) - 0.5);
        float line = hasEdge(lensLine.a, 6.0) * smoothstep(0.085, 0.045, across) * 0.75 * g_level;
        // Just inside the sides, leaving a gap to the neighbour's
        float border = within(away, 4.0) * (1.0 - within(away, 2.0));
        line = max(line, border * hasEdge(lensLine.a, side));
        color = mix(color, lensLine.rgb, line);
    }
    color = mix(color, vec3(0.98, 0.95, 0.85), within(away, 0.55) * step(0.5, marks.g) * u_grid * 1.7);
    // The one the player has chosen has its line drawn by itself, see Outlines
    float chosen = step(0.995, highlight.a);
    float outline = hasEdge(marks.r, side) * (1.0 - chosen);
    float range = hasEdge(marks.b, side);
    // A thin crisp line along the outside of an area, with a soft light fading inwards
    float near = max(0.0, 1.0 - away / 9.0);
    // White is where a unit can go. In a cool blue of its own, as white is for what is chosen, and on a hairline of shade to be seen on snow
    float reach = step(2.98, highlight.r + highlight.g + highlight.b) * (1.0 - chosen);
    color = mix(color, vec3(0.03, 0.10, 0.24), reach * outline * within(away, 3.8) * 0.5);
    float line = within(away, 1.7 + 0.6 * reach) * mix(0.76, 1.0, reach);
    float fill = mix(mix(0.22, 0.15, reach), 0.07, chosen);
    mark = vec4(mix(highlight.rgb, vec3(0.56, 0.82, 1.0), reach), highlight.a * (fill + outline * max(line, near * near * mix(0.42, 0.55, reach))));
    mark.a = min(mark.a, 1.0);
    color = mix(color, mark.rgb, mark.a);
    // The range a lens shows: a pale blue line on a hairline of shade, with more of a glow than any other
    color = mix(color, vec3(0.03, 0.08, 0.18), range * within(away, 4.2) * 0.55);
    float wide = max(0.0, 1.0 - away / 14.0);
    color = mix(color, vec3(0.45, 0.78, 1.0), range * wide * wide * 0.55);
    return mix(color, vec3(0.88, 0.96, 1.0), range * within(away, 2.6));
}
"""

        /** Wind that comes in waves, running over the land. at: world x and z. Unbroken where the world wraps around. */
        private const val GUST = """
uniform vec2 u_wind;         // radians per world unit, whole waves around the world; seconds
float gust(vec2 at) {
    float front = sin(at.x * u_wind.x * 2.0 + at.y * 0.55 - u_wind.y * 1.15 + 1.3 * sin(at.y * 0.6 + at.x * u_wind.x));
    return smoothstep(0.15, 0.95, front);
}
"""

        private const val TERRAIN_FRAGMENT = "#ifndef ECONOMY\n" + GUST + "#endif\n" + PAINT + """
// Colours of level land, as in TerrainField
const vec3 GRASSLAND = vec3(0.35, 0.47, 0.21);
const vec3 PLAINS = vec3(0.585, 0.565, 0.315);
const vec3 DESERT = vec3(0.81, 0.70, 0.515);
const vec3 TUNDRA = vec3(0.45, 0.44, 0.29);
const vec3 SNOW = vec3(0.76, 0.80, 0.86);
uniform sampler2D u_detail;  // r: grass, g: sand ripples, b: rock cracks, a: soft clouds
uniform sampler2D u_ground;  // height of r: grass, g: soil, b: sand, a: rock, no height but the light on it
uniform sampler2D u_water;   // r, g: slope of waves, b: foam, a: light on the bottom
varying vec2 v_local;
uniform vec2 u_detailScale;
uniform float u_time;
uniform vec2 u_latitude;     // z of the equator, 1 / distance to the poles
uniform float u_near;        // 1 near, 0 from afar, where fine detail turns into noise
varying vec4 v_world;
varying vec4 v_shape;
varying vec4 v_color;
varying vec4 v_material;
varying vec4 v_coords;

void main() {
    vec2 at = v_world.xz * u_detailScale;
    // Mipmapped textures must be read outside of every branch: the mip level comes from the neighbouring pixels,
    // and is undefined (in GLSL ES and in Metal) where those take another path. u_fog and u_tiles have no mipmaps.
    vec4 fine = fineDetail(at, u_detail);
    vec4 broad = broadDetail(at, u_detail);
#ifdef ECONOMY
    // Waves. The broad pattern bends the finer ones, so that they do not repeat visibly.
    float drift = u_time * 0.010;
    float waveA = texture2D(u_detail, at * 0.75 + (broad.ra - 0.5) * 0.22 + vec2(drift, drift * 0.6)).a;
#ifdef HAS_WATER
    float waveB = texture2D(u_detail, at * vec2(1.7, 2.9) + (waveA - 0.5) * 0.16 + vec2(-drift * 1.2, drift * 1.6)).a;
#endif
#else
#ifdef HAS_LAND
    // The height here and a step to either side: from that, how the surface leans
    const float STEP = 1.5 / 1024.0;
    vec4 height = texture2D(u_ground, at);
#ifdef HAS_RELIEF
    vec4 leanX = height - texture2D(u_ground, at + vec2(STEP, 0.0));
    vec4 leanZ = height - texture2D(u_ground, at + vec2(0.0, STEP));
#else
    vec4 leanX = vec4(0.0);
    vec4 leanZ = vec4(0.0);
#endif
#ifdef HAS_CLIFFS
    // The same rock seen from the side it leans to the most, or stripes would run along slopes that lie askew
    float askew = smoothstep(-0.12, 0.12, abs(v_shape.x) - abs(v_shape.y));
    float cliff = mix(texture2D(u_ground, vec2(at.x * 2.0, v_world.w * 0.84)).a, texture2D(u_ground, vec2(at.y * 2.0 + 0.37, v_world.w * 0.84)).a, askew);
#else
    // Nothing is steep here
    float cliff = height.a;
#endif
#endif
#ifdef HAS_WATER
    vec2 bend = (broad.ra - 0.5) * 0.10;
    float drift = u_time * 0.012;
    vec4 waveA = texture2D(u_water, at + bend + vec2(drift, drift * 0.6));
#ifdef HAS_RELIEF
    vec4 waveB = texture2D(u_water, at * 1.75 - bend + vec2(-drift * 0.8, drift * 1.1) + 0.37);
#else
    vec4 waveB = waveA;
#endif
#endif
#endif
    vec2 fog = texture2D(u_fog, v_coords.xy).rg;
#ifndef ECONOMY
    g_inView = smoothstep(0.30, 0.70, fog.g);
#endif

    vec3 ground = vec3(v_world.x, max(v_world.y, 0.0), v_world.z);
#ifdef HAS_WATER
    float depth = max(-v_world.w, 0.0);
#ifdef HAS_LAND
    float river = smoothstep(0.40, 0.36, v_shape.z + (fine.a - 0.5) * 0.10 + (broad.a - 0.5) * 0.08);
#else
    const float river = 0.0; // Rivers end at the shore
#endif
    float wet = max(smoothstep(0.0, 0.012, depth), river);
#endif

    // What follows costs hundreds of steps for each pixel of the screen, and most pixels need few of them. So whatever is only somewhere, like snow, sand or a
    // river's bank, is asked for first. Each condition leaves out what would come to exactly nothing: weights that are 0 in the mesh, and heights beyond the
    // reach of the noise that frays the edges. Leaving them out changes no pixel. No texture with mipmaps may be read in there, see above.
#ifndef HAS_LAND
    vec3 land = v_color.rgb;
    vec3 landLight = vec3(0.0);
    float sunlit = groundSunlitAt(ground, vec3(0.0, 1.0, 0.0));
#else
    // Land
    vec3 normal = vec3(v_shape.x, sqrt(max(0.0, 1.0 - dot(v_shape.xy, v_shape.xy))), v_shape.y);
    float steep = smoothstep(0.80, 0.55, normal.y);
    vec4 material = v_material;
    vec3 land = v_color.rgb;
    float mask = bakedAt(vec3(v_world.xyz));
#ifdef ECONOMY
    land = mix(land, vec3(0.44, 0.41, 0.36), steep * (1.0 - material.w) * 0.75);
    material.z = max(material.z, steep);
    float pattern = material.x * (fine.r - 0.5) * 0.26
                  + material.y * (fine.g - 0.5) * 0.20
                  + material.z * (fine.b - 0.5) * 0.60
                  + material.w * (fine.a - 0.5) * 0.22;
    land *= 1.0 + pattern + (broad.a - 0.5) * 0.18;
    // Drier and lusher patches in the grass
    land = mix(land, land * vec3(1.12, 1.03, 0.86), material.x * smoothstep(0.45, 0.85, broad.r) * 0.6);
#else
    float snow = 0.0;
    float wetSand = 0.0;
#ifdef HAS_WATER
    // Nothing is left of the land where the water is deep enough. But near by, how the land leans decides where on the water a shadow ends.
#ifdef SHADOW_MAP
    if (wet < 1.0 || u_near > 0.0) {
#else
    if (wet < 1.0) {
#endif
#endif
    material /= max(0.001, dot(material, vec4(1.0)));
    // The mesh only knows a broad, soft change from one kind of land to the next. Broken up here: grass runs out in tongues and patches along which
    // it is thick or thin, over dry grass, over sand, and snow lies in the hollows.
    float tongue = clamp(0.5 + (broad.a - 0.5) * 0.60 + (broad.b - 0.6) * 0.40 + (fine.r - 0.5) * 0.55 + (height.r - 0.58) * 0.70, 0.24, 0.76);
    float growing = material.x + material.y;
    float dry = material.y / max(growing, 0.001);
    vec2 share_ = clamp(vec2(dry / 0.222, (dry - 0.222) / 0.778), 0.0, 1.0); // from grassland to plains, from there to desert
    vec2 broken = vec2(0.0);
    if (material.y > 0.0) {
        broken = smoothstep(vec2(tongue - 0.22), vec2(tongue + 0.22), share_);
        vec3 soft = mix(mix(GRASSLAND, PLAINS, share_.x), DESERT, share_.y);
        land *= mix(vec3(1.0), mix(mix(GRASSLAND, PLAINS, broken.x), DESERT, broken.y) / soft, growing);
    }
    dry = broken.x * 0.222 + broken.y * 0.778;
    float snowy = 0.0;
    float rest = 1.0;
    if (material.w > 0.0) {
        snowy = smoothstep(tongue - 0.20, tongue + 0.20, material.w);
        land *= mix(TUNDRA, SNOW, snowy) / mix(TUNDRA, SNOW, material.w);
        rest = (1.0 - snowy) / max(0.001, 1.0 - material.w);
    }
    material = vec4(growing * (1.0 - dry) * rest, growing * dry * rest, material.z * rest, snowy);
    if (material.z > 0.0) {
        // Bare rock ends in an edge, with grass in its cracks
        float rocky = material.z * smoothstep(tongue - 0.28, tongue + 0.16, material.z + 0.10);
        material.xy *= 1.0 + (material.z - rocky) / max(growing * rest, 0.05);
        material.z = rocky;
    }
    // Drier, lusher and mossy patches, several tiles across and smaller
    // Real meadows are far less green than one thinks
    vec3 green = mix(vec3(dot(land, vec3(0.32, 0.58, 0.10))), land, 0.72);
    green *= mix(vec3(0.80, 0.90, 0.82), vec3(1.06, 0.97, 0.83), smoothstep(0.20, 0.85, broad.r * 0.55 + broad.a * 0.45));
    green *= 0.70 + 0.46 * height.r + 0.16 * (broad.a - 0.5);
#ifdef HAS_RELIEF
    // Grass shows its pale side where a gust runs through it
    if (u_near * g_inView > 0.0) green *= 1.0 + gust(v_world.xz + (broad.ra - 0.5) * 1.2) * (height.r - 0.25) * 0.34 * u_near * g_inView;
#endif
    vec3 earth = vec3(0.44, 0.36, 0.26) * (0.58 + 0.66 * height.g);
    // Earth shows where the grass is thin, in woods and where the slope is too steep for it. It lies lower, so grass covers its edges.
    float bare = smoothstep(0.50, 0.95, broad.g * 0.45 + broad.a * 0.55) * 0.42 + mask * 0.48 * smoothstep(0.42, 0.36, v_color.g) + smoothstep(0.84, 0.60, normal.y) * 0.62 + broken.x * 0.10;
    green = mix(green, earth, smoothstep(0.35, 0.65, bare + (height.g - height.r) * 0.55));
    vec3 dune = land * (0.72 + 0.42 * height.b);
    vec3 stone = vec3(0.0);
    if (material.z > 0.0) {
        // Where a slope is neither steep nor level, its pattern is that of the cliffs: the one from above is drawn out there
        float broken_ = mix(height.a, cliff, smoothstep(0.97, 0.86, normal.y));
        stone = mix(vec3(0.50, 0.485, 0.46), land, 0.10 + 0.45 * material.z) * (0.26 + 1.12 * broken_);
    }
    // Snow: drifts with blue hollows, hard ripples made by the wind, and stones that stick out
    vec3 white = vec3(0.0);
    if (material.w > 0.0) {
    float drift_ = height.b * 0.55 + broad.a * 0.75 - 0.30;
    white = land * mix(vec3(0.80, 0.88, 1.02), vec3(1.10, 1.09, 1.07), smoothstep(0.10, 0.75, drift_));
    white = mix(white, vec3(0.44, 0.42, 0.41) * (0.5 + 0.8 * height.a), smoothstep(0.66, 0.80, height.a * 0.45 + broad.b * 0.30 + broad.r * 0.35) * 0.75 * step(0.05, v_world.w));
    // Ice on the sea: floes with dark blue cracks between them
    float ice = material.w * smoothstep(0.17, 0.12, v_world.w) * step(0.55, v_color.b - v_color.r * 0.35);
    white = mix(white, vec3(0.30, 0.52, 0.66), ice * smoothstep(0.34, 0.16, height.a) * 0.85);
    }
#ifdef IS_LEVEL
    const float isWall = 0.0;
    land = green * material.x + dune * material.y + stone * material.z + white * material.w;
#else
    // Cliffs: blocks in layers, bent and broken
    vec3 below = land;
    land = green * material.x + dune * material.y + stone * material.z + white * material.w;
    float isWall = 0.0;
    if (steep > 0.0) {
        vec3 wall = mix(mix(vec3(0.58, 0.545, 0.49), vec3(0.545, 0.55, 0.56), smoothstep(0.35, 0.65, broad.a)), below * 1.12, 0.10 + 0.50 * material.z) * (0.20 + 1.22 * cliff);
        isWall = smoothstep(0.42, 0.58, steep + (cliff - 0.5) * 0.9 * smoothstep(0.0, 0.25, steep)) * (1.0 - material.w * 0.6);
        land = mix(land, wall, isWall);
    }
#endif
    vec4 share = vec4(material.x * (1.0 - bare * 0.5), material.x * bare * 0.5, material.y + material.w * 1.3, 0.0);
    // The pattern seen from above would be drawn out into stripes down a wall
    normal += vec3(dot(leanX, share), 0.0, dot(leanZ, share)) * 2.6 * u_near * (1.0 - isWall);
    normal = normalize(normal);
#endif
#ifndef IS_LEVEL
    // Snow settles on high ground, less on cliffs
    // and lies lower towards the poles. On the way down it breaks up into tongues between the rocks.
    float cold = smoothstep(0.40, 0.90, abs(v_world.z - u_latitude.x) * u_latitude.y);
    float snowLine = mix(1.22, 0.80, cold);
    float ragged = (fine.b - 0.5) * 0.36 + (broad.a - 0.5) * 0.34;
#ifdef ECONOMY
    float snow = smoothstep(snowLine, snowLine + 0.18, v_world.w + ragged - smoothstep(0.62, 0.30, normal.y) * 0.4);
    land = mix(land, vec3(0.92, 0.94, 0.98), snow);
#else
    ragged += (cliff - 0.5) * 0.56;
    // The lowest line less the most that it is ragged
    if (v_world.w > 0.80 - 0.64) {
        snow = smoothstep(snowLine, snowLine + 0.16, v_world.w + ragged - smoothstep(0.66, 0.30, normal.y) * 0.46);
        // It lies over the same faces as the rock, and is blue where they look away from the sun
        land = mix(land, mix(vec3(0.62, 0.73, 0.90), vec3(0.95, 0.96, 0.98), smoothstep(0.12, 0.62, cliff * 0.75 + height.b * 0.25)), snow);
    }
#endif
#ifdef ECONOMY
    float wetSand = 0.0;
#endif
    // A shore, as far up as sand and waves reach
    if (v_shape.z >= 0.99 && v_world.w < 0.101) {
    // Beach, but not around marsh pools or river banks
    float beach = smoothstep(0.075, 0.015, v_world.w + (fine.a - 0.5) * 0.05) * step(0.99, v_shape.z);
    land = mix(land, vec3(0.82, 0.75, 0.58) * (0.9 + 0.2 * fine.g), beach * (1.0 - material.w) * 0.85);
    // Where the last wave has been
    wetSand = smoothstep(0.024, 0.008, v_world.w + (fine.a - 0.5) * 0.02) * step(0.99, v_shape.z) * (1.0 - material.w);
#if defined(HAS_WATER) && !defined(ECONOMY)
    // Each wave runs up the beach, leaves it wet and draws back
    float reachOfWave = 0.004 + 0.034 * (0.5 + 0.5 * sin(u_time * 0.8 + broad.a * 7.0 + broad.r * 5.0)) * g_inView;
    float isBeach = step(0.99, v_shape.z) * (1.0 - material.w) * step(0.0, v_world.w);
    float swash = smoothstep(reachOfWave, reachOfWave - 0.007, v_world.w) * isBeach;
    float lace = smoothstep(0.011, 0.0, abs(v_world.w - reachOfWave + 0.004) + (waveA.b - 0.5) * 0.006) * isBeach;
    wetSand = max(wetSand, smoothstep(0.044, 0.026, v_world.w) * isBeach * 0.8);
#endif
    land *= 1.0 - 0.36 * wetSand;
#if defined(HAS_WATER) && !defined(ECONOMY)
    land = mix(land, vec3(0.52, 0.72, 0.70), swash * 0.55);
    land = mix(land, vec3(0.97, 0.99, 0.98), lace * 0.85 * g_inView);
#endif
    }
    if (v_shape.z < 0.90) {
    // Banks of a river: lush grass, then earth and gravel with ragged edges, dark where it is wet
    float reach = v_shape.z + (fine.a - 0.5) * 0.10 + (broad.a - 0.5) * 0.08;
    land = mix(land, land * vec3(0.74, 0.84, 0.62), smoothstep(0.80, 0.48, reach) * 0.7);
    land = mix(land, mix(vec3(0.44, 0.36, 0.25), vec3(0.64, 0.58, 0.46), smoothstep(0.35, 0.65, fine.b)), smoothstep(0.54, 0.46, reach) * 0.9);
    land *= 1.0 - 0.45 * smoothstep(0.45, 0.38, reach);
    }
#endif
#if defined(HAS_WATER) && !defined(ECONOMY)
    }
#endif
#if defined(ECONOMY) && defined(IS_LEVEL)
    const float snow = 0.0;
    const float wetSand = 0.0;
#endif
    float sunlit = groundSunlitAt(ground, normal);
    vec3 landLight = vec3(0.0);
#if defined(HAS_WATER) && !defined(ECONOMY)
    if (wet < 1.0)
#endif
    landLight = lit(land, normal, min(sunlit, v_color.a), openSkyAt(ground), max(snow, material.w) * 0.16 + wetSand * 0.35, u_toEye);
#endif

    vec3 color = landLight;
#ifdef HAS_WATER
    vec3 still = vec3(0.0);
    if (wet > 0.0) {
        // The bed of a river is not in the mesh
        float bed = smoothstep(0.40, 0.08, v_shape.z) * 0.24 * step(depth, 0.02);
        float flows = river * step(depth, 0.02);
        depth = max(depth, bed);
        float deep = smoothstep(0.12, 0.66, depth);
#ifdef ECONOMY
        // Turquoise over sand, then teal, then the blue of the open sea, each fading into the next
        vec3 water = mix(vec3(0.36, 0.58, 0.53), vec3(0.15, 0.385, 0.42), smoothstep(0.0, 0.17, depth));
        water = mix(water, vec3(0.085, 0.225, 0.325), deep);
        water = mix(water, mix(vec3(0.34, 0.46, 0.40), vec3(0.15, 0.42, 0.48), smoothstep(0.0, 0.16, depth)), flows * 0.85);
        water = mix(water, v_color.rgb * vec3(0.60, 0.82, 0.78), (1.0 - smoothstep(0.0, 0.13, depth)) * 0.40 * (1.0 - river));
        // Two patterns that pass over each other are waves. v_color.a: where the wind ruffles the sea, in patches much larger than a tile
        float wind = mix(0.45, 1.0, v_color.a) * mix(0.5, 1.0, smoothstep(0.02, 0.25, depth)) * mix(0.55, 1.0, u_near);
        float swell = waveA + waveB - 1.0;
        water *= 0.96 + swell * 0.42 * wind + (broad.a - 0.5) * 0.14 + 0.06 * v_color.a;
        // Sky on their backs, and the sun on the highest
        water = mix(water, vec3(0.42, 0.58, 0.68), 0.05 + 0.20 * smoothstep(0.10, 0.75, swell) * wind);
        water += vec3(0.42, 0.40, 0.34) * smoothstep(0.52, 0.80, swell) * wind * sunlit;
        // Foam with a torn edge along the shore
        float foam = smoothstep(0.034, 0.004, depth + (waveB - 0.5) * 0.030);
        water = mix(water, vec3(0.90, 0.94, 0.93), foam * 0.62 * (1.0 - river));
        color = mix(landLight, water * water * (0.52 + 1.28 * sunlit), wet);
#else
        // v_color.a: where the wind ruffles the sea, in patches much larger than a tile
        float wind = mix(0.35, 1.0, v_color.a) * mix(0.45, 1.0, smoothstep(0.02, 0.30, depth));
        vec2 slope = (waveA.rg + waveB.rg - 1.0) * wind * mix(0.45, 1.0, u_near);
        vec3 surface = normalize(vec3(slope.x * 0.62, 1.0, slope.y * 0.62));
        float through = max(river * 0.02, depth);
        // The bottom, with a net of light on it, seen through water that swallows red first
        vec3 bottom = mix(v_color.rgb * v_color.rgb * vec3(1.05, 1.05, 0.95), vec3(0.19, 0.145, 0.085) * (0.7 + 0.6 * fine.b), flows);
        // Meadows of seagrass on the sand
        bottom *= mix(vec3(1.0), vec3(0.24, 0.42, 0.34), smoothstep(0.50, 0.66, broad.b * 0.4 + broad.r * 0.6) * smoothstep(0.03, 0.10, depth) * (1.0 - flows) * 0.85);
        bottom *= 0.85 + 0.8 * waveB.a * smoothstep(0.12, 0.02, depth) * (1.0 - 0.7 * flows);
        vec3 clear = exp(-through * vec3(19.0, 8.0, 6.2));
        vec3 body = mix(vec3(0.016, 0.098, 0.150), vec3(0.006, 0.040, 0.095), deep);
        body = mix(body, vec3(0.030, 0.128, 0.145), flows);
        vec3 sea = (bottom * clear + body * (1.0 - clear)) * (0.62 + 1.50 * sunlit);
        // Lighter where a wave leans away and lets light through
        sea *= 1.0 + slope.y * 0.75 + (broad.a - 0.5) * 0.16;
        // Sky on the surface, more of it towards the horizon, and the sun on the crests
        float mirror = 0.03 + 0.97 * pow(1.0 - clamp(dot(surface, u_toEye), 0.0, 1.0), 5.0);
        sea = mix(sea, mix(vec3(0.62, 0.74, 0.86), vec3(0.22, 0.42, 0.76), surface.y * surface.y), clamp(mirror * 1.6, 0.0, 0.7));
        vec3 half_ = normalize(SUN + u_toEye);
        vec3 crest = normalize(vec3(slope.x * 1.5, 1.0, slope.y * 1.5));
        sea += vec3(1.0, 0.94, 0.82) * pow(max(dot(crest, half_), 0.0), 60.0) * 1.9 * sunlit * wind;
        // Lines of foam roll in and break up into lace; a little on the open sea where the wind is strong
        float roll = sin(depth * 60.0 + u_time * 0.9 + broad.a * 9.0);
        float shore = smoothstep(0.13, 0.0, depth) * smoothstep(-0.2, 1.0, roll) + smoothstep(0.030, 0.0, depth);
        float foam = smoothstep(0.55, 1.05, shore * 0.95 + waveA.b * 0.62) * (1.0 - flows);
        // Here and there a river breaks over stones along its edge
        if (flows > 0.0) foam += flows * smoothstep(0.62, 0.95, waveA.b * 0.7 + smoothstep(0.10, 0.02, depth) * 0.45) * 0.35;
        foam += smoothstep(0.90, 1.08, v_color.a * 0.45 + waveA.b * waveB.b * 0.95) * smoothstep(0.08, 0.2, depth) * 0.42 * mix(0.35, 1.0, u_near);
        color = mix(landLight, mix(sea, vec3(0.86, 0.90, 0.92) * (0.7 + 1.3 * sunlit), clamp(foam * max(flows, step(0.99, v_shape.z)), 0.0, 0.9)), wet);
#endif
        // Nothing moves in the dusk: still water, dark over the depths
        if (fog.g < 0.70) still = mix(vec3(0.31, 0.37, 0.38), vec3(0.15, 0.20, 0.26), smoothstep(0.02, 0.22, depth));
        if (fog.g < 0.70) still = mix(still, vec3(0.095, 0.135, 0.20), deep) * (0.94 + 0.12 * broad.a);
    }
#endif

    color = toned(color);
    if (fog.g < 0.70) {
        vec3 memory = dusky(color);
#ifdef HAS_WATER
        memory = mix(memory, still, wet);
#endif
        color = mix(memory, color, smoothstep(0.30, 0.70, fog.g));
    }

    vec4 mark;
    g_level = smoothstep(0.62, 0.84, sqrt(max(0.0, 1.0 - dot(v_shape.xy, v_shape.xy))));
    color = painted(color, v_coords.zw, v_local, v_shape.w, mark);

    // Ragged, inked edge between the map and the blank paper
    float known = fog.r + (broad.a - 0.5) * 0.22 + (fine.a - 0.5) * 0.12;
    if (known < 0.66) {
        vec3 blank = paper(v_world.xz, fine, broad) * mix(1.0, 0.70, smoothstep(0.12, 0.56, known));
        color = mix(blank, color, smoothstep(0.56, 0.66, known));
        // Tiles only guessed at can still be selected
        color = mix(color, mark.rgb, mark.a * smoothstep(0.62, 0.52, known));
    }
    gl_FragColor = vec4(aired(color), 1.0);
}
"""

        private const val FLAT_FRAGMENT = """
varying vec4 v_color;
void main() { gl_FragColor = vec4(v_color.rgb, 1.0); }
"""
        private const val COPY_FRAGMENT = """
uniform sampler2D u_texture;
varying vec2 v_texCoord;
void main() { gl_FragColor = vec4(texture2D(u_texture, v_texCoord).rgb, 1.0); }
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
        private const val BACKDROP_FRAGMENT = PAINT + """
uniform sampler2D u_detail;
uniform vec2 u_detailScale;
uniform sampler2D u_land;    // see LandPicture
uniform vec2 u_tilesSize;
uniform vec3 u_tilesOrigin;  // as for the ground
uniform vec2 u_around;       // least x of the world and its width, 0 if it does not wrap around
varying vec2 v_at;

// The middle of the tile of a column that is nearest to a place, and its row
vec3 tileIn(float column, vec2 at) {
    float first = u_tilesOrigin.y + mod(column + u_tilesOrigin.z, 2.0);
    float row = floor((-at.y / 0.8660254 - first) * 0.5 + 0.5);
    return vec3(u_tilesOrigin.x + 1.5 * column, -0.8660254 * (first + 2.0 * row), row);
}

void main() {
    vec2 at = v_at * u_detailScale;
    vec4 fine = fineDetail(at, u_detail);
    vec4 broad = broadDetail(at, u_detail);
    vec2 place = (v_at - u_fogRect.xy) * u_fogRect.zw;
    vec4 land = texture2D(u_land, place);
    vec2 fog = texture2D(u_fog, place).rg;
    vec3 color = paper(v_at, fine, broad);
    float known = fog.r + (broad.a - 0.5) * 0.22 + (fine.a - 0.5) * 0.12;
    if (known > 0.56) {
        vec3 world = vec3(v_at.x, 0.0, v_at.y);
        vec3 ground = land.rgb * (0.90 + 0.24 * broad.a) * (0.94 + 0.12 * fine.r);
        ground = toned(lit(ground, vec3(0.0, 1.0, 0.0), clouds(world), 1.0, 0.0, u_toEye));
        vec3 shown = remembered(mix(land.rgb * (0.94 + 0.12 * broad.a), ground, smoothstep(0.42, 0.58, land.a + (broad.a - 0.5) * 0.12)), fog.g);
        // Which tile this is: the nearest of two columns
        vec2 inside = v_at;
        if (u_around.y > 0.0) inside.x = u_around.x + mod(inside.x - u_around.x, u_around.y);
        float column = floor((inside.x - u_tilesOrigin.x) / 1.5);
        vec3 left = tileIn(column, inside);
        vec3 right = tileIn(column + 1.0, inside);
        bool isLeft = distance(left.xy, inside) < distance(right.xy, inside);
        vec3 tile = isLeft ? left : right;
        vec2 local = inside - tile.xy;
        vec2 folded = abs(local);
        float edge = max(folded.y, dot(folded, vec2(0.8660254, 0.5))) / 0.8660254;
        if (!isLeft) column += 1.0;
        if (u_around.y > 0.0) column = mod(column, floor(u_around.y / 1.5 + 0.5));
        vec4 mark;
        shown = painted(shown, (vec2(column, tile.z) + 0.5) / u_tilesSize, local, edge, mark);
        color = mix(color * 0.70, shown, smoothstep(0.56, 0.66, known));
    }
    gl_FragColor = vec4(aired(color), 1.0);
}
"""

        private const val PARTING = """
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

"""

        /** Pictures of trees, see PropBuilder.picture */
        private const val SHEET = """
attribute vec2 a_sheet;      // 0 if it is none; else how far along the sheet the corner is from the foot of the tree
uniform vec3 u_sheetRight;
uniform vec3 u_sheetUp;
// Pictures are 128 pixels wide and high, 8 in a row, 4 rows. z: snow, 0 to 1
vec3 inPicture(vec3 packed_) {
    vec3 whole = floor(packed_ * 255.0 + 0.5);
    float snow = floor(whole.z / 32.0);
    float index = whole.z - snow * 32.0;
    float row = floor(index / 8.0);
    return vec3((index - row * 8.0) / 8.0 + whole.x / 1024.0, (row * 128.0 + whole.y) / 512.0, snow / 3.0);
}
vec3 spread(vec3 at) {
    if (a_sheet.x < 0.5) return at;
    vec2 away = (a_sheet / 32512.0 - 0.5) * 3.0;
    return at + u_sheetRight * away.x + u_sheetUp * away.y;
}
"""
        /**
         *  Light on scenery, worked out at its vertices: it has no gloss, its faces are small, and shadows of clouds are several tiles wide. The same as `lit`.
         *  Only with a shadow map each pixel has to ask how much of the sun reaches it.
         */
        private const val VERTEX_LIGHT = """
uniform vec2 u_clouds;
float cloudsAt(vec3 world, float inView) {
#ifdef ECONOMY
    return 1.0;
#else
    float x = world.x * u_clouds.x + u_clouds.y;
    float z = world.z * 0.43;
    float cover = sin(x + 1.4 * sin(z * 1.3)) * 0.6 + sin(z + 1.1 * sin(x * 2.0) + 1.0) * 0.5;
    return 1.0 - 0.40 * smoothstep(0.18, 0.72, cover) * inView;
#endif
}
vec3 sunOn(vec3 normal) { return vec3(3.02, 2.48, 1.74) * max(dot(normal, SUN), 0.0); }
vec3 skyOn(vec3 normal) {
    return mix(vec3(0.30, 0.27, 0.24), vec3(0.50, 0.66, 0.94), normal.y * 0.5 + 0.5) + vec3(0.24, 0.22, 0.20) * max(dot(normal, vec3(0.20, 0.30, 0.93)), 0.0);
}
"""
        private const val PROP_VERTEX = GUST + SHEET + VERTEX_LIGHT + """
attribute vec3 a_position;
attribute vec4 a_normal;     // of pictures of trees: place in the picture, which one + 32 * snow; w: see below
attribute vec4 a_color;      // a: 64 * its pattern (see Paint) + how much it bends in the wind, 0 to 63
uniform mat4 u_projView;
uniform float u_offsetX;
uniform float u_time;
uniform sampler2D u_tiles;
uniform vec2 u_tilesSize;
uniform vec3 u_tilesOrigin;
uniform float u_meadow;      // 1 near, 0 from high above
varying vec3 v_color;
varying vec2 v_fog;
varying vec2 v_grain;
varying vec3 v_is;           // how much more of a pattern stone and leaves have; of a picture whether it has fruit, its snow, and 1
varying vec3 v_light;        // with a shadow map that of the sky only
varying vec3 v_fruit;
#ifdef SHADOW_MAP
varying vec3 v_sun;
varying vec3 v_world;
#endif

$PARTING
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    vec3 at = spread(a_position);
    // a_normal.w: height above the ground of what can make way, 0 for everything else
    if (a_normal.w > 0.0) at.y -= (a_normal.w * 1.275 + 0.15) * parting();
    float looks = floor(a_color.a * 255.0 + 0.5);
    float kind = floor(looks / 64.0);
    float sway = (looks - kind * 64.0) / 63.0;
    v_is = vec3(kind == 1.0 || kind == 2.0 ? 1.13 : 0.0, 0.0, 0.0);
    vec3 normal;
    vec3 world;
    v_fruit = vec3(0.0);
    if (kind == 3.0) {
        vec3 place = inPicture(a_normal.xyz);
        v_grain = place.xy;
        v_is = vec3(0.0, place.z * 1.5, 1.0);
        // The last two have flowers and fruit in one of four colours instead of snow, see PropBuilder
        float picture = mod(floor(a_normal.z * 255.0 + 0.5), 32.0);
        // Single tufts of grass and flowers would be specks from high above: they grow while the player comes nearer
        if (picture > 27.5 && picture < 30.5) at = mix(a_position, at, u_meadow);
        if (picture > 29.5) {
            v_is.xy = vec2(1.0, 0.0);
            v_fruit = place.z < 0.17 ? vec3(0.95, 0.93, 0.88) : place.z < 0.5 ? vec3(0.92, 0.72, 0.20) : place.z < 0.84 ? vec3(0.80, 0.22, 0.14) : vec3(0.27, 0.14, 0.31);
        }
        // The sheet looks at the player, but stands for something round, and has its light and shade in it
        normal = vec3(-0.300, 0.800, 0.520);
        // Nor does it shade itself: the shadow of others falls on its sunny side
        world = at + SUN * 0.22;
    } else {
        // Laid over things as the player sees them, so that nothing is drawn out along steep sides. What stands farther back gets another part of it.
        float back = a_position.y * 0.766 + a_position.z * 0.643;
        v_grain = vec2(a_position.x + back * 0.37, a_position.z * 0.766 - a_position.y * 0.643 + back * 0.21) * vec2(0.5, 1.0) * (kind == 0.0 ? 1.6 : 2.1);
        normal = normalize(a_normal.xyz * 2.0 - 1.0);
        world = at;
    }
    v_light = skyOn(normal);
#ifdef SHADOW_MAP
    v_sun = sunOn(normal);
    v_world = world;
#else
    v_light += sunOn(normal) * cloudsAt(world, smoothstep(0.30, 0.70, v_fog.g));
#endif
    at.y *= risen(v_fog.r) * u_rise;
#ifdef ECONOMY
    float blown = 0.3;
#else
    float blown = gust(a_position.xz);
#endif
    // Bent by the gust, and trembling in it
    at.x += (sin(u_time * 1.7 + a_position.x * 1.3 + a_position.z * 2.1) * (0.014 + 0.022 * blown) + 0.050 * blown) * sway * smoothstep(0.30, 0.70, v_fog.g);
    v_color = a_color.rgb;
    gl_Position = u_projView * vec4(at.x + u_offsetX, at.yz, 1.0);
}
"""
        private const val PROP_FRAGMENT = """
uniform sampler2D u_trees;   // r: light, g: cover, b: 0 wood, 0.4 to 1 leaves, more where they look up; a: stone, all over it
varying vec3 v_color;
varying vec2 v_fog;
varying vec2 v_grain;
varying vec3 v_is;
varying vec3 v_light;
varying vec3 v_fruit;
#ifdef SHADOW_MAP
varying vec3 v_sun;
varying vec3 v_world;
#endif
void main() {
    // Nothing else may come before this: much of what is asked for here is sky between twigs
    vec4 look = texture2D(u_trees, v_grain);
    if (look.g < 0.42 * v_is.z || v_fog.r < 0.62) discard;
    vec3 color;
    if (v_is.z > 0.5) {
        // Bark, leaves, and snow on those that look up. Leaves in the light let some of it through, so they are yellower than those in the shade.
        color = mix(vec3(0.42, 0.33, 0.25), v_color * mix(vec3(0.90, 0.97, 1.00), vec3(1.10, 1.00, 0.80), look.r), smoothstep(0.10, 0.34, look.b));
        color = mix(color, vec3(0.80, 0.84, 0.90), v_is.y * smoothstep(0.52, 0.80, look.b));
        color = mix(color, v_fruit, v_is.x * smoothstep(0.08, 0.16, look.b) * smoothstep(0.36, 0.28, look.b)) * (0.13 + 2.12 * look.r);
    } else {
        // Weathering: without it, scenery looks like plastic
        color = v_color * (1.0 + (look.a - 0.41) * (0.42 + v_is.x));
    }
    vec3 light = v_light;
#ifdef SHADOW_MAP
    g_inView = smoothstep(0.30, 0.70, v_fog.g);
    light += v_sun * sunlitAt(v_world, vec3(-0.300, 0.800, 0.520));
#endif
    gl_FragColor = vec4(finished(color * color * light, v_fog), 1.0);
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
varying vec3 v_world;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_world = a_position;
    v_color = vec4(a_color.rgb, a_color.a * u_rise);
    vec4 at = vec4(a_position.x + u_offsetX, a_position.y * risen(v_fog.r), a_position.z, 1.0);
    gl_Position = u_projView * at;
    // Nudge towards the eye so the ground's coarser triangles do not poke through
    vec4 nearer = u_projView * (at + vec4(0.0, 0.10, 0.10, 0.0));
    gl_Position.z = nearer.z / nearer.w * gl_Position.w;
}
"""
        private const val DECAL_FRAGMENT = """
uniform float u_shading;     // 0 for arrows, which are not part of the world
varying vec4 v_color;
varying vec2 v_fog;
varying vec3 v_world;
void main() {
    vec3 up = vec3(0.0, 1.0, 0.0);
    float sunlit = mix(1.0, groundSunlitAt(v_world, up), u_shading);
    if (v_fog.r < 0.60) discard;
    gl_FragColor = vec4(finished(lit(v_color.rgb, up, sunlit, 1.0, 0.0, u_toEye), v_fog), v_color.a);
}
"""

        /** See [RangeRings] */
        private const val RANGE_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_line;       // across it, how many dashes from its beginning, on which side
uniform mat4 u_projView;
uniform float u_offsetX;
uniform float u_halfWidth;
uniform vec3 u_pixel;        // as for the ground
varying vec2 v_line;
varying float v_soft;        // a pixel, in half widths of the line
void main() {
    float rise = risen(texture2D(u_fog, fogCoord(a_position)).r);
    vec4 at = vec4(a_position.x + a_line.x * u_halfWidth + u_offsetX, a_position.y * rise, a_position.z + a_line.y * u_halfWidth, 1.0);
    v_line = a_line.zw;
    gl_Position = u_projView * at;
    // Across the screen it is seen foreshortened
    v_soft = 0.75 * u_pixel.x * gl_Position.w / (u_halfWidth * mix(u_pixel.y, 1.0, abs(a_line.x)));
    vec4 nearer = u_projView * (at + vec4(0.0, 0.22, 0.22, 0.0));
    gl_Position.z = nearer.z / nearer.w * gl_Position.w;
}
"""
        // Not dimmed where nobody is looking, as it is not part of the world
        private const val RANGE_FRAGMENT = """
uniform vec4 u_dash;         // its share of the way, half the line's width in dashes, how far they have marched
uniform vec3 u_paint;
uniform vec3 u_rim;
varying vec2 v_line;
varying float v_soft;
void main() {
    // Distance to a rod with round ends, 0 along its middle and 1 at its edge
    float along = abs(fract(v_line.x - u_dash.z) - 0.5) - u_dash.x * 0.5 + u_dash.y;
    float away = length(vec2(max(along, 0.0) / u_dash.y, v_line.y));
    float soft = v_soft;
    vec3 color = mix(u_paint, u_rim, smoothstep(0.42 - soft, 0.42 + soft, away));
    color = mix(color, vec3(0.07, 0.05, 0.06), smoothstep(0.66 - soft, 0.66 + soft, away));
    gl_FragColor = vec4(color, 0.96 * smoothstep(1.0, 1.0 - 2.0 * soft, away));
}
"""

        /** See [Outlines]. A line is widened on the screen, to both sides of where it goes, with mitred corners; a dot is a square facing the viewer. */
        private const val OUTLINE_VERTEX = """
attribute vec3 a_position;
attribute vec3 a_before;
attribute vec3 a_after;
attribute vec4 a_core;
attribute vec4 a_glow;
attribute vec4 a_shape;      // half the line's width and reach of the glow in points; how far along it and which side, or a dot's corner
attribute vec2 a_fx;         // shimmer, pulse
uniform mat4 u_projView;
uniform float u_offsetX;
uniform vec3 u_toEye;
uniform vec2 u_halfView;     // half the size of the view in pixels
uniform float u_points;      // pixels per point
uniform float u_reach;       // of the glow: less from afar, or it would fill a small tile
varying vec2 v_offset;       // from the middle of the line or dot, in pixels
varying vec4 v_core;
varying vec4 v_glow;
varying vec4 v_shape;        // half width and reach in pixels, how far along, strength of the glint
varying float v_pulse;

vec4 placed(vec3 world) {
    float rise = risen(texture2D(u_fog, fogCoord(world)).r);
    return u_projView * vec4(world.x + u_offsetX, world.y * rise, world.z, 1.0);
}
vec2 onScreen(vec4 clip) { return clip.xy / clip.w * u_halfView; }

void main() {
    vec4 here = placed(a_position);
    bool isDot = a_shape.x < 0.0;
    float half_ = abs(a_shape.x) * u_points;
    float reach = a_shape.y * u_points * u_reach;
    float outer = max(reach, half_ + 1.3 * u_points) + 1.0;
    vec2 offset;
    if (isDot) {
        offset = vec2(a_shape.w, a_shape.z) * outer;
        v_offset = offset;
    } else {
        vec2 at = onScreen(here);
        vec2 into = at - onScreen(placed(a_before));
        vec2 out_ = onScreen(placed(a_after)) - at;
        // The ends of an open line have only one way
        into = dot(into, into) > 0.0001 ? normalize(into) : vec2(0.0);
        out_ = dot(out_, out_) > 0.0001 ? normalize(out_) : into;
        if (dot(into, into) == 0.0) into = out_;
        vec2 first = vec2(-into.y, into.x);
        vec2 second = vec2(-out_.y, out_.x);
        vec2 mitre = normalize(first + second + vec2(0.0, 0.0001));
        offset = mitre * a_shape.w * outer / max(dot(mitre, second), 0.5);
        v_offset = vec2(a_shape.w * outer, 0.0);
    }
    v_core = a_core;
    v_glow = a_glow;
    v_shape = vec4(half_, reach, a_shape.z, a_fx.x);
    v_pulse = a_fx.y;
    gl_Position = here + vec4(offset / u_halfView * here.w, 0.0, 0.0);
    // Tested a little nearer than it is, or the ground would swallow one side of it on every slope
    float rise = risen(texture2D(u_fog, fogCoord(a_position)).r);
    vec4 nearer = u_projView * vec4(vec3(a_position.x + u_offsetX, a_position.y * rise, a_position.z) + u_toEye * 0.16, 1.0);
    gl_Position.z = nearer.z / nearer.w * here.w;
}
"""
        // Not dimmed where nobody is looking, as it is not part of the world
        private const val OUTLINE_FRAGMENT = """
uniform float u_time;
uniform float u_live;        // 1 while the map moves by itself
uniform float u_points;
uniform float u_alpha;       // less than 1 for what something stands in front of
varying vec2 v_offset;
varying vec4 v_core;
varying vec4 v_glow;
varying vec4 v_shape;
varying float v_pulse;
void main() {
    float away = length(v_offset);
    float half_ = v_shape.x;
    float core = clamp(half_ - away + 0.5, 0.0, 1.0) * v_core.a;
    // A keyline of shade around the line, so that it reads on snow and sand
    float keyline = clamp(half_ + 0.9 * u_points - away + 0.5, 0.0, 1.0) * 0.5 * v_core.a;
    float fade = clamp(1.0 - (away - half_) / max(v_shape.y - half_, 0.001), 0.0, 1.0);
    float glow = fade * fade * v_glow.a * (1.0 + v_pulse * u_live * 0.45 * sin(u_time * 2.6));
    vec3 ink = v_core.rgb;
#ifndef ECONOMY
    // A glint going round
    if (v_shape.w > 0.0) {
        float behind = fract(v_shape.z - u_time * 0.22);
        float off = min(behind, 1.0 - behind);
        float glint = exp(-off * off * 130.0) * v_shape.w * u_live;
        ink = mix(ink, vec3(1.0), glint);
        glow = min(1.0, glow * (1.0 + glint * 1.4) + glint * fade * fade * 0.35);
    }
#endif
    // The line over its keyline over its glow, colours multiplied by their cover
    vec3 color = v_glow.rgb * glow;
    float cover = glow;
    color = color * (1.0 - keyline) + vec3(0.03, 0.04, 0.07) * keyline;
    cover = cover * (1.0 - keyline) + keyline;
    color = color * (1.0 - core) + ink * core;
    cover = cover * (1.0 - core) + core;
    // What is hidden shows as the line alone
    if (u_alpha < 1.0) {
        color = ink * core;
        cover = core;
    }
    if (cover < 0.004) discard;
    gl_FragColor = vec4(color / cover, cover * u_alpha);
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
uniform float u_size;        // of what faces the camera, not of what lies flat
varying vec2 v_texCoord;
varying vec4 v_color;
varying vec2 v_fog;
void main() {
    v_fog = texture2D(u_fog, fogCoord(a_position)).rg;
    v_texCoord = a_texCoord0;
    v_color = a_color;
    vec3 at = a_position + u_up * a_offset.y * u_size;
    at.x += a_offset.x * u_size + u_offsetX;
    gl_Position = u_projView * vec4(at, 1.0);
    // Signs for the player are as clear over land not in view, and over blank paper
    float isSign = step(${BillboardBatch.SIGN}, a_offset.z);
    v_fog = max(v_fog, isSign);
    vec4 nearer = u_projView * vec4(at + u_toEye * (a_offset.z - ${BillboardBatch.SIGN} * isSign), 1.0);
    // The near plane lies close above the ground, and smoke towers through it: that is drawn over all else, not cut off
    float depth = nearer.w > 0.1 ? max(nearer.z / nearer.w, -0.999) : -0.999;
    gl_Position.z = depth * gl_Position.w;
}
"""
        private const val BILLBOARD_FRAGMENT = """
uniform sampler2D u_texture;
uniform float u_alpha;
varying vec2 v_texCoord;
varying vec4 v_color;
varying vec2 v_fog;
void main() {
    vec4 color = texture2D(u_texture, v_texCoord) * v_color;
    color.a *= u_alpha;
    if (color.a < 0.05 || v_fog.r < 0.60) discard;
    gl_FragColor = vec4(remembered(color.rgb, v_fog.g), color.a);
}
"""

        /** The people of a group are drawn from one mesh, in which some triangles belong to some of them only */
        private const val OUTFIT = """
uniform float u_outfit;      // 1, 2 or 4
float materialOf(float packed_) { return mod(floor(packed_ * 255.0 + 0.5), 8.0); }
bool isWorn(float packed_) {
    float mask = floor((packed_ * 255.0 + 0.5) / 8.0);
    return mask < 0.5 || mod(floor(mask / u_outfit + 0.01), 2.0) > 0.5;
}
"""
        /**
         *  Where flags point: with the wind across the picture, mostly, so that they can be read whichever way a ship lies. The same in Crowd.turnFlags.
         *  flagMove: from where a point is in the model. back: the ship's, as long as a tile is in it. at: how far along and down the flag. size: its length.
         */
        private const val WIND = """
uniform float u_flagSize;    // larger from afar
vec3 windOf(vec3 back) { return normalize(vec3(back.x + 0.3, back.y, back.z * 0.3)); }
vec3 flagMove(vec3 back, vec2 at, float size) {
    float scale = length(back);
    vec3 move = (windOf(back / scale) * scale * u_flagSize - back) * size * at.x;
    move.y += (u_flagSize - 1.0) * ${FlagTexture.SHAPE} * size * scale * (0.5 - at.y);
    return move;
}
"""
        private const val FLAGS = """
uniform float u_time;
// Cloth in the wind, held at the pole. at: how far from there, how far down. size: its length, below 0 behind
float waveOf(vec2 at, float size, float phase) { return sign(size) * abs(size) * 0.11 * at.x * sin(at.x * 7.0 + at.y * 1.3 - u_time * 5.0 + phase); }
float foldOf(vec2 at, float size, float phase) { return 1.0 - sign(size) * 0.20 * min(at.x * 3.0, 1.0) * cos(at.x * 7.0 + at.y * 1.3 - u_time * 5.0 + phase); }
"""
        /** What units modelled in Blender have on top, see tools/models3d/studio */
        private const val PICTURED = """
uniform float u_pictured;
uniform sampler2D u_picture; // its colours
uniform sampler2D u_relief;  // red, green: normals against the surface, blue: hollows, alpha: how rough
#ifdef MATERIAL
${MaterialShader.BUMPED}#endif
vec3 embossed(vec3 normal, vec2 bump) {
#ifdef MATERIAL
    return bumped(normal, v_world, v_surface.xy, bump);
#else
    return normal;
#endif
}
"""

        private const val MODEL_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_normal;      // w: what it is made of, see UnitMaterials
attribute vec4 a_color;       // a: 1 plain, 0.5 first nation colour, 0 second nation colour
attribute vec4 a_boneWeight0; // two bones, and the material + 8 * outfits, all / 255; z: weight of the first bone. See PackedModel.
attribute vec2 a_texCoord0;   // / 128
uniform mat4 u_projView;
uniform mat4 u_world;
uniform mat4 u_bones[$MAX_BONES];
uniform vec3 u_nation1;
uniform vec3 u_nation2;
uniform vec3 u_skin;         // what sets this person apart, see Individual
uniform vec3 u_hair;
uniform float u_pictured;     // above 0: modelled and baked in Blender, and how much is seen of its pictures. See UnitModel.draw
uniform vec2 u_cloth;         // depth of the dye, how much of it has faded: 0 to 1
uniform vec4 u_flag;         // see FlagTexture
${OUTFIT}${FLAGS}${WIND}${UnitMaterials.VERTEX}varying vec3 v_color;
varying vec3 v_normal;
varying vec3 v_world;

// Dyed wool and paint are never as pure as a colour on a screen
vec3 dyed(vec3 color) {
    float light = dot(color, vec3(0.30, 0.59, 0.11));
    return mix(color * 0.80, vec3(0.92, 0.86, 0.74) * (light * 0.72 + 0.10), 0.46 + 0.24 * u_cloth.y) + 0.03;
}
varying vec3 v_surface;       // texture coordinates; material: 0 cloth, 1 skin, 2 leather and wood, 3 metal, 4 fur, 5 paint of ships, 6 flags
void main() {
    float material = materialOf(a_boneWeight0.w);
    bool isFlag = material > 5.5;
    vec3 onFlag = a_color.rgb * 1.0119; // up to 252 of 255
    float size = onFlag.z * 2.0 - 1.0;
    int first = int(a_boneWeight0.x * 255.0 + 0.5);
    int second = int(a_boneWeight0.y * 255.0 + 0.5);
    vec3 at = mix((u_bones[second] * vec4(a_position, 1.0)).xyz, (u_bones[first] * vec4(a_position, 1.0)).xyz, a_boneWeight0.z);
    vec3 turned = mix((u_bones[second] * vec4(a_normal.xyz, 0.0)).xyz, (u_bones[first] * vec4(a_normal.xyz, 0.0)).xyz, a_boneWeight0.z);
    vec3 normal = normalize((u_world * vec4(turned, 0.0)).xyz);
    vec3 nation = a_color.a > 0.25 ? u_nation1 : u_nation2;
    vec3 own = mix(a_color.rgb, vec3(1.0), u_pictured);
    // Ships are painted, not dyed: their colours are those of their flag
    bool isPainted = material > 4.5 || material < 0.5 && floor(a_normal.w * 127.0 + 0.5) == ${UnitMaterials.CANVAS_CODE};
    v_color = a_color.a > 0.75 ? own : own * (isPainted ? nation * 0.94 + 0.02 : dyed(nation));
    v_color *= material < 0.5 ? vec3(u_cloth.x) : material < 1.5 ? u_skin : material > 3.5 && material < 4.5 ? u_hair : vec3(1.0);
    v_normal = normal;
#ifdef MATERIAL
    v_matter = matterOf(material, floor(a_normal.w * 127.0 + 0.5));
#endif
    v_surface = vec3(isFlag ? u_flag.xy + onFlag.xy * u_flag.zw : a_texCoord0 * (u_pictured > 0.0 ? ${PackedModel.UV_SCALE} : 128.0), material);
    if (isFlag) v_color = vec3(foldOf(onFlag.xy, size, u_world[3].x));
    vec4 placed = u_world * vec4(at, 1.0);
    if (isFlag) {
        vec3 back = -(u_world * vec4(u_bones[first][2].xyz, 0.0)).xyz;
        float scale = length(back);
        vec3 wind = windOf(back / scale);
        v_normal = vec3(-wind.z, 0.0, wind.x) * sign(size);
        placed.xyz += flagMove(back, onFlag.xy, abs(size)) + v_normal * scale * waveOf(onFlag.xy, size, u_world[3].x);
    }
    v_world = placed.xyz;
    gl_Position = isWorn(a_boneWeight0.w) ? u_projView * placed : vec4(2.0, 2.0, 2.0, 1.0);
}
"""
        private const val CROWD_VERTEX = """
attribute vec3 a_position;
attribute vec3 a_normal;
attribute vec4 a_color;       // times Crowd.COLOR_SCALE; a: opacity, up to 254
attribute vec4 a_looks;       // material / 255, how much it is reddened, how much sun it gets
attribute vec2 a_texCoord0;
uniform mat4 u_projView;
varying vec3 v_color;
varying vec3 v_normal;
varying vec3 v_world;
varying vec3 v_state;
varying vec3 v_surface;
${FLAGS}${UnitMaterials.VERTEX}
void main() {
    float material = a_looks.x * 255.0;
    // FarShape.CANVAS: paint to all but the light
    bool isCanvas = material > 6.5;
    if (isCanvas) material = 5.0;
    bool isFlag = material > 5.5;
    vec3 onFlag = a_color.rgb * 1.0119;
    float size = onFlag.z * 2.0 - 1.0;
    vec3 place = isFlag ? a_position + a_normal * waveOf(onFlag.xy, size * 0.8, a_position.x - onFlag.x) : a_position;
    v_color = a_color.rgb * ${1 / Crowd.COLOR_SCALE};
    v_normal = a_normal;
#ifdef MATERIAL
    v_matter = matterOf(material, isCanvas ? ${UnitMaterials.CANVAS_CODE} : 0.0);
#endif
    v_world = place;
    v_state = vec3(a_looks.y, a_looks.z, min(a_color.a * 1.004, 1.0));
    v_surface = vec3(isFlag ? a_texCoord0 : a_texCoord0 * 128.0, material);
    if (isFlag) v_color = vec3(foldOf(onFlag.xy, size, a_position.x - onFlag.x));
    gl_Position = u_projView * vec4(place, 1.0);
}
"""
        private const val CROWD_DEPTH_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_color;
uniform mat4 u_projView;
varying float v_depth;
void main() {
    gl_Position = a_color.a < 0.7 ? vec4(2.0, 2.0, 2.0, 1.0) : u_projView * vec4(a_position, 1.0);
    v_depth = gl_Position.z * 0.5 + 0.5;
}
"""
        private const val MODEL_FRAGMENT = """
#ifdef CROWD
varying vec3 v_state;
#define u_tint vec4(0.95, 0.16, 0.10, v_state.x)
#define u_sunlit v_state.y
#define u_alpha v_state.z
#else
uniform vec4 u_tint;
uniform float u_alpha;
uniform float u_sunlit;      // 0 in the shadow of scenery, without a shadow map
#endif
varying vec3 v_color;
varying vec3 v_normal;
varying vec3 v_world;
vec4 finished(vec3 light) { return vec4(aired(mix(toned(light), u_tint.rgb, u_tint.a)), u_alpha); }
uniform sampler2D u_flags;
varying vec3 v_surface;
#ifdef ECONOMY
void main() {
    vec3 color = v_surface.z > 5.5 ? texture2D(u_flags, v_surface.xy, -1.0).rgb * v_color : v_color;
    gl_FragColor = finished(lit(color, normalize(v_normal), u_sunlit, 1.0, 0.06, u_toEye));
}
#else
#ifdef MATERIAL
${MaterialShader.LIGHT}${UnitMaterials.FUNCTIONS}#endif
uniform sampler2D u_surface; // pattern of each material: r cloth, g leather, b metal, a fur
#ifndef CROWD
${PICTURED}#endif
void main() {
    vec3 flag = texture2D(u_flags, v_surface.xy, -1.0).rgb;
    if (v_surface.z > 5.5) {
        gl_FragColor = finished(lit(flag * v_color, normalize(v_normal), u_sunlit, 1.0, 0.0, u_toEye));
        return;
    }
    vec4 patterns = texture2D(u_surface, v_surface.xy);
    // Towards the light: what is higher here than there is lit, the rest lies in its shade
    vec4 slopes = patterns - texture2D(u_surface, v_surface.xy + vec2(0.012, 0.009));
    // The same, magnified: stains, worn patches, uneven dye
    vec4 patches = texture2D(u_surface, v_surface.xy * 0.21 + 0.37);
    vec4 is = clamp(1.0 - abs(v_surface.z - vec4(0.0, 2.0, 3.0, 4.0)), 0.0, 1.0);
    float isSkin = clamp(1.0 - abs(v_surface.z - 1.0), 0.0, 1.0);
    float isPaint = clamp(1.0 - abs(v_surface.z - 5.0), 0.0, 1.0);
    float grain = dot(is, patterns) + isSkin * 0.5 - 0.5;
    float relief = dot(is, slopes * vec4(0.50, 1.00, 0.45, 0.80));
    vec3 normal = normalize(v_normal);
    float hollow = 1.0;
#ifdef MATERIAL
    float gloss = v_matter.x;
#endif
#ifndef CROWD
    vec3 picture = vec3(1.0);
    // The same way for a whole unit, so mipmaps are chosen as they should be, and all others read nothing
    if (u_pictured > 0.0) {
        picture = texture2D(u_picture, v_surface.xy, -0.5).rgb;
        vec4 carved = texture2D(u_relief, v_surface.xy, -0.5);
#ifdef MATERIAL
        gloss = mix(gloss, carved.w, u_pictured);
#endif
        // All patterns are in the picture already. Hollows are never quite black: light gets between hairs
        grain = 0.0;
        relief = 0.0;
        patches = vec4(0.5);
        // Coming in over the colours of the corners, which have the shade of hollows in them already
        hollow = mix(1.0, 0.22 + 0.78 * sqrt(carved.z), u_pictured);
        normal = embossed(normal, (carved.xy * 2.0 - 1.0) * u_pictured);
    }
#endif
#ifdef MATERIAL
    // Sailcloth lets the sun through: from behind it is as bright as what falls onto its other side
    float isCanvas = step(abs(v_matter.x - ${UnitMaterials.CANVAS}), 0.01) * step(0.5, abs(v_surface.z - ${UnitMaterials.LEATHER}));
    // Light that comes through its folds evens them out
    normal = normalize(mix(normal, normalize(v_normal), 0.55 * isCanvas));
    // Edge-on to the sun it still glows, as light wanders about between its threads
    float through = isCanvas * max(-dot(normal, SUN), 0.24);
#else
    float isCanvas = 0.0;
    float through = 0.0;
#endif
#ifdef SHADOW_MAP
    // Shadows are cast by the simple mesh, from which a full sail strays further than a body does
    // (as it was cut: by the weave in its picture, sides would change from thread to thread)
    float aslant = dot(normalize(v_normal), SUN);
    vec3 litSide = isCanvas > 0.5 ? normalize(v_normal) * (aslant < 0.0 ? -3.5 : 3.5) : normal;
    float sunlit = sunlitAt(v_world, litSide);
    // Where the light runs along a sail, the simple mesh is now in front of it and now behind
    sunlit = mix(sunlit, max(sunlit, 1.0 - smoothstep(0.12, 0.45, abs(aslant))), isCanvas);
#else
    float sunlit = u_sunlit;
#endif
    float worn = dot(is, (patches - 0.5) * vec4(0.62, 0.80, 0.55, 0.60)) + isPaint * (patches.g - 0.5) * 0.22;
    vec3 base = v_color * max(1.0 + grain * dot(is, vec4(0.20, 0.50, 0.30, 0.65)) + worn + relief, 0.15);
    // Where cloth is worn thin, its colour goes first
    float grey = dot(base, vec3(0.30, 0.59, 0.11));
    base = mix(base, vec3(1.06, 1.00, 0.90) * grey, clamp(is.x * worn * 1.1, 0.0, 0.5) + is.y * 0.22);
    base *= 1.0 - 0.18 * is.y;
#ifndef CROWD
    base *= mix(vec3(1.0), picture, u_pictured);
#endif
    // Weathered: less pink than paint makes it
#ifdef MATERIAL
    float isPainted = isSkin * step(PAINTED_SKIN, v_matter.x);
#else
    float isPainted = 0.0;
#endif
    base *= mix(vec3(1.0), vec3(0.90, 0.83, 0.74), isSkin - isPainted);
#ifdef MATERIAL
${UnitMaterials.LIGHT}#else
    vec3 light = lit(base, normal, sunlit, hollow, dot(is, vec4(0.0, 0.26, 0.30, 0.05)) + isSkin * 0.16 + isPaint * 0.22, u_toEye);
#endif
    light += base * base * vec3(1.55, 1.15, 0.68) * (through * sunlit);
    // Light goes a little way into skin: soft and reddish where it turns away from the sun
    float toSun = dot(normal, SUN);
    light += (isSkin - 0.7 * isPainted) * base * base * vec3(0.95, 0.40, 0.24) * (clamp((toSun + 0.5) / 1.5, 0.0, 1.0) - max(toSun, 0.0)) * (0.35 + 0.65 * sunlit);
#ifndef MATERIAL
    // Metal mirrors a bright sky above dark ground, and the sun: a broad sheen and a glint in it
    float sky = dot(reflect(-u_toEye, normal), vec3(0.0, 1.0, 0.0)) + grain * 0.7 + relief;
    float facing = max(dot(normal, normalize(SUN + u_toEye)), 0.0);
    vec3 glint = vec3(1.0, 0.92, 0.76) * (1.6 * pow(facing, 12.0) + 9.0 * pow(facing, 70.0)) * sunlit;
    vec3 mirror = base * base * (mix(vec3(0.20, 0.17, 0.13), vec3(1.90, 2.05, 2.25), smoothstep(-0.30, 1.05, sky)) + glint);
    light = mix(light, mirror, is.z * 0.85);
#endif
    // Light from behind picks figures out from the ground
    float rim = 1.0 - clamp(dot(normal, u_toEye), 0.0, 1.0);
    light += (base * base * 0.8 + 0.05) * rim * rim * rim * (0.5 + 0.5 * normal.y);
    // Fibres on cloth and fur catch it all along the edge
    light += (is.x + is.w * 1.6) * (base * 0.10 + 0.012) * rim * rim;
    gl_FragColor = finished(light);
}
#endif
"""

        /** Blurs along edges, where neighbouring pixels differ a lot in brightness: jagged lines become smooth, everything else stays sharp. */
        private const val SMOOTHING_VERTEX = """
attribute vec3 a_position;  // corners of the viewport, -1 to 1
varying vec2 v_texCoord;
void main() {
    v_texCoord = a_position.xy * 0.5 + 0.5;
    gl_Position = vec4(a_position, 1.0);
}
"""
        private const val SMOOTHING_FRAGMENT = """
uniform sampler2D u_texture;
uniform vec2 u_pixel;
varying vec2 v_texCoord;
float brightness(vec3 color) { return dot(color, vec3(0.30, 0.59, 0.11)); }
void main() {
    vec3 here = texture2D(u_texture, v_texCoord).rgb;
    // Between pixels, so that each reading is the average of four
    float a = brightness(texture2D(u_texture, v_texCoord + vec2(-0.5, -0.5) * u_pixel).rgb);
    float b = brightness(texture2D(u_texture, v_texCoord + vec2(0.5, -0.5) * u_pixel).rgb);
    float c = brightness(texture2D(u_texture, v_texCoord + vec2(-0.5, 0.5) * u_pixel).rgb);
    float d = brightness(texture2D(u_texture, v_texCoord + vec2(0.5, 0.5) * u_pixel).rgb);
    float middle = brightness(here);
    float low = min(middle, min(min(a, b), min(c, d)));
    float high = max(middle, max(max(a, b), max(c, d)));
    float contrast = high - low;
    // No edge, so nothing would come of the rest. The texture has no mipmaps, or it could not be read after a branch.
    if (contrast <= 0.04) {
        gl_FragColor = vec4(here, 1.0);
        return;
    }
    // Across the slope of brightness, that is, along the edge
    vec2 along = vec2(c + d - a - b, a + c - b - d);
    float size = max(abs(along.x), abs(along.y));
    along = size > 0.0001 ? clamp(along / (min(abs(along.x), abs(along.y)) + 0.03), -3.0, 3.0) * u_pixel : vec2(0.0);
    vec3 near = 0.5 * (texture2D(u_texture, v_texCoord - along * 0.1667).rgb + texture2D(u_texture, v_texCoord + along * 0.1667).rgb);
    vec3 wide = 0.5 * near + 0.25 * (texture2D(u_texture, v_texCoord - along * 0.5).rgb + texture2D(u_texture, v_texCoord + along * 0.5).rgb);
    // Too far along, it picks up something that is not part of the edge
    float wideness = brightness(wide);
    vec3 smooth_ = wideness < low || wideness > high ? near : wide;
    gl_FragColor = vec4(mix(here, smooth_, smoothstep(0.04, 0.12, contrast)), 1.0);
}
"""

        private const val GROUND_DEPTH_VERTEX = """
attribute vec3 a_position;
uniform mat4 u_projView;
uniform float u_offsetX;
// A little below the real ground, or its rounded slopes would shade themselves
varying float v_depth;
void main() {
    gl_Position = u_projView * vec4(a_position.x + u_offsetX, max(a_position.y, 0.0) * risen(texture2D(u_fog, fogCoord(a_position)).r) - 0.05, a_position.z, 1.0);
    v_depth = gl_Position.z * 0.5 + 0.5;  // the sun's view has no perspective
}
"""
        private const val PROP_DEPTH_VERTEX = SHEET + """
attribute vec3 a_position;
attribute vec4 a_normal;
uniform mat4 u_projView;
uniform float u_offsetX;
uniform sampler2D u_tiles;
uniform vec2 u_tilesSize;
uniform vec3 u_tilesOrigin;
$PARTING
varying float v_depth;
varying vec3 v_look;
void main() {
    vec3 at = spread(a_position);
    v_look = vec3(inPicture(a_normal.xyz).xy, a_sheet.x < 0.5 ? 0.0 : 1.0);
    if (a_normal.w > 0.0) at.y -= (a_normal.w * 1.275 + 0.15) * parting();
    float explored = texture2D(u_fog, fogCoord(a_position)).r;
    at.y = at.y * risen(explored) * u_rise - (explored < 0.62 ? 5.0 : 0.0);
    gl_Position = u_projView * vec4(at.x + u_offsetX, at.yz, 1.0);
    v_depth = gl_Position.z * 0.5 + 0.5;
}
"""
        private const val MODEL_DEPTH_VERTEX = """
attribute vec3 a_position;
attribute vec4 a_color;
attribute vec4 a_boneWeight0;
uniform mat4 u_projView;
uniform mat4 u_world;
uniform mat4 u_bones[$MAX_BONES];
${OUTFIT}${WIND}varying float v_depth;
void main() {
    int bone = int(a_boneWeight0.x * 255.0 + 0.5);
    int second = int(a_boneWeight0.y * 255.0 + 0.5);
    // Between both bones as it is drawn, or sails and sleeves would lie in the shade of where they are not
    vec4 placed = u_world * mix(u_bones[second] * vec4(a_position, 1.0), u_bones[bone] * vec4(a_position, 1.0), a_boneWeight0.z);
    if (materialOf(a_boneWeight0.w) > 5.5) {
        vec3 back = -(u_world * vec4(u_bones[bone][2].xyz, 0.0)).xyz;
        placed.xyz += flagMove(back, a_color.rg * 1.0119, abs(a_color.b * 2.0238 - 1.0));
    }
    gl_Position = !isWorn(a_boneWeight0.w) ? vec4(2.0, 2.0, 2.0, 1.0) : u_projView * placed;
    v_depth = gl_Position.z * 0.5 + 0.5;
}
"""
        /** The shadow of a tree has gaps where there are no leaves */
        private const val PROP_DEPTH_FRAGMENT = """
varying float v_depth;
varying vec3 v_look;
uniform sampler2D u_trees;
void main() {
    if (texture2D(u_trees, v_look.xy).g < 0.42 * v_look.z) discard;
    vec3 parts = fract(v_depth * vec3(1.0, 255.0, 65025.0));
    gl_FragColor = vec4(parts - parts.yzz * vec3(1.0 / 255.0, 1.0 / 255.0, 0.0), 1.0);
}
"""
        private const val DEPTH_FRAGMENT = """
varying float v_depth;  // gl_FragCoord is only mediump in GLSL ES 1.00
void main() {
    vec3 parts = fract(v_depth * vec3(1.0, 255.0, 65025.0));
    gl_FragColor = vec4(parts - parts.yzz * vec3(1.0 / 255.0, 1.0 / 255.0, 0.0), 1.0);
}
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
