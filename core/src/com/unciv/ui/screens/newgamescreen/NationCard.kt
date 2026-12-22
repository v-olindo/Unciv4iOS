package com.unciv.ui.screens.newgamescreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.models.ruleset.Ruleset
import com.unciv.models.ruleset.nation.Nation
import com.unciv.models.ruleset.unique.Unique
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen

/**
 *  One civilization of the [QuickSetupScreen]: who leads it and what makes it special.
 *
 *  @param nation `null` for the "Random" card
 */
internal class NationCard(
    val nation: Nation?,
    private val ruleset: Ruleset,
    private val cardWidth: Float,
) : Table() {
    private companion object {
        const val emblemSize = 84f
        const val iconSize = 44f
        const val inner = 12f
    }

    private val textWidth = cardWidth - 2 * inner

    var isSelected = false
        set(value) {
            field = value
            setSelectedBackground()
        }

    init {
        touchable = Touchable.enabled
        top()
        pad(4f)
        setSelectedBackground()
        add(header()).growX().row()
        if (nation == null) addText("A civilization is picked for you when the game starts.".tr(), Color.LIGHT_GRAY)
        else {
            addAbility(nation)
            addUniques(nation)
        }
    }

    private fun setSelectedBackground() {
        // Two calls with literal paths, or UiElementDocsWriter does not list them
        val skinStrings = BaseScreen.skinStrings
        background =
            if (isSelected) skinStrings.getUiBackground("NewGameScreen/QuickSetup/CardSelected", tintColor = Color(0.25f, 0.5f, 0.55f, 1f))
            else skinStrings.getUiBackground("NewGameScreen/QuickSetup/Card", tintColor = Color(0.1f, 0.16f, 0.2f, 1f))
    }

    /**
     *  The picture identifying the civilization. There is no leader art yet: this is the emblem, and
     *  the place to return a portrait once there is one.
     */
    private fun leaderArt(): Actor =
        if (nation == null) ImageGetter.getRandomNationPortrait(emblemSize)
        else ImageGetter.getNationPortrait(nation, emblemSize)

    private fun header(): Table {
        val header = Table()
        val outer = nation?.getOuterColor()
        val textColor = nation?.getInnerColor()?.cpy() ?: Color.WHITE
        header.background = ImageGetter.getWhiteDotDrawable()
            .tint(outer?.cpy() ?: Color(0.2f, 0.2f, 0.25f, 1f))
        header.pad(inner)
        header.add(leaderArt()).size(emblemSize).row()
        val title = if (nation == null) Constants.random.tr() else nation.leaderName.tr(hideIcons = true)
        header.add(title.toLabel(textColor, 26, Align.center, true).apply { wrap = true }).width(textWidth).row()
        if (nation != null)
            header.add(nation.name.toLabel(textColor, 18, Align.center, true)).row()
        return header
    }

    private fun addText(text: String, color: Color = Color.WHITE, fontSize: Int = 18) {
        val label = text.toLabel(color, fontSize, Align.center)
        label.wrap = true
        add(label).width(textWidth).pad(6f, inner, 2f, inner).row()
    }

    private fun addAbility(nation: Nation) {
        if (nation.uniqueName.isNotEmpty())
            addText(nation.uniqueName.tr(), BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD), 22)
        val text = if (nation.uniqueText.isNotEmpty()) nation.uniqueText.tr()
            else nation.uniqueObjects.filterNot(Unique::isHiddenToUsers).joinToString("\n") { it.getDisplayText().tr() }
        if (text.isNotEmpty()) addText(text)
    }

    private fun addUniques(nation: Nation) {
        fun isOwn(uniqueTo: String?) = uniqueTo != null && nation.matchesFilter(uniqueTo)
        for (unit in ruleset.units.values.filter { isOwn(it.uniqueTo) })
            addUnique(ImageGetter.getConstructionPortrait(unit.name, iconSize), unit.name, unit.replaces)
        for (building in ruleset.buildings.values.filter { isOwn(it.uniqueTo) })
            addUnique(ImageGetter.getConstructionPortrait(building.name, iconSize), building.name, building.replaces)
        for (improvement in ruleset.tileImprovements.values.filter { isOwn(it.uniqueTo) })
            addUnique(ImageGetter.getImprovementPortrait(improvement.name, iconSize), improvement.name, null)
    }

    private fun addUnique(icon: Actor, name: String, replaces: String?) {
        val names = Table().apply { defaults().left() }
        val nameWidth = textWidth - iconSize - 8f
        names.add(name.toLabel(fontSize = 20, hideIcons = true).apply { wrap = true }).width(nameWidth).row()
        if (replaces != null)
            names.add("Replaces [$replaces]".toLabel(Color.LIGHT_GRAY, 16, hideIcons = true)
                .apply { wrap = true }).width(nameWidth)
        val row = Table()
        row.add(icon).size(iconSize).padRight(8f)
        row.add(names)
        add(row).left().pad(6f, inner, 2f, inner).row()
    }
}
