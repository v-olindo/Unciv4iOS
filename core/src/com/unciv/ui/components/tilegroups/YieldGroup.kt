package com.unciv.ui.components.tilegroups

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.ui.HorizontalGroup
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.stats.Stats
import com.unciv.models.translations.tr
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.components.extensions.addToCenter
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel

class YieldGroup : HorizontalGroup() {
    private var currentStats = Stats()
    private var isLarge = false

    /** Set for the 3D map: pictures like those of the signs that stand on it, instead of icons on grey discs */
    var isOn3DMap = false

    /** @param isLarge Show an icon and a number per stat, legible on a phone, instead of small stacked icons */
    fun setStats(stats: Stats, isLarge: Boolean = false) {
        if (currentStats.equals(stats) && isLarge == this.isLarge) return // don't need to update - this is a memory and time saver!
        currentStats = stats
        this.isLarge = isLarge
        clearChildren()
        if (isLarge) addActor(getLargeStats(stats))
        else        for ((stat, amount) in stats) {
            if (amount > 0f)  // Defense against upstream bugs - negatives would show as "lots"
                addActor(getStatIconsTable(stat.name, amount.toInt()))
        }
        pack()
        setOrigin(Align.center)
    }

    private fun getLargeStats(stats: Stats): Table {
        val table = Table()
        for ((index, statAndAmount) in stats.filter { it.value >= 1f }.withIndex()) {
            val (stat, amount) = statAndAmount
            if (index > 0 && index % 2 == 0) table.row()
            val cell = Table()
            val picture = getPicture(stat.name, 26f)
            if (picture != null) {
                cell.add(picture)
                cell.add(getNumber(amount.toInt(), 21f)).padLeft(-4f)
                table.add(cell).pad(0f, 1f, 0f, 1f)
                continue
            }
            cell.add(ImageGetter.getStatIcon(stat.name).surroundWithCircle(19f, circleImageLocation = "StatIcons/Circle")
                .apply { circle.color = ImageGetter.CHARCOAL })
            cell.add(amount.toInt().tr().toLabel(Color.WHITE, 20)).padLeft(1f)
            cell.background = ImageGetter.getWhiteDotDrawable().tint(Color(0f, 0f, 0f, 0.35f))
            table.add(cell).pad(1f)
        }
        table.pack()
        return table
    }

    /** Digits with an outline of their own, which can be read on any land without a plate behind them */
    private fun getNumber(amount: Int, height: Float) = Group().apply {
        val digits = amount.toString()
        val width = height * DIGIT_SHAPE
        // Their outlines overlap
        val advance = width * 0.66f
        for ((i, digit) in digits.withIndex())
            addActor(ImageGetter.getImage("MapMarkers/Digit $digit").apply { setBounds(i * advance, 0f, width, height) })
        setSize(width + (digits.length - 1) * advance, height)
    }

    private fun getPicture(statName: String, size: Float): Group? {
        val name = "MapMarkers/Yield $statName"
        if (!isOn3DMap || !ImageGetter.imageExists(name)) return null
        return Group().apply {
            setSize(size, size)
            addActor(ImageGetter.getImage(name).apply { setSize(size, size) })
        }
    }

    private fun getIcon(statName: String): Group = getPicture(statName, 15f) ?:
            ImageGetter.getStatIcon(statName).surroundWithCircle(12f, circleImageLocation = "StatIcons/Circle")
                    .apply { circle.color = ImageGetter.CHARCOAL; circle.color.a = 0.5f }

    private fun getStatIconsTable(statName: String, number: Int): Table {
        val table = Table()
        when (number) {
            1 -> table.add(getIcon(statName))
            2 -> {
                table.add(getIcon(statName)).row()
                table.add(getIcon(statName))
            }
            3 -> {
                table.add(getIcon(statName)).colspan(2).row()
                table.add(getIcon(statName))
                table.add(getIcon(statName))
            }
            4 -> {
                table.add(getIcon(statName))
                table.add(getIcon(statName)).row()
                table.add(getIcon(statName))
                table.add(getIcon(statName))
            }
            else -> {

                val group = Group().apply { setSize(22f, 22f) }
                val largeImage: Group = getPicture(statName, 25f) ?: ImageGetter.getStatIcon(statName).surroundWithCircle(22f)
                    .apply { circle.color = ImageGetter.CHARCOAL;circle.color.a = 0.5f }
                group.addToCenter(largeImage)

                if (number > 5) {
                    val text = if (number < 10) number.tr() else "*"
                    val label = text.toLabel(
                        fontSize = 8,
                        fontColor = Color.WHITE,
                        alignment = Align.center
                    )
                    val amountGroup = label.surroundWithCircle(10f, true, ImageGetter.CHARCOAL)
                    label.y -= 0.5f
                    amountGroup.x = group.width - amountGroup.width * 3 / 4
                    amountGroup.y = -amountGroup.height / 4
                    group.addActor(amountGroup)
                }

                table.add(group)
            }
        }
        table.pack()
        return table
    }

    private companion object {
        /** Width of a digit's picture in heights */
        const val DIGIT_SHAPE = 60f / 84f
    }

    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
    override fun act(delta: Float) = super.act(delta)
}
