package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.ui.components.extensions.toLabel
import kotlin.math.abs
import com.unciv.models.translations.tr
import yairm210.purity.annotations.Readonly

/**
 *  What each blow has cost, told over the place where it landed.
 *
 *  Every number belongs to a point in the world and is put where that is on the screen in every frame, so it goes along when the map moves.
 *  This is a part of the map, so everything of the user interface is drawn over it.
 */
class DamageNumbers : Group() {
    private class Number(val label: Group, val x: Float, val y: Float, val z: Float, val lift: Float, val aside: Float) {
        var age = 0f
        /** Seconds since the view began to go elsewhere, negative if it has not */
        var leaving = -1f
    }
    private val numbers = ArrayList<Number>()
    private val marks = ArrayList<LossMark>()
    private val at = Vector2()

    init {
        touchable = Touchable.disabled
    }

    /** @param lift,aside How far above and to the right of the point, in units of the stage */
    fun add(damage: Int, isOwnLoss: Boolean, x: Float, y: Float, z: Float, lift: Float, aside: Float = 0f) =
        add((-damage).tr(), if (isOwnLoss) OWN_LOSS else OTHERS_LOSS, x, y, z, lift, aside)

    /** For what has no number, such as "Withdrew" */
    fun add(text: String, textColor: Color, x: Float, y: Float, z: Float, lift: Float, aside: Float = 0f) {
        val label = Group()
        fun add(color: Color, x: Float, y: Float) = label.addActor(text.toLabel(color, FONT_SIZE).also {
            it.pack()
            it.setPosition(x - it.width / 2, y - it.height / 2)
        })
        // Bright with a dark outline, to be read on sand, grass and snow alike
        for (i in 0 until 8) add(OUTLINE, MathUtils.cosDeg(i * 45f) * 2.2f, MathUtils.sinDeg(i * 45f) * 2.2f)
        add(textColor, 0f, 0f)
        label.isVisible = false // until it is in its place
        addActor(label)
        numbers.add(Number(label, x, y, z, lift, aside))
    }

    /** A unit of the player's that is lost where it cannot be seen. [badge]: with its middle at the origin. See [LossMark]. */
    fun mark(badge: Actor, x: Float, y: Float, z: Float, lift: Float) {
        val mark = LossMark(badge, x, y, z, lift)
        mark.isVisible = false // until it is in its place
        addActorAt(0, mark) // below the numbers
        marks.add(mark)
    }

    /** @param isViewLeaving Whether the view is moving on by itself, rather than being dragged by the player
     *  @return whether there are any left */
    fun advance(delta: Float, isViewLeaving: Boolean): Boolean {
        if (numbers.isEmpty() && marks.isEmpty()) return false
        marks.removeAll { mark -> (!mark.advance(delta, isViewLeaving)).also { if (it) mark.remove() } }
        for (number in numbers) {
            number.age += delta
            if (number.leaving >= 0f) number.leaving += delta else if (isViewLeaving) number.leaving = 0f
        }
        removeIf { it.age >= SECONDS || it.leaving >= LEAVING_SECONDS }
        return true
    }

