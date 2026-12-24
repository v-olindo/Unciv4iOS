package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.ui.components.extensions.toLabel
import kotlin.math.abs
import com.unciv.models.translations.tr

/**
 *  What each blow has cost, told over the place where it landed.
 *
 *  Every number belongs to a point in the world and is put where that is on the screen in every frame, so it goes along when the map moves.
 *  This is a part of the map, so everything of the user interface is drawn over it.
 */
internal class DamageNumbers : Group() {
    private class Number(val label: Group, val x: Float, val y: Float, val z: Float, val lift: Float, val aside: Float) {
        var age = 0f
        /** Seconds since the view began to go elsewhere, negative if it has not */
        var leaving = -1f
        /** How far it has made way for buttons and panels */
        val nudge = Vector2()
    }
    private val numbers = ArrayList<Number>()
    private val at = Vector2()

    init {
        touchable = Touchable.disabled
    }

    /** @param lift,aside How far above and to the right of the point, in units of the stage */
    fun add(damage: Int, isOwnLoss: Boolean, x: Float, y: Float, z: Float, lift: Float, aside: Float = 0f) {
        val label = Group()
        val text = (-damage).tr()
        fun add(color: Color, x: Float, y: Float) = label.addActor(text.toLabel(color, FONT_SIZE).also {
            it.pack()
            it.setPosition(x - it.width / 2, y - it.height / 2)
        })
        // Bright with a dark outline, to be read on sand, grass and snow alike
        for (i in 0 until 8) add(OUTLINE, MathUtils.cosDeg(i * 45f) * 2.2f, MathUtils.sinDeg(i * 45f) * 2.2f)
        add(if (isOwnLoss) OWN_LOSS else OTHERS_LOSS, 0f, 0f)
        label.isVisible = false // until it is in its place
        addActor(label)
        numbers.add(Number(label, x, y, z, lift, aside))
    }

    /** @param isViewLeaving Whether the view is moving on by itself, rather than being dragged by the player
     *  @return whether there are any left */
    fun advance(delta: Float, isViewLeaving: Boolean): Boolean {
        if (numbers.isEmpty()) return false
        for (number in numbers) {
            number.age += delta
            if (number.leaving >= 0f) number.leaving += delta else if (isViewLeaving) number.leaving = 0f
        }
        removeIf { it.age >= SECONDS || it.leaving >= LEAVING_SECONDS }
        return true
    }

    /** @param width,height Of the map on the screen
     *  @param top Where the bar at the top of the screen begins
     *  @param hud What lies over the map: buttons, panels, the minimap. In the same coordinates.
     *  @param projectX Finds the copy of a place in a wrapping world that is in view
     */
    fun place(camera: Map3DCamera, width: Float, height: Float, top: Float, scale: Float, hud: () -> List<Rectangle>, projectX: (Float) -> Float) {
        if (numbers.isEmpty()) return
        setScale(scale)
        // Once out of sight it is over. It would be a riddle when coming back.
        removeIf {
            camera.project(projectX(it.x), it.y, it.z, at)
            at.x < 0f || at.y < 0f || at.x > width || at.y > height
        }
        val taken = hud().toMutableList()
        area.set(0f, 0f, width, height)
        for ((i, number) in numbers.withIndex()) {
            camera.project(projectX(number.x), number.y, number.z, at)
            // Rather a little lower than hidden behind the bar, as long as what it is about can be seen
            val usual = at.y + number.lift
            val y = if (at.y < top) minOf(usual, maxOf(top - HALF_HEIGHT - RISE, at.y)) else usual
            number.label.setPosition(at.x + number.aside, y + RISE * number.age / SECONDS)
            // Two on top of each other on the screen, though not in the world: the later one goes where there is room
            for (j in 0 until i) {
                val other = numbers[j].label
                val dy = number.label.y - other.y
                if (abs(number.label.x - other.x) >= WIDTH || abs(dy) >= HEIGHT) continue
                number.label.y = other.y + if (dy < 0f) -HEIGHT else HEIGHT
            }
            makeWay(number, taken)
            number.label.isVisible = true
            // Fully there for most of the time, as there may be smoke behind it
            val fade = smoothStep(SECONDS, SECONDS * 0.7f, number.age)
            number.label.color.a = if (number.leaving < 0f) fade else fade * (1f - number.leaving / LEAVING_SECONDS)
        }
    }

    private val area = Rectangle()
    private val spot = Vector2()

    /** Beside whatever would cover it. It stays there while it rises, rather than looking for a nearer place in every frame. */
    private fun makeWay(number: Number, taken: MutableList<Rectangle>) {
        val risen = RISE * number.age / SECONDS
        // With the room it will need on its way up
        val box = Rectangle(number.label.x - WIDTH / 2, number.label.y - risen - HEIGHT / 2, WIDTH, HEIGHT + RISE)
        if (taken.none { it.overlaps(box) }) number.nudge.setZero()
        else {
            box.setPosition(box.x + number.nudge.x, box.y + number.nudge.y)
            number.nudge.add(ClearOfHud.nudge(box, taken, area, spot))
            box.setPosition(box.x + spot.x, box.y + spot.y)
        }
        number.label.moveBy(number.nudge.x, number.nudge.y)
        taken.add(box)
    }

    private inline fun removeIf(crossinline isOver: (Number) -> Boolean) {
        numbers.removeAll { number -> isOver(number).also { if (it) number.label.remove() } }
    }

    companion object {
        private const val SECONDS = 1.5f
        private const val LEAVING_SECONDS = 0.16f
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
    }
}
