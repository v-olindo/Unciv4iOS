package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Container
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.DetailedStatsPopup
import com.unciv.ui.screens.cityscreen.panels.getTurnsToNextTile
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import kotlin.math.roundToInt

/**
 *  All that a glance at a city asks for, in one line (two upright): when it grows, how strong it is, what it yields.
 *  As wide as its content. The land shows around it.
 *  A tap on the yields opens where they come from, one on the rest opens the details.
 */
internal class SummaryBar(private val cityScreen: CityScreen, private val style: PanelStyle, private val openDetails: () -> Unit) : Table() {
    private val cityView get() = cityScreen.cityView
    val lineHeight = style.touch * 0.84f
    private val gap = 4f
    /** What the yields were, so that a change can be seen */
    private val shown = HashMap<Stat, Int>()

    /** The next ones are not shown as a change */
    fun forgetYields() = shown.clear()

    /** @param width The most it may take
     *  @param firstLine The same for the upper of two lines, which has the way out beside it */
    fun update(width: Float, firstLine: Float = width) {
        clear()
        if (style.isPortrait) {
            add(line(firstLine, getName(firstLine * 0.33f), getPopulation(), getDefence())).left().height(lineHeight).row()
            add(line(width, getBorders(), getYields())).left().height(lineHeight).padTop(gap)
        } else add(line(width, getName(style.touch * 2.6f), rule(), getPopulation(), getBorders(), getDefence(), rule(), getYields())).height(lineHeight)
        pack()
    }

    /** Large fonts get smaller rather than anything being left out */
    private fun line(width: Float, vararg parts: Actor?): Table {
        val content = Table()
        for (part in parts.filterNotNull()) content.add(part).padLeft(if (content.hasChildren()) 12f else 0f)
        content.pack()
        val plate = Table().blocksMap()
        plate.background = style.chip()
        val space = width - 20f - plate.padLeft - plate.padRight
        if (content.width <= space) plate.add(content).pad(0f, 10f, 0f, 10f)
        else {
            val share = space / content.width
            content.isTransform = true
            content.setScale(share)
            val holder = Group()
            holder.setSize(space, content.height * share)
            holder.addActor(content)
            plate.add(Container(holder).size(holder.width, holder.height)).pad(0f, 10f, 0f, 10f)
        }
        return plate
    }

    private fun rule() = Container(ImageGetter.getDot(style.accent.cpy().apply { a = 0.5f })).size(1.5f, lineHeight * 0.5f)

    /** Of a fixed width, so that the arrows stay under the thumb while paging */
    private fun getName(width: Float) = Table().apply {
        val hasOthers = cityScreen.viewableCities.size > 1
        fun addArrow(align: Int, delta: Int) {
            if (!hasOthers) return
            val button = Table()
            button.touchable = Touchable.enabled
            button.add(style.arrow(align, style.touch * 0.34f))
            button.onClick { cityScreen.page(delta) }
            add(button).size(style.touch * 0.8f, style.touch)
        }
        addArrow(Align.left, -1)
        val name = Table()
        var space = width
        fun addIcon(image: String, color: Color?) {
            name.add(ImageGetter.getImage(image).apply { if (color != null) this.color = color }).size(style.inline).padRight(5f)
            space -= style.inline + 5f
        }
        when {
            cityView.isBeingRazed() -> addIcon("OtherIcons/Fire", null)
            cityView.isPuppet() -> addIcon("OtherIcons/Puppet", style.muted)
            cityView.isInResistance() -> addIcon("StatIcons/Resistance", null)
            cityView.isCapital() -> addIcon("OtherIcons/Star", style.accent)
        }
        name.add(style.shrunk(cityView.name, style.title, space)).padTopDescent()
        name.touchable = Touchable.enabled
        name.onClick { openDetails() }
        add(name).width(width).height(style.touch)
        addArrow(Align.right, 1)
    }

    private val ringSize = style.touch * 0.68f

    private fun getPopulation() = Table().apply {
        val turns = cityView.getPopulationTurns()
        val isStarving = turns != null && turns < 0
        val population = style.text(cityView.getPopulationCount().tr(), style.body + 1).apply { setAlignment(Align.center) }
        if (population.prefWidth > ringSize - 16f) population.setFontScale(population.fontScaleX * (ringSize - 16f) / population.prefWidth)
        val share = cityView.getGrowthShare()
        add(ProgressRing.around(population, ringSize - 12f, ringSize, share, share, if (isStarving) style.bad else GROWTH)).size(ringSize)
        add(ImageGetter.getImage("StatIcons/Population")).size(style.inline - 4f).padLeft(5f).padRight(2f)
        add(style.text(if (turns == null) "–" else turns.tr() + Fonts.turn, style.small, if (isStarving) style.bad else Color.WHITE))
        touchable = Touchable.enabled
        onClick { openDetails() }
    }

    private fun getBorders(): Table? {
        val turns = cityView.getTurnsToNextTile() ?: return null
        val size = ringSize * 0.8f
        val hexagon = ImageGetter.getImage("OtherIcons/Hexagon").apply { color = BORDERS }
        val share = cityView.getBorderShare()
        return Table().apply {
            add(ProgressRing.around(hexagon, size * 0.55f, size, share, share, BORDERS)).size(size)
            add(style.text(turns.tr() + Fonts.turn, style.small)).padLeft(4f)
            touchable = Touchable.enabled
            onClick { openDetails() }
        }
    }

    private fun getDefence() = Table().apply {
        val health = cityView.getHealthShare()
        add(ImageGetter.getImage("StatIcons/Strength")).size(style.inline + 2f).padRight(3f)
        val defence = Table()
        defence.add(style.text(cityView.getDefence().tr(), style.body)).padTopDescent()
        if (health < 1f) {
            defence.row()
            defence.add(style.bar(48f, 8f, health, if (health < 0.5f) style.bad else style.accent)).size(48f, 8f)
        }
        add(defence)
        touchable = Touchable.enabled
        onClick { openDetails() }
    }

    private fun getYields() = Table().apply {
        for (stat in ORDER) {
            if (stat == Stat.Faith && !cityView.isReligionEnabled()) continue
            val amount = (if (stat == Stat.Happiness) cityView.getHappinessList().values.sum() else cityView.getCurrentCityStats()[stat]).roundToInt()
            add(ImageGetter.getStatIcon(if (stat == Stat.Happiness && amount < 0) "Malcontent" else stat.name)).size(style.inline + 7f).padRight(3f).padLeft(if (hasChildren()) 14f else 0f)
            val color = if (amount < 0) style.bad else Color.WHITE
            val label = style.text(amount.tr(), style.value, color)
            val before = shown.put(stat, amount)
            if (before != null && before != amount) {
                val final = label.color.cpy()
                label.color = (if (amount > before) style.good else style.bad).cpy()
                label.addAction(Actions.sequence(Actions.delay(0.5f), Actions.color(final, 0.6f, Interpolation.pow2)))
            }
            add(label).padTopDescent()
        }
        touchable = Touchable.enabled
        onClick { DetailedStatsPopup(cityScreen).open(true) }
    }

    companion object {
        val GROWTH = Color(0.45f, 0.75f, 0.3f, 1f)
        val BORDERS = Color(0.72f, 0.5f, 0.95f, 1f)
        private val ORDER = listOf(Stat.Production, Stat.Food, Stat.Gold, Stat.Science, Stat.Culture, Stat.Faith, Stat.Happiness)
    }
}
