package com.unciv.ui.theme

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.utils.TimeUtils
import com.badlogic.gdx.utils.Timer
import com.unciv.utils.Display
import com.unciv.UncivGame
import java.io.File

/**
 *  Makes the painting of a leader blink, breathe and change its expression, for the actor that shows it: see
 *  docs/ios-port/Leader-animation.md. The [owner] calls [act], [draw] and [leaveStage], and draws the painting itself
 *  whenever [draw] returns `false`: for a leader without the files, with the option turned off, or when the shader does not work.
 *
 *  The game only draws when asked to. While this is drawn it asks for the next frame itself, [IDLE_FPS] times a second and
 *  [BUSY_FPS] while something moves quickly. The request is made when it is drawn, so nothing is left running
 *  once the actor is hidden, off the stage, or on a screen that is not shown.
 */
class LivingPortrait(private val leaderName: String, private val owner: Actor) {
    private val animator = LeaderAnimator(System.nanoTime())
    private val weightOf: (String) -> Float = animator::weight

    private var sheet: LeaderAnimations.Sheet? = null
    private var mesh: LeaderAnimMesh? = null
    private var pose: LeaderAnimPose? = null
    /** Once is enough for a leader without files */
    private var hasTried = false
    private var isLeaving = false

    private var hasPose = false
    private var lastTick = 0L
    private var nextTick = 0L
    private val nextFrame = object : Timer.Task() {
        override fun run() = Gdx.graphics.requestRendering()
    }

    /** Shown at once if set before the first frame, after that the face changes over [LeaderAnimator.MOOD_SECONDS] */
    var mood: LeaderMood
        get() = animator.mood
        set(value) { animator.mood = value }

    /** Loads what is needed: sheets, like paintings, must not be loaded while drawing */
    fun act() {
        // Saving power, leaders are paintings: no frames are asked for
        if (!UncivGame.Current.settings.animatedLeaderPortraits || LeaderAnimations.isBroken || Display.isLowPowerMode()) return letGo()
        if (sheet?.isDisposed == true) letGo()
        if (sheet != null || hasTried) return
        hasTried = true
        val found = LeaderAnimations.acquire(leaderName) ?: return
        try {
            if (LeaderAnimations.getShader() == null) return LeaderAnimations.release(found)
            mesh = LeaderAnimMesh(found.data)
            pose = LeaderAnimPose(found.data)
            sheet = found
        } catch (ex: Exception) {
            mesh?.dispose()
            mesh = null
            LeaderAnimations.release(found)
            LeaderAnimations.fail("Cannot prepare a living leader portrait, they stay still", ex)
        }
    }

    /**
     *  Draws the moving [painting], which must be loaded, in place of the still one.
     *  @param batch Drawing, and drawing again afterwards
     *  @return `false` if nothing was drawn
     */
    fun draw(batch: Batch, painting: Texture, x: Float, y: Float, width: Float, height: Float, tint: Color, alpha: Float): Boolean {
        val sheet = sheet ?: return false
        val mesh = mesh ?: return false
        val pose = pose ?: return false
        if (sheet.isDisposed || LeaderAnimations.isBroken) return false
        // The batch of the stage may put several textures into one draw call, with a shader of its own
        batch.end()
        var isDrawn = false
        try {
            tick(mesh, pose)
            isDrawn = mesh.draw(batch.projectionMatrix, batch.transformMatrix, painting, sheet.texture, x, y, width, height, tint, alpha)
            sheet.markDrawn()
        } catch (ex: Exception) {
            LeaderAnimations.fail("Cannot draw a living leader portrait, they stay still from now on", ex)
            isDrawn = false
        }
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        batch.begin()
        if (isDrawn) askForNextFrame()
        return isDrawn
    }

    /** Moves on if it is time to. More frames than we asked for, as with continuous rendering, show the same pose again. */
    private fun tick(mesh: LeaderAnimMesh, pose: LeaderAnimPose) {
        val now = TimeUtils.nanoTime()
        if (hasPose && now < nextTick - EARLY_NANOS) return
        val seconds = if (hasPose) ((now - lastTick) / 1e9f).coerceAtMost(LONGEST_STEP) else 0f
        lastTick = now
        animator.frozen = LeaderAnimDebug.readPose()
        LeaderAnimDebug.liveMood()?.let { animator.mood = it }
        animator.advance(seconds)
        LeaderAnimDebug.noteEvents(animator)
        pose.set(weightOf)
        pose.computePositions()
        mesh.update(pose)
        hasPose = true
        val interval = if (animator.isBusy) 1f / BUSY_FPS else animator.secondsToNextEvent.coerceIn(1f / BUSY_FPS, 1f / IDLE_FPS)
        val nanos = (interval * 1e9f).toLong()
        // A frame that came late does not make the next one late as well
        nextTick = maxOf(nextTick, now - nanos) + nanos
        LeaderAnimDebug.report(leaderName, animator, mesh)
    }

