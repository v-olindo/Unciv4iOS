package com.unciv.ui.screens.worldscreen.topbar

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.tile.ResourceType
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.MayaCalendar
import com.unciv.ui.components.YearTextUtil
import com.unciv.ui.components.extensions.colorFromRGB
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toStringSigned
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.feel.StatMemory
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.screens.overviewscreen.EmpireOverviewCategories
import com.unciv.ui.screens.pickerscreens.policytree.PolicyTreeScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.ui.screens.victoryscreen.VictoryScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.mainmenu.WorldScreenMenuPopup
import kotlin.math.ceil
import kotlin.math.roundToInt

/**
 * The [WorldScreenTopBar] content for phone-sized screens: one row with the key yields in large type,
 * every entry at least [touchSize] high, plus an expandable row for everything else.
 *
 * On portrait screens the yields get a row of their own.
 *
 * With [isFloating] there is no bar: the same entries sit on pills of their own, and the map shows between them.
 */
internal class WorldScreenTopBarCompact(private val worldScreen: WorldScreen) : Table(BaseScreen.skin) {

    private companion object {
        /** 44pt in stage units: an iPhone in landscape shows 600 units on ~372pt of safe height */
        const val touchSize = 72f
        const val valueFontSize = 30
        const val detailFontSize = 22
        const val iconSize = 32f
        const val entryPad = 8f
        /** Floating: a pill, a little over 44pt. With the space above it the row is as high as the bar, so nothing below moves. */
        const val pillHeight = 68f
        const val pillTop = touchSize - pillHeight
        const val pillGap = 8f
        const val pillPad = 6f
        /** How small the figures get before they take a second row, upright */
        val yieldSizes = floatArrayOf(1f, 0.92f, 0.85f, 0.78f, 0.72f)

        val goldColor = colorFromRGB(225, 217, 71)
        val scienceColor = colorFromRGB(120, 190, 205)
        val cultureColor = colorFromRGB(225, 120, 225)
        val faithColor = colorFromRGB(168, 196, 241)
        val happinessColor get() = ThemeStyles.goodColor(colorFromRGB(92, 194, 77))
        val malcontentColor get() = ThemeStyles.badColor(colorFromRGB(239, 83, 80))

        /** Remembered for the duration of one app run */
        var isExpanded = false

        val statMemory = StatMemory()
    }