    /** @param width,height Of the map on the screen
     *  @param top Where the bar at the top of the screen begins
     *  @param buttons Of the screen, in the same coordinates: a number steps aside from under them
     *  @param plates Names of cities: numbers go above them. None from afar, where they are stacked so high that
     *  a number above them would be far from what it is about
     *  @param projectX Finds the copy of a place in a wrapping world that is in view
     */
    internal fun place(camera: Map3DCamera, width: Float, height: Float, top: Float, buttons: List<Rectangle>, plates: List<Rectangle>, scale: Float, projectX: (Float) -> Float) {
        if (numbers.isEmpty() && marks.isEmpty()) return
        setScale(scale)
        for (mark in marks) {
            camera.project(projectX(mark.worldX), mark.worldY, mark.worldZ, at)
            // Stays while it can be told where it is, unlike a number
            mark.isVisible = at.x > 0f && at.y > 0f && at.x < width && at.y < top
            mark.place(at.x, at.y)
        }
        // Once out of sight it is over. It would be a riddle when coming back.
        removeIf {
            camera.project(projectX(it.x), it.y, it.z, at)
            at.x < 0f || at.y < 0f || at.x > width || at.y > height
        }
        for ((i, number) in numbers.withIndex()) {
            camera.project(projectX(number.x), number.y, number.z, at)
            // Rather a little lower than hidden behind the bar, as long as what it is about can be seen
            val usual = at.y + number.lift
            val clear = above(at.x + number.aside, usual, plates)
            val y = if (at.y < top) minOf(clear, maxOf(top - HALF_HEIGHT - RISE, at.y)) else clear
            // Decided for the whole way it rises, so that it does not jump aside half way
            number.label.setPosition(clearOf(at.x + number.aside, y, width, buttons), y + RISE * number.age / SECONDS)
            // Two on top of each other on the screen, though not in the world: the later one goes where there is room
            for (j in 0 until i) {
                val other = numbers[j].label
                val dy = number.label.y - other.y
                if (abs(number.label.x - other.x) >= WIDTH || abs(dy) >= HEIGHT) continue
                val below = other.y - HEIGHT
                number.label.y = if (dy < 0f && above(number.label.x, below, plates) == below) below else other.y + HEIGHT
            }
            number.label.isVisible = true
            // Fully there for most of the time, as there may be smoke behind it
            val fade = smoothStep(SECONDS, SECONDS * 0.7f, number.age)
            number.label.color.a = if (number.leaving < 0f) fade else fade * (1f - number.leaving / LEAVING_SECONDS)
        }
    }

    private inline fun removeIf(crossinline isOver: (Number) -> Boolean) {
        numbers.removeAll { number -> isOver(number).also { if (it) number.label.remove() } }
    }

    companion object {
        private const val SECONDS = 1.5f
        internal const val LEAVING_SECONDS = 0.16f
        private const val RISE = 26f
        private const val FONT_SIZE = 34
        private const val HALF_HEIGHT = 20f
        /** Of a number of two or three digits, with some room around it */
        private const val WIDTH = 62f
        private const val HEIGHT = 32f
        private val OUTLINE = Color(0.08f, 0.05f, 0.04f, 0.9f)
        /** One rule everywhere: red is what the player has lost, pale is what anyone else has */
        val OWN_LOSS = Color(1f, 0.30f, 0.24f, 1f)
        val OTHERS_LOSS = Color(1f, 0.95f, 0.72f, 1f)

        /** How high a number at [x],[y] has to be to cover none of the [plates], while it rises */
        @Readonly
        fun above(x: Float, y: Float, plates: List<Rectangle>): Float {
            var at = y
            // Above one there may be the next
            repeat(3) {
                val plate = plates.firstOrNull {
                    x + WIDTH / 2 > it.x && x - WIDTH / 2 < it.x + it.width && at + HALF_HEIGHT + RISE > it.y && at - HALF_HEIGHT < it.y + it.height
                } ?: return at
                at = plate.y + plate.height + HALF_HEIGHT + 1f
            }
            return at
        }

        /** Where across the map a number whose middle would be at [x],[y] goes, to lie under none of the [buttons]:
         *  beside the one in the way, towards the middle of the map of [width] */
        @Readonly
        fun clearOf(x: Float, y: Float, width: Float, buttons: List<Rectangle>): Float {
            var at = x
            // Stepping aside from one may lead under the next, such as from a column of buttons onto a panel
            repeat(3) {
                val button = buttons.firstOrNull {
                    at + WIDTH / 2 > it.x && at - WIDTH / 2 < it.x + it.width
                        && y + HALF_HEIGHT + RISE > it.y && y - HALF_HEIGHT < it.y + it.height
                } ?: return at
                at = if (button.x + button.width / 2 > width / 2) button.x - WIDTH / 2
                    else button.x + button.width + WIDTH / 2
            }
            return at
        }
    }
}
