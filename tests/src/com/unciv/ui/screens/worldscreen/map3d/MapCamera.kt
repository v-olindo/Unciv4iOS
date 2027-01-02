package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.unciv.UncivGame
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.ui.components.tilegroups.citybutton.CityButton
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.mainmenuscreen.MainMenuScreen
import com.unciv.ui.screens.savescreens.QuickSave
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.view.TileView
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import kotlin.system.exitProcess

/**
 *  Not a test: runs the real game and photographs places of the 3D map, always from the same spot and at the same zoom. See `scripts/map3d-camera.sh`.
 *
 *  Reads its orders from a file, one per line, places as in [ShowcaseMaker]:
 *
 *      quality Full
 *      materials off                 (buildings as before there were PBR materials, or on)
 *      bare                          (from now on without the panels around the map, and without the greetings a `player` is met with)
 *      scenery                       (bare, and without names, flags and borders either: a picture of the land)
 *      reveal                        (the whole map, without fog: for saved games)
 *      memory 0 -1 1.0               (what the meshes take there)
 *      shot out.png 0 -1 1.0         (file, column, row, zoom)
 *      tap out.png 2 0               (taps that tile as well, without moving the view: a destination for the chosen unit, or the next one in a city)
 *      roll out.gif 6 600 200 500 300 460
 *                                    (as film, but of the view as it is, with what is chosen)
 *      cost unit                     (of the view as it is: draw calls, triangles, and the bytes a frame allocates on the render thread)
 *      shot out.png 0 -1 1.0 marked  (with the outline of that tile)
 *      select out.png 0 -1 1.0       (as if that tile had been tapped: the unit or city there is chosen, with its ranges and targets)
 *      turns 3 2 4                   (left for what is being built there, 0: finished)
 *      pillage 3 2                   (now, so that it still burns)
 *      work 3 2                      (the unit there finishes what it builds; then the time of the frames)
 *      again out.png                 (the same view a moment later: shows what moves)
 *      time 0 -1 1.0                 (prints what drawing this view costs: median over some batches of frames)
 *      time 0 -1 1.0 shadows         (the same while the shadow map is drawn anew for every frame)
 *      film out.gif 6 600 200 500 300 460 0 -1 3.0
 *                                    (seconds, the part of the window to keep as x y width height, width of the GIF, column, row, zoom; needs ffmpeg and "ambient". One more number: out to that zoom and back meanwhile.
 *                                    `pan`: the map moves on to the right at an even speed. `orbit`: the camera goes around the tile, as when a city is founded or taken. `turn`: all the way around it)
 *      fly out.gif 6 600 200 500 300 460 3.0 0,-1 1,-1 2,0
 *                                    (like film, along these tiles at an even speed)
 *      march out.gif 4 600 200 500 300 460 0 -1 3.0 -1,-1>0,-1>1,-1 2,0>3,0
 *                                    (like film, at 25 frames a second, while whoever is on the first tile of each path goes along it: the military unit, or else the civilian or the aircraft)
 *                                    (what follows +0.6 is sent off 0.6 seconds later)
 *                                    (0,1!1,1 is an order of the player's to the unit on the first tile: to go to the second one, or to attack whoever is there)
 *                                    (with JAVA_TOOL_OPTIONS=-Dunciv.recordStep=0.02 a second film, out-slow.gif, at half the speed)
 *      moment out.png 0 -1           (the card that tells of finding the natural wonder there, with the camera where it comes to rest)
 *      lens 2.5 0 0.1                (from now on the middle of the picture, or a place that far across and up from there, that many times as large)
 *      marching 0 -1 1.0 -1,-1>0,-1  (prints what the frames cost and allocate while they go)
 *      taps 0 -1 1.0                 (touches the map all over, and every city's name, with real touch events, and prints whether the right tile is selected)
 *      ambient 15                    (frames per second for what moves by itself; 0 at the start)
 */
object MapCamera {
    @JvmStatic
    fun main(args: Array<String>) {
        Thread {
            try {
                obey(File(args[0]).readLines().map { it.trim() }.filter { it.isNotEmpty() && it[0] != '#' })
            } catch (ex: Throwable) {
                ex.printStackTrace()
            }
            exitProcess(0)
        }.apply { isDaemon = true }.start()
        System.setProperty("unciv.recordOrder", recordOrder.path)
        // The launcher belongs to another module and is internal there
        Class.forName("com.unciv.app.desktop.DesktopLauncher").getMethod("main", Array<String>::class.java).invoke(null, arrayOf<String>())
    }

    private var isBare = false
    /** See Recorder in the desktop launcher */
    private val recordOrder = File(System.getProperty("java.io.tmpdir"), "map-camera-${ProcessHandle.current().pid()}")