    private fun askForNextFrame() {
        if (Gdx.graphics.isContinuousRendering || nextFrame.isScheduled) return
        val seconds = ((nextTick - TimeUtils.nanoTime()) / 1e9f).coerceIn(0f, 1f / IDLE_FPS)
        Timer.schedule(nextFrame, seconds)
        LeaderAnimDebug.frameRequests++
    }

    /** Call when the [owner] has no stage any more. It may be on its way to another place on the same one. */
    fun leaveStage() {
        nextFrame.cancel()
        if (sheet == null || isLeaving) return
        isLeaving = true
        Gdx.app.postRunnable {
            isLeaving = false
            if (owner.stage == null) letGo()
        }
    }

    private fun letGo() {
        nextFrame.cancel()
        mesh?.dispose()
        mesh = null
        pose = null
        sheet?.let { LeaderAnimations.release(it) }
        sheet = null
        hasTried = false
        hasPose = false
    }

    companion object {
        const val IDLE_FPS = 15
        const val BUSY_FPS = 30
        /** A frame this much before its time is as good as on time */
        private const val EARLY_NANOS = 4_000_000L
        /** After a pause time goes on from where it was */
        private const val LONGEST_STEP = 0.25f
    }
}

/**
 *  For screenshots of a pose. If the system property `unciv.leaderAnimPose` names a file, all living portraits take the weights in
 *  it, as [LeaderAnimator.parsePose] reads them, and stand still; the file is read again when it changes, and without the file they
 *  move as usual. Next to it, in `<file>.status`, a line says twice a second what was drawn. iOS has no such property.
 *
 *  For films of the movement: a file that says `live=angry` freezes nothing. Every living portrait takes that mood instead, at its
 *  own pace, and blinks, breathes and looks about as it does in play. `<file>.events` then lists when blinks and looks aside began and ended.
 */
internal object LeaderAnimDebug {
    private val file: File? = try {
        System.getProperty("unciv.leaderAnimPose")?.takeIf { it.isNotEmpty() }?.let { File(it) }
    } catch (_: Exception) {
        null
    }
    private var checked = 0L
    private var stamp = -1L
    private var pose: Map<String, Float>? = null
    private var live: LeaderMood? = null

    /** The mood a file with `live=<mood>` asks of every portrait, which then moves freely */
    fun liveMood(): LeaderMood? {
        readPose()
        return live
    }

    var frameRequests = 0
    private var ticks = 0
    private var reported = 0L

    fun readPose(): Map<String, Float>? {
        if (file == null) return null
        val now = TimeUtils.millis()
        if (now - checked < 150) return pose
        checked = now
        try {
            val found = if (file.isFile) file.lastModified() * 1000 + file.length() else -1L
            if (found != stamp) {
                stamp = found
                val text = if (found < 0) null else file.readText()
                val wanted = text?.lineSequence()?.map { it.trim() }?.firstOrNull { it.startsWith("live=") }?.substringAfter('=')?.trim()?.lowercase()
                live = LeaderMood.entries.firstOrNull { it.key == wanted }
                pose = if (text == null || live != null) null else LeaderAnimator.parsePose(text)
            }
        } catch (_: Exception) {
            pose = null
            live = null
        }
        return pose
    }

    private var wasBlinking = false
    private var wasGlancing = false

    /** Writes into `<file>.events` when a blink or a look aside begins and ends, so that a film can be cut around them */
    fun noteEvents(animator: LeaderAnimator) {
        if (file == null || animator.isBlinking == wasBlinking && animator.isGlancing == wasGlancing) return
        try {
            val now = TimeUtils.millis()
            if (animator.isBlinking != wasBlinking) File(file.path + ".events").appendText("$now blink ${if (animator.isBlinking) 1 else 0}\n")
            if (animator.isGlancing != wasGlancing) File(file.path + ".events").appendText("$now glance ${if (animator.isGlancing) 1 else 0}\n")
        } catch (_: Exception) {
        }
        wasBlinking = animator.isBlinking
        wasGlancing = animator.isGlancing
    }

    fun report(leaderName: String, animator: LeaderAnimator, mesh: LeaderAnimMesh) {
        if (file == null) return
        ticks++
        val now = TimeUtils.millis()
        if (now - reported < 500) return
        reported = now
        try {
            File(file.path + ".status").writeText("millis=$now frame=${Gdx.graphics.frameId} ticks=$ticks frameRequests=$frameRequests " +
                "sheets=${LeaderAnimations.loadedCount} drawCalls=${mesh.lastDrawCalls} vertices=${mesh.lastVertexCount} " +
                "busy=${animator.isBusy} frozen=${animator.frozen != null} mood=${animator.mood} leader=$leaderName\n")
        } catch (_: Exception) {
        }
    }
}