    /** Takes no room: it sits on a corner of the menu button */
    private val taskDot = ImageGetter.getCircle(BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD), 14f)
        .apply { isVisible = false; touchable = Touchable.disabled }

    fun showTaskDot(isShown: Boolean) {
        taskDot.isVisible = isShown
    }

    val isFloating = GUI.isTouchPlatform && worldScreen.game.settings.floatingTopBar
    /** At least this high and wide is every entry */
    private val entrySize = if (isFloating) pillHeight else touchSize

    init {
        if (isFloating) touchable = Touchable.childrenOnly // Between the pills is the map
        else {
            background = BaseScreen.skinStrings.getUiBackground(
                "WorldScreen/TopBar/StatsTable",
                tintColor = BaseScreen.skinStrings.skinConfig.baseColor.darken(0.5f)
            )
            touchable = Touchable.enabled  // Don't let taps between entries fall through to the map
        }
    }

    /** @param insetLeft, insetTop, insetRight Unsafe screen areas, in stage units */
    fun update(civInfo: Civilization, insetLeft: Float, insetTop: Float, insetRight: Float, isHeld: Boolean = false) {
        clear()
        pad(insetTop, insetLeft, 0f, insetRight)
        val availableWidth = worldScreen.stage.width - insetLeft - insetRight
        if (isFloating) return addPills(civInfo, isHeld, availableWidth)
        val yields = if (!worldScreen.isNarrowerThan4to3()) getYields(civInfo, isHeld).entries
            else fitInOneRow(civInfo, isHeld, availableWidth).entries

        val mainRow = Table()
        mainRow.add(getMenuEntry())
        mainRow.add(getCivEntry(civInfo))
        mainRow.add().growX()
        if (!worldScreen.isNarrowerThan4to3()) for (entry in yields) mainRow.add(entry)
        mainRow.add().growX()
        mainRow.add(getExpandEntry(civInfo))
        if (civInfo.stats.getUnitSupplyDeficit() > 0) mainRow.add(getSupplyWarning())
        mainRow.add(getOverviewEntry())
        add(mainRow).width(availableWidth).row()

        if (worldScreen.isNarrowerThan4to3())
            add(flow(yields, availableWidth)).width(availableWidth).row()
        if (isExpanded)
            add(flow(getDetails(civInfo), availableWidth)).width(availableWidth).padBottom(4f).row()
    }

    //region Floating

    private fun addPills(civInfo: Civilization, isHeld: Boolean, availableWidth: Float) {
        val left = Table()
        left.add(pill(getMenuEntry(), sidePad = 0f)).padRight(pillGap)
        left.add(pill(getCivEntry(civInfo), sidePad = 0f))

        val right = Table()
        val turn = arrayListOf(getExpandEntry(civInfo))
        if (civInfo.stats.getUnitSupplyDeficit() > 0) turn.add(getSupplyWarning())
        right.add(pill(*turn.toTypedArray())).padRight(pillGap)
        right.add(pill(getOverviewEntry()))

        // Between the two groups if they fit there, also with the long numbers of a late game. Else below them.
        val betweenRoom = availableWidth - left.prefWidth - right.prefWidth - 4 * pillGap - 2 * pillPad
        val rowRoom = availableWidth - 2 * pillGap - 2 * pillPad
        val isUpright = worldScreen.isNarrowerThan4to3()
        val yields = fitInOneRow(civInfo, isHeld, if (isUpright) rowRoom else betweenRoom)
        val isBetween = !isUpright && yields.width <= betweenRoom

        val row = Table()
        row.add(left).padLeft(pillGap)
        row.add().growX()
        if (isBetween) row.add(pill(*yields.entries.toTypedArray()))
        row.add().growX()
        row.add(right).padRight(pillGap)
        add(row).width(availableWidth).padTop(pillTop).row()

        if (!isBetween) add(pill(flow(yields.entries, rowRoom))).padTop(pillGap).row()
        if (isExpanded) add(pill(flow(getDetails(civInfo), rowRoom))).padTop(pillGap).row()
    }

    /** A dark chip with a brass rim, like the buttons on the map. It takes the taps on it, the map none. */
    private fun pill(vararg content: Actor, sidePad: Float = pillPad) = Table().apply {
        val strings = BaseScreen.skinStrings
        background = strings.getUiBackground("WorldScreen/Minimap/LensChip",
            strings.roundedEdgeRectangleSmallShape, strings.skinConfig.baseColor.darken(0.5f))
        pad(0f, sidePad, 0f, sidePad)
        for (actor in content) add(actor).minHeight(pillHeight)
        touchable = Touchable.enabled
    }

    //endregion
    //region Entries

    private fun entry(vararg content: Actor, scale: Float = 1f, action: (() -> Unit)? = null) = Table().apply {
        defaults().pad(0f, 2f, 0f, 2f)
        pad(0f, entryPad * scale, 0f, entryPad * scale)
        for (actor in content) {
            if (actor is com.badlogic.gdx.scenes.scene2d.ui.Image) add(actor).size(iconSize * scale)
            else add(actor)
        }
        touchable = Touchable.enabled
        if (action != null) onClick(action = action)
    }.sizedForTouch()

    private fun Table.sizedForTouch() = Table().also { wrapper ->
        wrapper.add(this).grow().minSize(entrySize)
    }

    private fun value(text: String, color: Color = Color.WHITE, scale: Float = 1f) =
        text.toLabel(color, (valueFontSize * scale).roundToInt())
    private fun detail(text: String, color: Color = Color.WHITE, scale: Float = 1f) =
        text.toLabel(color, (detailFontSize * scale).roundToInt())

    /** @param width What the entries need once the numbers have counted up */
    private class Yields(val entries: List<Actor>, val width: Float)

    /** Upright the four yields belong in one row, also late in a game when the numbers are long */
    private fun fitInOneRow(civInfo: Civilization, isHeld: Boolean, width: Float): Yields {
        var yields = getYields(civInfo, isHeld, yieldSizes[0])
        for (scale in yieldSizes.drop(1)) {
            if (yields.width <= width) break
            yields = getYields(civInfo, isHeld, scale) // Nothing has counted yet, so building anew loses nothing
        }
        return yields
    }

    private fun rate(value: Float) =
        if (value.roundToInt() == 0) "±0" else value.roundToInt().toStringSigned()

    private fun flow(entries: List<Actor>, maxWidth: Float): Table {
        val result = Table()
        var row = Table()
        var rowWidth = 0f
        for (actor in entries) {
            val width = (actor as Table).prefWidth
            if (row.hasChildren() && rowWidth + width > maxWidth) {
                result.add(row).row()
                row = Table()
                rowWidth = 0f
            }
            row.add(actor)
            rowWidth += width
        }
        if (row.hasChildren()) result.add(row).row()
        return result
    }

    private fun getMenuEntry(): Actor {
        val icon = ImageGetter.getImage("OtherIcons/MenuIcon")
        val result = entry(icon)
        taskDot.setPosition(entrySize - 20f, entrySize - 24f)
        result.addActor(taskDot)
        result.name = "unciv.menu" // for the UI tests on iOS
        result.onActivation(binding = KeyboardBinding.Menu) { WorldScreenMenuPopup(worldScreen) }
        result.onRightClick { WorldScreenMenuPopup(worldScreen, true) }
        return result
    }

    private fun getCivEntry(civInfo: Civilization): Actor {
        val result = Table()
        result.add(ImageGetter.getNationPortrait(civInfo.nation, 40f)).size(40f)
        result.touchable = Touchable.enabled
        result.onClick { worldScreen.openCivilopedia(civInfo.nation.makeLink()) }
        return result.sizedForTouch()
    }

    private fun openOverview(category: EmpireOverviewCategories) = { worldScreen.openEmpireOverview(category) }

    private fun openPolicies() {
        if (worldScreen.gameInfo.ruleset.policyBranches.isEmpty()) return
        worldScreen.game.pushScreen { PolicyTreeScreen.create(worldScreen.selectedCiv, worldScreen.canChangeState) }
    }

    /** @param isHeld Fights are still to be shown: the numbers stay as the player last saw them until then */
    private fun getYields(civInfo: Civilization, isHeld: Boolean, scale: Float = 1f): Yields {
        val nextTurn = civInfo.stats.statsForNextTurn
        statMemory.startGame(StatMemory.keyOf(civInfo))
        fun toShow(name: String, amount: Int) = if (isHeld) statMemory.seen(name) ?: amount else amount
        val happiness = toShow("Happiness", civInfo.getHappiness())
        val happinessIcon = if (happiness < 0) "Malcontent" else "Happiness"
        val goldRate = toShow("GoldRate", nextTurn.gold.roundToInt())
        if (!isHeld) statMemory.remember("GoldRate", goldRate)
        var stillToGrow = 0f
        fun stat(name: String, iconName: String, amount: Int, color: Color, format: (Int) -> String,
                 vararg more: Actor, action: () -> Unit): Actor {
            val icon = ImageGetter.getStatIcon(iconName)
            val label = value(format(toShow(name, amount)), color, scale)
            if (!isHeld) statMemory.show(name, amount, label, icon, format)
            // A count starts from the old number: room for the new one is asked for at once
            val counting = label.text.toString()
            val width = label.prefWidth
            if (!isHeld) {
                label.setText(format(amount))
                stillToGrow += (label.prefWidth - width).coerceAtLeast(0f)
                label.setText(counting)
            }
            return entry(icon, label, *more, scale = scale, action = action)
        }
        val entries = listOf(
            stat("Gold", "Gold", civInfo.gold, goldColor, { it.tr() }, detail(rate(goldRate.toFloat()), goldColor, scale),
                action = openOverview(EmpireOverviewCategories.Stats)),
            stat("Science", "Science", nextTurn.science.roundToInt(), scienceColor, { rate(it.toFloat()) }) {
                worldScreen.game.pushScreen { TechTreeScreen.create(worldScreen.selectedCiv) }
            },
            stat("Happiness", happinessIcon, civInfo.getHappiness(), if (happiness < 0) malcontentColor else happinessColor,
                { it.tr() }, action = openOverview(EmpireOverviewCategories.Resources)),
            stat("Culture", "Culture", nextTurn.culture.roundToInt(), cultureColor, { rate(it.toFloat()) },
                action = ::openPolicies),
        )
        return Yields(entries, stillToGrow + entries.sumOf { (it as Table).prefWidth.toDouble() }.toFloat())
    }

    private fun getExpandEntry(civInfo: Civilization): Actor {
        val arrow = ImageGetter.getImage("OtherIcons/BackArrow")
        arrow.setSize(18f, 18f)
        arrow.setOrigin(Align.center)
        arrow.rotation = if (isExpanded) -90f else 90f  // points up when expanded, else down
        val result = Table()
        result.add(value(Fonts.turn + "\u2009" + civInfo.gameInfo.turns.tr())).padRight(8f)
        result.add(arrow).size(18f)
        result.pad(0f, entryPad, 0f, entryPad)
        result.touchable = Touchable.enabled
        result.onClick {
            isExpanded = !isExpanded
            worldScreen.panelsChanged()
        }
        return result.sizedForTouch()
    }

    private fun getSupplyWarning(): Actor {
        val image = ImageGetter.getImage("OtherIcons/ExclamationMark").apply { color = Color.FIREBRICK }
        return entry(image, action = openOverview(EmpireOverviewCategories.Units))
    }

    private fun getOverviewEntry(): Actor {
        // Floating, the pill is the button: a framed one inside it would be a frame in a frame
        if (isFloating) return entry(detail("Overview".tr())).apply {
            touchable = Touchable.enabled
            onActivation(binding = KeyboardBinding.EmpireOverview) { worldScreen.openEmpireOverview() }
        }
        val button = "Overview".toTextButton()
        button.onActivation(binding = KeyboardBinding.EmpireOverview) { worldScreen.openEmpireOverview() }
        val result = Table()
        result.add(button).height(touchSize).pad(0f, entryPad, 0f, entryPad)
        return result.sizedForTouch()
    }

    private fun getDetails(civInfo: Civilization): List<Actor> {
        val gameInfo = civInfo.gameInfo
        val nextTurn = civInfo.stats.statsForNextTurn
        val result = mutableListOf<Actor>()

        val year = YearTextUtil.toYearText(gameInfo.getYear(), civInfo.isLongCountDisplay())
        result += entry(detail(year)) {
            if (worldScreen.selectedCiv.isLongCountDisplay())
                MayaCalendar.openPopup(worldScreen, worldScreen.selectedCiv, gameInfo.getYear())
            else worldScreen.game.pushScreen { VictoryScreen(worldScreen) }
        }

        result += entry(detail(civInfo.tech.era.name)) {
            worldScreen.game.pushScreen { TechTreeScreen.create(worldScreen.selectedCiv) }
        }

        if (gameInfo.isReligionEnabled())
            result += entry(
                ImageGetter.getStatIcon("Faith"),
                detail("${civInfo.religionManager.storedFaith.tr()} (${rate(nextTurn.faith)})", faithColor),
                action = openOverview(EmpireOverviewCategories.Religion)
            )

        val goldenAges = civInfo.goldenAges
        val goldenAgeText =
            if (goldenAges.isGoldenAge()) "{GOLDEN AGE}(${goldenAges.turnsLeftForCurrentGoldenAge})".tr()
            else "${goldenAges.storedHappiness.tr()}/${goldenAges.happinessRequiredForNextGoldenAge().tr()}"
        result += entry(
            ImageGetter.getStatIcon("Happiness"), detail(goldenAgeText, happinessColor),
            action = openOverview(EmpireOverviewCategories.Resources)
        )

        // Float division by zero gives infinity, not an exception
        val turnsToPolicy = (civInfo.policies.getCultureNeededForNextPolicy() - civInfo.policies.storedCulture) / nextTurn.culture
        val policyText = when {
            turnsToPolicy <= 0f -> "(!)"
            nextTurn.culture <= 0 -> Fonts.infinity.toString()
            else -> Fonts.turn + "\u2009" + ceil(turnsToPolicy).toInt().tr()
        }
        result += entry(ImageGetter.getStatIcon("Culture"), detail(policyText, cultureColor), action = ::openPolicies)

        val amounts = civInfo.getCivResourcesByName()
        for (resource in gameInfo.ruleset.tileResources.values) {
            if (resource.resourceType != ResourceType.Strategic || resource.isCityWide) continue
            if (resource.hasUnique(UniqueType.NotShownOnWorldScreen, civInfo.state)) continue
            val amount = amounts[resource.name] ?: 0
            if (!civInfo.canSeeResource(resource) && amount == 0) continue
            val content = Table()
            content.add(ImageGetter.getResourcePortrait(resource.name, iconSize)).size(iconSize).padRight(4f)
            content.add(detail(amount.tr()))
            result += entry(content, action = openOverview(EmpireOverviewCategories.Resources))
        }
        return result
    }
    //endregion
}