    private fun obey(orders: List<String>) {
        while (UncivGame.Companion.isCurrentInitialized().not() || UncivGame.Current.screen !is MainMenuScreen) Thread.sleep(200)
        onGlThread { QuickSave.autoLoadGame(UncivGame.Current.screen as MainMenuScreen) }
        while (runCatching { world() }.isFailure) Thread.sleep(200)
        Thread.sleep(1500)
        for (order in orders) {
            val words = order.split(Regex("\\s+"))
            when (words[0]) {
                "reveal" -> onGlThread { com.unciv.utils.DebugUtils.VISIBLE_MAP = true; world().shouldUpdate = true }
                // Only the map, with the names of cities
                "bare" -> onGlThread {
                    UncivGame.Current.settings.showResourcesAndImprovements = false
                    // Greetings of those a player meets on the first day
                    world().gameInfo.civilizations.forEach { it.popupAlerts.clear() }
                    while (true) (world().stage.actors.lastOrNull { it is Popup } as Popup? ?: break).close()
                    world().shouldUpdate = true
                    isBare = true
                }
                "scenery" -> onGlThread {
                    UncivGame.Current.settings.showResourcesAndImprovements = false
                    val overlay = view().javaClass.getDeclaredField("overlay").apply { isAccessible = true }.get(view())
                    (overlay as com.badlogic.gdx.scenes.scene2d.Actor).color.a = 0f
                    val scene = view().javaClass.getDeclaredField("scene").apply { isAccessible = true }.get(view())
                    scene.javaClass.methods.first { it.name.startsWith("setHidesBorders") }.invoke(scene, true)
                    world().shouldUpdate = true
                    isBare = true
                }
                // ground 0 -1 0 0 0.5 0 0.5: a place for something large on that tile, by its middle, radius and door, see Ground
                "ground" -> onGlThread {
                    val scene = view().javaClass.getDeclaredField("scene").apply { isAccessible = true }.get(view())
                    val decorator = scene.javaClass.getDeclaredField("decorator").apply { isAccessible = true }.get(scene)
                    val tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[1].toInt() && it.getRow() == words[2].toInt() }.zeroBasedIndex
                    val kind = Class.forName("com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Ground")
                    val ground = kind.constructors[0].newInstance(*words.subList(3, 8).map { it.toFloat() }.toTypedArray())
                    val before = decorator.javaClass.getMethod("getGroundOf").invoke(decorator) as (Int) -> Any?
                    val after = { at: Int -> if (at == tile) ground else before(at) }
                    decorator.javaClass.getMethod("setGroundOf", Function1::class.java).invoke(decorator, after)
                    world().shouldUpdate = true
                }
                "materials" -> onGlThread { UncivGame.Current.settings.map3dMaterials = words[1] == "on" }
                "quality" -> onGlThread { UncivGame.Current.settings.map3dQuality = Map3DQuality.valueOf(words[1]) }
                "shot" -> {
                    goTo(words[2].toInt(), words[3].toInt(), words[4].toFloat(), "marked" in words)
                    ProcessBuilder("import", "-window", "root", words[1]).inheritIO().start().waitFor()
                }
                "select" -> {
                    goTo(words[2].toInt(), words[3].toInt(), words[4].toFloat())
                    onGlThread {
                        val holder = world().mapHolder
                        val tile: Tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[2].toInt() && it.getRow() == words[3].toInt() }
                        holder.setCenterPosition(tile.position, immediately = true, selectUnit = true)
                        world().shouldUpdate = true
                    }
                    // Past the blinking and the ring closing in
                    for (i in 0 until 40) { onGlThread { Gdx.graphics.requestRendering() }; Thread.sleep(80) }
                    ProcessBuilder("import", "-window", "root", words[1]).inheritIO().start().waitFor()
                }
                "tap" -> {
                    onGlThread {
                        val tile: Tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[2].toInt() && it.getRow() == words[3].toInt() }
                        val holder = world().mapHolder
                        val tileView = holder.tileGroups.values.first { it.tileView.position() == tile.position }.tileView
                        holder.javaClass.methods.first { it.name.startsWith("onTileClicked") && it.parameterCount == 3 }.invoke(holder, tileView, false, null)
                    }
                    for (i in 0 until 40) { onGlThread { Gdx.graphics.requestRendering() }; Thread.sleep(80) }
                    ProcessBuilder("import", "-window", "root", words[1]).inheritIO().start().waitFor()
                }
                "roll" -> {
                    val raw = File(recordOrder.path + ".raw")
                    val order = File(recordOrder.path + ".new").apply { writeText("${words[2].toInt() * 25} 2 ${words.subList(3, 7).joinToString(" ")} $raw") }
                    order.renameTo(recordOrder)
                    while (recordOrder.exists()) { Gdx.graphics.requestRendering(); Thread.sleep(40) }
                    ProcessBuilder("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "${words[5]}x${words[6]}", "-r", "12.5", "-i", raw.path, "-vf",
                        "vflip,format=rgb24,scale=${words[7]}:-2:flags=lanczos,split[a][b];${colours(200)}", words[1]).inheritIO().start().waitFor()
                    raw.delete()
                }
                "cost" -> {
                    val threads = java.lang.management.ManagementFactory.getThreadMXBean() as com.sun.management.ThreadMXBean
                    var glThread = 0L
                    onGlThread { glThread = Thread.currentThread().id }
                    fun frames(count: Int) = repeat(count) { onGlThread { Gdx.graphics.requestRendering() } }
                    // Past what is made once, and into compiled code
                    frames(150)
                    val perFrame = List(5) {
                        val before = threads.getThreadAllocatedBytes(glThread)
                        frames(30)
                        (threads.getThreadAllocatedBytes(glThread) - before) / 30
                    }.sorted()[2]
                    println("TIME COST ${words[1]}: ${stats()}, $perFrame bytes per frame; ${details().substringBefore(" KB in ")}")
                }
                "ambient" -> onGlThread { UncivGame.Current.settings.map3dAmbientFps = words[1].toInt() }
                "turns" -> onGlThread {
                    val tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[1].toInt() && it.getRow() == words[2].toInt() }
                    val name = tile.improvementInProgress!!
                    tile.stopWorkingOnImprovement()
                    if (words[3] == "0") tile.setImprovement(name) else tile.queueImprovement(name, words[3].toInt())
                    world().shouldUpdate = true
                    Gdx.graphics.requestRendering()
                }
                "pillage" -> onGlThread {
                    world().gameInfo.tileMap.values.first { it.getColumn() == words[1].toInt() && it.getRow() == words[2].toInt() }.improvementIsPillaged = true
                    world().shouldUpdate = true
                    Gdx.graphics.requestRendering()
                }
                // Whoever is on a tile works there until it is done, as at the end of each turn. Then how long the frames take, the first three and the longest.
                "work" -> {
                    val tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[1].toInt() && it.getRow() == words[2].toInt() }
                    fun frames() = List(60) { val start = System.nanoTime(); onGlThread { Gdx.gl.glFinish(); Gdx.graphics.requestRendering() }; (System.nanoTime() - start) / 1000000 }
                    frames()
                    val before = frames()
                    onGlThread {
                        val worker = tile.civilianUnit!!
                        var turns = 0
                        while (tile.improvementInProgress != null && turns++ < 20) com.unciv.logic.map.mapunit.UnitTurnManager(worker).endTurn()
                        println("TIME done after $turns turns: ${tile.roadStatus}")
                        world().shouldUpdate = true
                        Gdx.graphics.requestRendering()
                    }
                    val after = frames()
                    println("TIME before: ${before.take(3)}, longest ${before.max()} ms, middle ${before.sorted()[30]}; after: ${after.take(12)}, longest ${after.max()} ms, middle ${after.sorted()[30]}")
                }
                "again" -> {
                    // A touch wakes the scenery up, and it needs a moment to move
                    for (i in 0 until 12) { onGlThread { Gdx.graphics.requestRendering() }; Thread.sleep(60) }
                    ProcessBuilder("import", "-window", "root", words[1]).inheritIO().start().waitFor()
                }
                "film" -> {
                    goTo(words[8].toInt(), words[9].toInt(), words[10].toFloat())
                    // The tile we went to blinks for two seconds and keeps its outline until the next update
                    for (i in 0 until 30) { onGlThread { Gdx.graphics.requestRendering() }; Thread.sleep(80) }
                    onGlThread { world().mapHolder.tileGroups.values.forEach { it.layerOverlay.hideHighlight() }; world().shouldUpdate = true }
                    val raw = File(recordOrder.path + ".raw")
                    // As scripts/ui-sim.sh does: 25 steps a second, every other one is kept
                    val order = File(recordOrder.path + ".new").apply { writeText("${words[2].toInt() * 25} 2 ${words.subList(3, 7).joinToString(" ")} $raw") }
                    order.renameTo(recordOrder)
                    // Out to the last zoom and back again
                    val furthest = words.getOrNull(11)?.toFloatOrNull()
                    if ("orbit" in words) onGlThread {
                        val tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[8].toInt() && it.getRow() == words[9].toInt() }.position.let { place -> world().mapHolder.tileGroups.values.first { it.tileView.position() == place }.tileView }
                        val start = view().javaClass.methods.first { it.name.startsWith("startCloseUp") && !it.name.contains("default") }
                        start.invoke(view(), tile, null, 0f, 0f)
                    }
                    // `turn`: all the way around at an even speed, from the usual height. The camera's own way around is bent to that.
                    if ("turn" in words) {
                        onGlThread {
                            val tile = world().gameInfo.tileMap.values.first { it.getColumn() == words[8].toInt() && it.getRow() == words[9].toInt() }.position.let { place -> world().mapHolder.tileGroups.values.first { it.tileView.position() == place }.tileView }
                            view().javaClass.methods.first { it.name.startsWith("startCloseUp") && !it.name.contains("default") }.invoke(view(), tile, null, 0f, 0f)
                        }
                        val closeUp = view().javaClass.getDeclaredField("closeUp").apply { isAccessible = true }.get(view())
                        fun set(name: String, value: Any) = closeUp.javaClass.getDeclaredField(name).apply { isAccessible = true }.set(closeUp, value)
                        var frame = 0
                        while (recordOrder.exists()) onGlThread {
                            set("amount", 1f); set("seconds", 0f)
                            set("direction", (2 * Math.PI * frame++ / (words[2].toInt() * 25)).toFloat())
                            Gdx.graphics.requestRendering()
                        }
                    }
                    if ("pan" in words) while (recordOrder.exists()) onGlThread {
                        world().mapHolder.scrollX += world().mapHolder.width * 0.012f
                        world().mapHolder.updateVisualScroll()
                        Gdx.graphics.requestRendering()
                    }
                    if (furthest == null) while (recordOrder.exists()) { Gdx.graphics.requestRendering(); Thread.sleep(200) }
                    else {
                        val frames = words[2].toInt() * 25
                        var frame = 0
                        while (recordOrder.exists()) onGlThread {
                            val share = kotlin.math.sin(Math.PI * (frame++ / frames.toDouble()).coerceIn(0.0, 1.0)).coerceAtMost(1.0)
                            world().mapHolder.zoom((words[10].toDouble() * Math.pow(furthest / words[10].toDouble(), share)).toFloat())
                            Gdx.graphics.requestRendering()
                        }
                    }
                    ProcessBuilder("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "${words[5]}x${words[6]}", "-r", "12.5", "-i", raw.path, "-vf",
                        "vflip,format=rgb24,scale=${words[7]}:-2:flags=lanczos,split[a][b];${colours(160)}", words[1]).inheritIO().start().waitFor()
                    raw.delete()
                }
                "fly" -> {
                    // Been there once, so that everything on the way is built
                    val stops = words.drop(9).map { place ->
                        place.split(",").let { goTo(it[0].toInt(), it[1].toInt(), words[8].toFloat()) }
                        world().mapHolder.let { floatArrayOf(it.scrollX, it.scrollY) }
                    }
                    fun lookAt(at: Double) = onGlThread {
                        // A curve through all of them
                        val i = at.toInt().coerceIn(0, stops.size - 2)
                        val t = (at - i).toFloat()
                        fun along(axis: Int): Float {
                            val (a, b, c, d) = List(4) { stops[(i - 1 + it).coerceIn(0, stops.size - 1)][axis] }
                            return b + 0.5f * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))
                        }
                        world().mapHolder.scrollX = along(0)
                        world().mapHolder.scrollY = along(1)
                        world().mapHolder.updateVisualScroll()
                        Gdx.graphics.requestRendering()
                    }
                    for (i in 0..30) { lookAt(0.0); Thread.sleep(40) }
                    val raw = File(recordOrder.path + ".raw")
                    val frames = words[2].toInt() * 25
                    File(recordOrder.path + ".new").apply { writeText("$frames 2 ${words.subList(3, 7).joinToString(" ")} $raw") }.renameTo(recordOrder)
                    var frame = 0
                    while (recordOrder.exists()) lookAt((frame++ / frames.toDouble()).coerceAtMost(0.9999) * (stops.size - 1))
                    ProcessBuilder("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "${words[5]}x${words[6]}", "-r", "12.5", "-i", raw.path, "-vf",
                        "vflip,format=rgb24,scale=${words[7]}:-2:flags=lanczos,split[a][b];${colours(160)}", words[1]).inheritIO().start().waitFor()
                    raw.delete()
                }
                "march" -> {
                    goTo(words[8].toInt(), words[9].toInt(), words[10].toFloat())
                    // The outline of the tile we went to stays for two seconds
                    for (i in 0 until 30) { onGlThread { Gdx.graphics.requestRendering() }; Thread.sleep(80) }
                    onGlThread { world().mapHolder.tileGroups.values.forEach { it.layerOverlay.hideHighlight() }; world().shouldUpdate = true }
                    val raw = File(recordOrder.path + ".raw")
                    val step = System.getProperty("unciv.recordStep")?.toFloat() ?: 0.04f
                    onGlThread {
                        File(recordOrder.path + ".new").apply { writeText("${(words[2].toFloat() / step).toInt()} 1 ${words.subList(3, 7).joinToString(" ")} $raw") }.renameTo(recordOrder)
                        words.drop(11).takeWhile { !it.startsWith("+") }.forEach(::sendAlong)
                    }
                    val later = words.drop(11).dropWhile { !it.startsWith("+") }
                    if (later.isNotEmpty()) {
                        val size = (later[0].drop(1).toFloat() / step).toLong() * words[5].toInt() * words[6].toInt() * 4
                        while (recordOrder.exists() && raw.length() < size) Thread.sleep(2)
                        onGlThread { later.drop(1).forEach(::sendAlong) }
                    }
                    while (recordOrder.exists()) { Gdx.graphics.requestRendering(); Thread.sleep(100) }
                    fun write(file: String, everySecond: Boolean) = ProcessBuilder("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "${words[5]}x${words[6]}", "-r", if (everySecond) "50" else "25", "-i", raw.path, "-vf",
                        "vflip,format=rgb24,${if (everySecond) "fps=25," else ""}scale=${words[7]}:-2:flags=lanczos,split[a][b];${colours(112)}", file).inheritIO().start().waitFor()
                    if (step < 0.03f) write(words[1].replace(".gif", "-slow.gif"), everySecond = false)
                    write(words[1], everySecond = step < 0.03f)
                    raw.delete()
                }
                "moment" -> {
                    goTo(words[2].toInt(), words[3].toInt(), 1f)
                    openMoment(words[2].toInt(), words[3].toInt())
                    val until = System.nanoTime() + 11_000_000_000L
                    while (System.nanoTime() < until) onGlThread { Gdx.graphics.requestRendering() }
                    do { for (i in 0 until 12) onGlThread { Gdx.graphics.requestRendering() } } while ("(0 to build)" !in stats())
                    println("TIME MOMENT ${words[1]}: ${stats()}, ${details()}")
                    ProcessBuilder("import", "-window", "root", words[1]).inheritIO().start().waitFor()
                    onGlThread { world().stage.actors.toList().forEach { (it as? Popup)?.close() } }
                }
                "lens" -> onGlThread {
                    com.unciv.utils.DebugUtils.MAP_LENS = words[1].toFloat()
                    com.unciv.utils.DebugUtils.MAP_LENS_X = words[2].toFloat()
                    com.unciv.utils.DebugUtils.MAP_LENS_Y = words[3].toFloat()
                }
                "marching" -> {
                    goTo(words[1].toInt(), words[2].toInt(), words[3].toFloat())
                    println("TIME MARCHING before, zoom ${words[3]}: ${measureMarch(emptyList())}")
                    println("TIME MARCHING zoom ${words[3]}, ${words.size - 4} units: ${measureMarch(words.drop(4))}")
                }
                "memory" -> {
                    goTo(words[1].toInt(), words[2].toInt(), words[3].toFloat())
                    println("TIME MEMORY zoom ${words[3]}: ${onGlThread { sceneMemory() }}")
                }
                // Out and back in: how long until all is as it should be, and how long a frame takes meanwhile
                "return" -> {
                    goTo(words[1].toInt(), words[2].toInt(), words[3].toFloat())
                    val before = onGlThread { sceneMemory() }
                    onGlThread { world().mapHolder.zoom(words[4].toFloat()); Gdx.graphics.requestRendering() }
                    val frames = ArrayList<Float>()
                    val builds = ArrayList<Float>()
                    var last = System.nanoTime()
                    var isDone: Boolean
                    do {
                        // All in one go, as each of these takes a frame
                        isDone = onGlThread {
                            Gdx.gl.glFinish()
                            val now = System.nanoTime()
                            frames.add((now - last) / 1e6f)
                            last = now
                            Gdx.graphics.requestRendering()
                            val stats = sceneStats()
                            builds.add((stats.javaClass.getMethod("getBuildNanos").invoke(stats) as Long) / 1e6f)
                            "(0 to build)" in stats.toString()
                        }
                    } while (!isDone || frames.size < 4)
                    val settled = measure()
                    println("TIME RETURN zoom ${words[3]} to ${words[4]}: ${frames.size} frames, ${frames.sum().toInt()} ms, longest ${frames.max()}, " +
                        "building: longest ${builds.max()}, total ${builds.sum().toInt()}; afterwards a frame takes $settled; before $before; after ${onGlThread { sceneMemory() }}")
                }
                "taps" -> {
                    goTo(words[1].toInt(), words[2].toInt(), words[3].toFloat())
                    checkTaps()
                }
                "time" -> {
                    goTo(words[1].toInt(), words[2].toInt(), words[3].toFloat())
                    println("TIME ${UncivGame.Current.settings.map3dQuality} zoom ${words.drop(3).joinToString(" ")}: ${measure("shadows" in words)} ms, ${stats()}, ${details()}")
                }
            }
        }
    }

    /**
     *  Where a finger lands on the map it has to select what is seen there, whatever lies over the map. The touches go through the stage like those of a
     *  player; asking the map itself what is at a place would miss anything that takes them on the way.
     */
    private fun checkTaps() {
        fun Any.call(name: String, vararg values: Any?): Any? = javaClass.methods.first { it.name.startsWith(name) && it.parameterCount == values.size }.invoke(this, *values)
        val stage = world().stage
        val holder = world().mapHolder
        var tapped = 0
        var covered = 0
        val wrong = ArrayList<String>()
        fun tap(aboutX: Float, aboutY: Float, what: String, expected: (Float, Float) -> String, describe: (TileView?) -> String) {
            onGlThread {
                // A whole pixel, as at the edge of a tile a part of one makes a difference
                val screen = stage.stageToScreenCoordinates(Vector2(aboutX, aboutY)).let { Vector2(it.x.toInt().toFloat(), it.y.toInt().toFloat()) }
                val (x, y) = stage.screenToStageCoordinates(screen.cpy()).let { it.x to it.y }
                val hit = stage.hit(x, y, true)
                // The count of aircraft on a banner lists them, like a button
                if (hit == null || !hit.isDescendantOf(holder) || generateSequence(hit) { it.parent }.any { it.javaClass.simpleName == "AirUnitTable" }) covered++
                else {
                    // The banner of a city stands for the city, whatever is behind it
                    val banner = generateSequence(hit) { it.parent }.firstOrNull { it is CityButton } as CityButton?
                    val wanted = if (banner != null) describe(banner.foreignCityView.getCenterTile()) else expected(x, y)
                    holder.call("setSelectedTile", null)
                    stage.touchDown(screen.x.toInt(), screen.y.toInt(), 0, 0)
                    stage.touchUp(screen.x.toInt(), screen.y.toInt(), 0, 0)
                    val selected = holder.call("getSelectedTile") as TileView?
                    if (describe(selected) == wanted) tapped++ else wrong.add("$what at ${x.toInt()} ${y.toInt()}: ${describe(selected)} instead of $wanted; there is ${selected?.militaryUnit?.name}")
                    // Nothing that opened may be in the way of the next one
                    while (true) (stage.actors.lastOrNull { it is Popup } as Popup? ?: break).close()
                    world().call("getBottomUnitTable")!!.call("selectUnit", null, false)
                }
                Gdx.graphics.requestRendering()
            }
        }
        for (i in 1 until 10) for (j in 1 until 8) {
            val x = stage.width * i / 10
            val y = stage.height * j / 8
            fun place(tile: TileView?) = tile?.position().toString()
            tap(x, y, "map", { atX, atY -> holder.stageToLocalCoordinates(Vector2(atX, atY)).let { place(view().call("pickTile", it.x, it.y) as TileView?) } }, ::place)
        }
        println("TAPS on the map: $tapped right, ${wrong.size} wrong, $covered on the user interface")
        tapped = 0
        covered = 0
        val wrongOnMap = wrong.size
        // The names as they are drawn: banners from near, plates from afar
        fun names(): List<Rectangle> {
            // Panels come and go with each tap, and plates slide clear of them
            repeat(3) { onGlThread { Gdx.graphics.requestRendering() } }
            return onGlThread { (view().call("getNames") as List<*>).map { Rectangle(it as Rectangle) } }
        }
        for (i in names().indices) {
            val name = names().getOrNull(i) ?: break
            val x = holder.x + name.x + name.width / 2
            val y = holder.y + name.y + name.height / 2
            // Half off the screen, no finger gets there
            if (x < 3f || y < 3f || x > stage.width - 3f || y > stage.height - 3f) continue
            tap(x, y, "name", { _, _ -> "a city" }) { if (it?.isCityCenter() == true) "a city" else "no city but ${it?.position()}" }
        }
        println("TAPS on names of cities: $tapped right, ${wrong.size - wrongOnMap} wrong, $covered on the user interface")
        for (line in wrong) println("TAPS wrong: $line")
    }

    private fun openMoment(column: Int, row: Int) = onGlThread {
        val tile = world().gameInfo.tileMap.values.first { it.getColumn() == column && it.getRow() == row }
        val moment = com.unciv.ui.screens.worldscreen.moments.Moment(com.unciv.ui.screens.worldscreen.moments.MomentKind.NaturalWonderFound, tile.naturalWonder!!, location = tile.position)
        val queue = com.unciv.ui.screens.worldscreen.moments.MomentQueue(listOf(moment))
        Class.forName("com.unciv.ui.screens.worldscreen.moments.MomentPopup").declaredConstructors.first { it.parameterCount == 3 }.apply { isAccessible = true }
            .newInstance(world(), world().gameInfo.currentPlayerCiv, queue)
    }

    private fun command(order: String) {
        val (from, to) = order.split('!').map { place -> place.split(',').map { it.toInt() }.let { (column, row) -> world().gameInfo.tileMap.values.first { it.getColumn() == column && it.getRow() == row } } }
        val unit = from.militaryUnit ?: from.civilianUnit!!
        val holder = world().mapHolder
        val view = world().selectedGameView.getForeignMapUnitView(unit).tryGetMapUnitView()!!
        holder.javaClass.declaredMethods.first { it.name.startsWith("onTileRightClicked") }.apply { isAccessible = true }.invoke(holder, view, holder.tileGroups.values.first { it.tileView.position() == to.position }.tileView)
        Gdx.graphics.requestRendering()
    }

    /** Puts a unit of the game at the end of a path, as an order of the player's would, and has the map show how it gets there */
    private fun sendAlong(path: String) {
        if ('!' in path) return command(path)
        val tiles = path.split('>').map { place -> place.split(',').map { it.toInt() }.let { (column, row) -> world().gameInfo.tileMap.values.first { it.getColumn() == column && it.getRow() == row } } }
        val unit = tiles.first().run { militaryUnit ?: civilianUnit ?: airUnits.first() }
        val views = tiles.map { tile -> world().mapHolder.tileGroups.values.first { it.tileView.position() == tile.position }.tileView }
        unit.removeFromTile()
        unit.putInTile(tiles.last())
        // No reach of the chosen unit in the picture
        val table = world().javaClass.methods.first { it.name.startsWith("getBottomUnitTable") }.invoke(world())
        table.javaClass.methods.first { it.name.startsWith("selectUnit") && it.parameterCount == 2 }.invoke(table, null, false)
        val method = view().javaClass.methods.first { it.name.startsWith("animateMovement") }
        method.invoke(view(), world().selectedGameView.getForeignMapUnitView(unit), views.first(), views.drop(1))
        world().shouldUpdate = true
        Gdx.graphics.requestRendering()
    }

    /** Milliseconds of the processor a frame takes, what it draws and what this thread allocates, medians over the frames while everybody is on the way */
    private fun measureMarch(paths: List<String>): String {
        val threads = java.lang.management.ManagementFactory.getThreadMXBean() as com.sun.management.ThreadMXBean
        onGlThread { paths.forEach(::sendAlong) }
        for (i in 0 until 3) onGlThread { Gdx.graphics.requestRendering() }
        val times = ArrayList<Float>()
        val bytes = ArrayList<Long>()
        var last = 0L
        var allocated = 0L
        var stats = ""
        for (i in 0 until 14) onGlThread {
            Gdx.gl.glFinish()
            val now = System.nanoTime()
            val all = threads.getThreadAllocatedBytes(Thread.currentThread().id)
            if (i > 0) { times.add((now - last) / 1e6f); bytes.add(all - allocated) }
            if (i == 7) stats = sceneStats().toString()
            Gdx.graphics.requestRendering()
            allocated = threads.getThreadAllocatedBytes(Thread.currentThread().id)
            last = System.nanoTime()
        }
        for (i in 0 until 40) onGlThread { Gdx.graphics.requestRendering() }
        return "${times.sorted()[6]} ms, ${bytes.sorted()[6] / 1024} KB allocated, $stats"
    }

    private fun world() = UncivGame.Current.screen as WorldScreen

    private fun <T> onGlThread(action: () -> T): T {
        val done = CountDownLatch(1)
        var result: Result<T>? = null
        Gdx.app.postRunnable { result = runCatching(action); done.countDown() }
        check(done.await(60, TimeUnit.SECONDS)) { "The game does not answer" }
        return result!!.getOrThrow()
    }

    /** By reflection, as the view is internal to another module */
    private fun view(): Any = world().mapHolder.javaClass.methods.first { it.name.startsWith("getMap3d") }.invoke(world().mapHolder)
    private fun stats(): String {
        val scene = view().javaClass.getDeclaredField("scene").apply { isAccessible = true }.get(view())
        // As text, before the next frame changes it
        return onGlThread { scene.javaClass.getMethod("getStats").invoke(scene).toString() }
    }

    private fun sceneStats(): Any = view().javaClass.getDeclaredField("scene").apply { isAccessible = true }.get(view()).let { it.javaClass.getMethod("getStats").invoke(it) }

    private fun sceneMemory() = view().javaClass.getDeclaredField("scene").apply { isAccessible = true }.get(view()).let { it.javaClass.getMethod("describeMemory").invoke(it) }

    /** Whose triangles they are, how much of the map is in memory, how much is on the roads */
    private fun details(): String {
        val scene = view().javaClass.getDeclaredField("scene").apply { isAccessible = true }.get(view())
        fun Any.field(name: String): Any = javaClass.getDeclaredField(name).apply { isAccessible = true }.get(this)
        return onGlThread {
            val stats = scene.javaClass.getMethod("getStats").invoke(scene)
            "${stats.javaClass.getMethod("describe").invoke(stats)}, ${scene.javaClass.getMethod("describeMemory").invoke(scene)}, ${(scene.field("traffic").field("inSight") as List<*>).size} vehicles"
        }
    }

    private fun goTo(column: Int, row: Int, zoom: Float, isMarked: Boolean = false) {
        onGlThread {
            val holder = world().mapHolder
            val tile: Tile = world().gameInfo.tileMap.values.first { it.getColumn() == column && it.getRow() == row }
            // Closer than a player comes on this branch, if that is asked for
            holder.maxZoom = maxOf(holder.maxZoom, zoom)
            holder.zoom(zoom)
            holder.setCenterPosition(tile.position, immediately = true, selectUnit = false)
            // The tile would blink three times by the game's clock, which is slow here, and then keep its outline
            holder.removeAction(holder.blinkAction)
            holder.tileGroups.values.forEach { it.layerOverlay.hideHighlight() }
            // No outline around the tile we look at
            holder.javaClass.methods.first { it.name.startsWith("setSelectedTile") }.invoke(holder, null)
            world().shouldUpdate = true
        }
        // Chunks are built a few per frame, and blinking takes a moment
        do {
            for (i in 0 until 12) onGlThread { Gdx.graphics.requestRendering() }
        } while ("(0 to build)" !in stats())
        Thread.sleep(900)
        onGlThread { Gdx.graphics.requestRendering() }
        hidePanels()
        if (isMarked) {
            val position = world().gameInfo.tileMap.values.first { it.getColumn() == column && it.getRow() == row }.position
            // Once the blinking is over
            Thread.sleep(900)
            onGlThread {
                world().mapHolder.tileGroups.values.first { it.tileView.position() == position }.layerOverlay.showHighlight(com.badlogic.gdx.graphics.Color.WHITE, 1f)
                Gdx.graphics.requestRendering()
            }
        }
        Thread.sleep(250)
        // The map has been updated meanwhile, which brings some of them back
        hidePanels()
        Thread.sleep(if (isBare) 250 else 0)
    }

    private fun hidePanels() {
        fun hide(actor: com.badlogic.gdx.scenes.scene2d.Actor) { actor.isVisible = false; actor.color.a = 0f }
        if (isBare) onGlThread { for (actor in world().stage.actors) if (actor !== world().mapHolder) hide(actor); Gdx.graphics.requestRendering() }
    }

    private fun measure(areShadowsDrawn: Boolean = false): Float {
        val view = view()
        val redraw = view.javaClass.getMethod("redrawShadows")
        fun next() {
            if (areShadowsDrawn) redraw.invoke(view)
            Gdx.graphics.requestRendering()
        }
        val times = ArrayList<Float>()
        for (batch in 0 until 7) {
            val start = onGlThread { Gdx.gl.glFinish(); next(); System.nanoTime() }
            for (i in 0 until 8) onGlThread { Gdx.gl.glFinish(); next() }
            times.add((onGlThread { Gdx.gl.glFinish(); System.nanoTime() } - start) / 8e6f)
        }
        return times.sorted()[times.size / 2]
    }

    /** What GIFs are painted with: one palette of [count] for the whole film; with CAMERA_COLOURS=all in the environment a full one for every picture, for films that are cut again */
    private fun colours(count: Int) =
        if (System.getenv("CAMERA_COLOURS") == "all") "[a]palettegen=stats_mode=single:max_colors=255[p];[b][p]paletteuse=new=1:dither=none"
        else "[a]palettegen=stats_mode=full:max_colors=$count[p];[b][p]paletteuse=dither=none:diff_mode=rectangle"
}
