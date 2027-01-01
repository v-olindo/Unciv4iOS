package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.getTurnsToNextTile
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import kotlin.math.roundToInt

/**
 *  All that a glance at a city asks for, in one line (two upright): whose turn it is to grow, how strong it is, what it yields.
 *  As wide as its content. The land shows around it.
 */
internal class SummaryBar(private val cityScreen: CityScreen, private val style: PanelStyle, private val openDetails: () -> Unit) : Table() {
    private val cityView get() = cityScreen.cityView
    val barHeight = style.touch * 0.8f

    /** @param width The most it may take */
    fun update(width: Float) {
        clear()
        if (style.isPortrait) {
            // Beside the first line is the way out
            add(plate(getName(width * 0.36f), getPopulation())).left().height(barHeight).row()
            val line = Table()
            line.add(getBordersAndDefence()).padRight(10f)
            line.add(getYields(1f))
            add(plate(fit(line, width - 24f))).left().height(barHeight).padTop(4f)
        } else {
            val content = Table()
            content.add(getName(210f))
            content.add(rule()).size(1.5f, barHeight * 0.5f).pad(0f, 4f, 0f, 10f)
            content.add(getPopulation())
            content.add(getBordersAndDefence())
            content.add(rule()).size(1.5f, barHeight * 0.5f).pad(0f, 8f, 0f, 10f)
            content.add(getYields(1f))
            add(plate(fit(content, width - 24f))).height(barHeight)
        }
        pack()
    }

    /** Large fonts get smaller rather than anything being left out */
    private fun fit(content: Table, width: Float): Actor {
        content.pack()
        if (content.width <= width) return content
        val share = width / content.width
        content.isTransform = true
        content.setScale(share)
        return com.badlogic.gdx.scenes.scene2d.ui.Container(com.badlogic.gdx.scenes.scene2d.Group().apply {
            setSize(width, content.height * share)
            addActor(content)
        }).apply { size(width, content.height * share) }
    }

    private fun plate(vararg contents: Actor) = Table().blocksMap().apply {
        background = style.chip()
        for (content in contents) add(content).pad(0f, 6f, 0f, 6f)
    }

    private fun rule() = ImageGetter.getDot(style.accent.cpy().apply { a = 0.5f })

    private fun getName(maxWidth: Float) = Table().apply {
        val hasOthers = cityScreen.viewableCities.size > 1
        fun addArrow(align: Int, delta: Int) {
            if (!hasOthers) return
            val button = Table()
            button.touchable = Touchable.enabled
            button.add(style.arrow(align, style.touch * 0.32f))
            button.onClick { cityScreen.page(delta) }
            add(button).size(style.touch * 0.8f, style.touch)
        }
        addArrow(Align.left, -1)
        if (cityView.isCapital()) add(ImageGetter.getImage("OtherIcons/Star").apply { color = style.accent }).size(style.inline).padRight(6f)
        if (cityView.isPuppet()) add(ImageGetter.getImage("OtherIcons/Puppet").apply { color = style.muted }).size(style.inline).padRight(6f)
        add(style.fitted(cityView.name, style.title, maxWidth)).minWidth(0f).padTopDescent()
        addArrow(Align.right, 1)
    }

    private val ringSize = style.touch * 0.66f

    private fun getPopulation() = Table().apply {
        val size = ringSize
        // Citizens, with the next one on the way
        val turns = cityView.getPopulationTurns()
        val population = style.text(cityView.getPopulationCount().tr(), style.body + 1).apply { setAlignment(Align.center) }
        add(ProgressRing.around(population, size - 12f, size, cityView.getGrowthShare(), cityView.getGrowthShare(), if (turns != null && turns < 0) style.bad else GROWTH)).size(size)
        add(note(ImageGetter.getImage("StatIcons/Population"), if (turns == null) "–" else turns.tr() + Fonts.turn, if (turns != null && turns < 0) style.bad else Color.WHITE)).padLeft(4f).padRight(12f)
        touchable = Touchable.enabled
        onClick { openDetails() }
    }

    private fun getBordersAndDefence() = Table().apply {
        val size = ringSize
        val border = cityView.getTurnsToNextTile()
        if (border != null) {
            val hexagon = ImageGetter.getImage("OtherIcons/Hexagon").apply { color = BORDERS }
            add(ProgressRing.around(hexagon, size * 0.44f, size * 0.8f, cityView.getBorderShare(), cityView.getBorderShare(), BORDERS)).size(size * 0.8f)
            add(style.text(border.tr() + Fonts.turn, style.small)).padLeft(4f).padRight(12f)
        }
        val health = cityView.getHealthShare()
        add(ImageGetter.getImage("StatIcons/Strength")).size(style.inline + 2f).padRight(3f)
        val defence = Table()
        defence.add(style.text(cityView.getDefence().tr(), style.body)).padTopDescent()
        if (health < 1f) {
            defence.row()
            defence.add(style.bar(44f, 7f, health, if (health < 0.5f) style.bad else style.accent)).size(44f, 7f)
        }
        add(defence)
        touchable = Touchable.enabled
        onClick { openDetails() }
    }

    private fun note(icon: Actor, text: String, color: Color) = Table().apply {
        add(icon).size(style.inline - 4f).padRight(2f)
        add(style.text(text, style.small, color))
    }

    private fun getYields(scale: Float) = Table().apply {
        for (stat in ORDER) {
            if (stat == Stat.Faith && !cityView.isReligionEnabled()) continue
            val amount = (if (stat == Stat.Happiness) cityView.getHappinessList().values.sum() else cityView.getCurrentCityStats()[stat]).roundToInt()
            add(ImageGetter.getStatIcon(if (stat == Stat.Happiness && amount < 0) "Malcontent" else stat.name)).size((style.inline + 2f) * scale).padRight(3f)
            add(style.text(amount.tr(), style.body, if (amount < 0) style.bad else Color.WHITE)).padTopDescent().padRight(10f)
        }
        touchable = Touchable.enabled
        onClick { openDetails() }
    }

    companion object {
        val GROWTH = Color(0.45f, 0.75f, 0.3f, 1f)
        val BORDERS = Color(0.72f, 0.5f, 0.95f, 1f)
        private val ORDER = listOf(Stat.Production, Stat.Food, Stat.Gold, Stat.Science, Stat.Culture, Stat.Faith, Stat.Happiness)
    }
}
