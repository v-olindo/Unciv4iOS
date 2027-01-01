package com.unciv.ui.screens.worldscreen.unit

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.InputListener
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.logic.map.mapunit.BusyWork
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.feel.Appear
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.pickerscreens.CityRenamePopup
import com.unciv.ui.screens.worldscreen.status.TurnCluster
import com.unciv.view.ForeignCityView
import com.unciv.view.MapUnitView
import com.unciv.view.SpyView
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 *  What is selected, on touch devices: one row that is as wide as what it says, in place of the framed [UnitTable].
 *  With nothing selected there is nothing at all. Everything else about a unit is one tap away, see [UnitDetailsPopup].
 *
 *  Rebuilt only when what it shows changes. See docs/ios-port/Selection-panel.md.
 */
internal class SelectionCard(private val unitTable: UnitTable) : Table() {
    companion object {
        /** A bit more than 44pt on a phone, either way up */
        const val rowHeight = 68f
        /** Visible width of the arrow and the cross. Their touch areas reach out to [rowHeight] */
        private const val buttonWidth = 50f
        /** With this the card stays about as wide as the action bar above it */
        private const val maxTextWidth = 240f
        private const val portraitSize = 34f
        private const val nameSize = 24
        private const val statSize = 16
        private const val gap = 12f
        /** A swipe this long goes to the next or the previous idle unit */
        private const val swipeDistance = 50f
    }

    private val worldScreen = unitTable.worldScreen

    /** A short piece of the second line */
    private data class Stat(val text: String, val color: Color? = null)

    private enum class Kind { None, OneUnit, ManyUnits, City, Spy }

    /** All that is on the card: it is rebuilt when this differs from last time */
    private data class Content(
        val kind: Kind = Kind.None,
        /** Who it is about, apart from what may change about them */
        val id: Any? = null,
        val title: String = "",
        val stats: List<Stat> = emptyList(),
        /** Words that go beside the name where there is room: what a named unit is, what it is doing */
        val notes: List<String> = emptyList(),
        val health: Int = 100,
        val promotions: List<String> = emptyList(),
        val statuses: List<Pair<String, Int>> = emptyList(),
        val spyRank: Int = 0,
        /** Idle units other than the selected one */
        val idle: Int = 0,
        val maxWidth: Float = 0f
    )

    private var content = Content()

    init {
        // A tap on the frame must not fall through to the map. With nothing selected it has no size.
        touchable = Touchable.enabled
        addSwipe()
        unitTable.keyShortcuts.add(KeyboardBinding.PrevIdleButton) { cycle(previous = true) }
        unitTable.keyShortcuts.add(KeyboardBinding.NextIdleButton) { cycle(previous = false) }
    }

    /** Call with every update of the world screen */
    fun update() {
        val new = read()
        if (new == content) return
        val isNewSubject = new.kind != content.kind || new.id != content.id
        content = new
        build()
        if (isNewSubject && new.kind != Kind.None) Appear.play(this)
    }

    //region What to show

    private fun read(): Content {
        val unit = unitTable.selectedUnit
        val city = unitTable.selectedCity
        val spy = unitTable.selectedSpy
        return when {
            unit != null && unitTable.selectedUnits.size > 1 -> Content(Kind.ManyUnits, unit.id,
                "{Units} (${unitTable.selectedUnits.size})".tr(), maxWidth = maxCardWidth())
            unit != null -> readUnit(unit)
            city != null -> readCity(city)
            spy != null -> readSpy(spy)
            else -> Content()
        }
    }

    private fun readUnit(unit: MapUnitView): Content {
        val baseUnit = unit.getBaseUnit()
        val mapUnit = unit.getUnit()
        val instanceName = mapUnit.instanceName
        val health = worldScreen.mapHolder.map3d?.heldUnitHealth(unit.id) ?: unit.unitHealth

        val stats = ArrayList<Stat>()
        if (health < 100) stats += Stat("$health%", healthColor(health))
        stats += Stat(Fonts.movement + unit.getMovementString())
        if (!unit.isCivilian()) stats += Stat(Fonts.strength + baseUnit.strength.tr())
        if (baseUnit.rangedStrength != 0) stats += Stat(Fonts.rangedStrength + baseUnit.rangedStrength.tr())
        if (baseUnit.isRanged()) stats += Stat(Fonts.range + unit.getRange().tr())
        if (baseUnit.religiousStrength > 0)
            stats += Stat("{Religious Strength} ${(baseUnit.religiousStrength - unit.religiousStrengthLost).tr()}".tr())
        if (!unit.isCivilian())
            stats += Stat("{XP} ${unit.getPromotions().XP.tr()}/${unit.getPromotions().xpForNextPromotion().tr()}".tr())
        val notes = ArrayList<String>()
        statusWord(unit)?.let { notes += it }
        // A named unit goes by its name, so what it is has to be said too
        if (instanceName != null) notes += unit.name.tr(hideIcons = true)

        return Content(
            Kind.OneUnit, unit.id,
            title = (instanceName ?: unit.name).tr(hideIcons = true),
            stats = stats,
            notes = notes,
            health = health,
            promotions = unit.getPromotions().getPromotions(true)
                .filterNot { it.hasUnique(UniqueType.NotShownOnWorldScreen) }.map { it.name }.toList(),
            statuses = unit.getStatusMap().values
                .filterNot { status -> status.uniques.any { it.type == UniqueType.NotShownOnWorldScreen } }
                .map { it.name to it.turnsLeft },
            idle = idleUnits().count { it.id != unit.id },
            maxWidth = maxCardWidth()
        )
    }

    /** What the unit is doing without being told again */
    internal fun statusWord(unit: MapUnitView): String? = when {
        // Work goes on whatever else the worker was told, so it is said first
        BusyWork.of(unit.getUnit())?.kind == BusyWork.Kind.Working -> BusyWork.of(unit.getUnit())!!.run {
            // "Building Remove Forest" is no English: those say what they are doing by themselves
            (if (improvement!!.startsWith(Constants.remove) || improvement == Constants.repair) improvement else "Building [$improvement]")
                .tr(hideIcons = true, hideStats = true) +
                if (turnsLeft > 0) " · ${turnsLeft.tr()} ${(if (turnsLeft == 1) "turn" else "turns").tr()}" else ""
        }
        unit.getUnit().isFortified() || unit.getUnit().isGuarding() -> {
            val percent = unit.getUnit().getFortificationTurns() * 20
            if (percent > 0) "{Fortified} +$percent%".tr() else "Fortified".tr()
        }
        unit.isSleeping() -> "Sleeping".tr()
        unit.isExploring() -> "Exploring".tr()
        unit.isAutomated() -> "Automated".tr()
        unit.isMoving() -> "Moving".tr()
        unit.isSetUpForSiege() -> "Set up".tr()
        unit.getUnit().isEmbarked() -> "Embarked".tr()
        else -> null
    }

    private fun readCity(city: ForeignCityView): Content {
        // While the attacks of the others are being shown, the map holds back what is still to come. This card must not tell it either.
        val held = worldScreen.mapHolder.tileGroups[city.getCenterTile()]?.layerCityButton
        val health = held?.heldHealth ?: city.getHealth()
        val stats = ArrayList<Stat>()
        if (health < city.getMaxHealth()) stats += Stat("$health/${city.getMaxHealth()}", healthColor(health * 100 / city.getMaxHealth()))
        stats += Stat(Fonts.strength + (held?.heldStrength ?: city.getDefendingStrength()).tr())
        stats += Stat(Fonts.rangedStrength + (held?.heldBombardStrength ?: city.getAttackingStrength()).tr())
        if (city.tryGetCityView() != null) {
            val constructions = city.getCity().cityConstructions
            val name = constructions.currentConstructionName()
            if (name.isNotEmpty()) {
                val turns = if (constructions.getCurrentConstruction() is com.unciv.models.ruleset.PerpetualConstruction) ""
                    else " ${constructions.turnsToConstruction(name).tr()}${Fonts.turn}"
                stats += Stat(name.tr(hideIcons = true) + turns, mutedColor())
            }
        }
        return Content(Kind.City, city.location, title = city.name.tr(hideIcons = true), stats = stats, maxWidth = maxCardWidth())
    }

    private fun readSpy(spy: SpyView) = Content(Kind.Spy, spy.name, title = spy.name.tr(hideIcons = true),
        spyRank = spy.getEffectiveRank(), maxWidth = maxCardWidth())

    private fun healthColor(percent: Int): Color = when {
        percent > 66 -> Color.GREEN
        percent > 33 -> Color.ORANGE
        else -> Color.RED
    }

    /** In portrait the turn button is on the same row */
    private fun maxCardWidth(): Float {
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        return if (worldScreen.stage.height > worldScreen.stage.width) safeArea.width - TurnCluster.width - 12f
        else safeArea.width / 2
    }

    //endregion
    //region Drawing it

    private fun build() {
        clearChildren()
        background = null
        setSize(0f, 0f)
        if (content.kind == Kind.None) return
        background = BaseScreen.skinStrings.getUiBackground("WorldScreen/UnitTable", BaseScreen.skinStrings.roundedEdgeRectangleMidShape)

        val hasArrow = content.kind == Kind.OneUnit && content.idle > 0
        val textRoom = min(maxTextWidth, content.maxWidth - buttonWidth - (if (hasArrow) buttonWidth else gap) -
            (if (content.kind == Kind.City) buttonWidth / 2 else portraitSize + 10f) - 12f)

        if (hasArrow) add(getNextButton()).size(buttonWidth, rowHeight)
        else add().width(gap)

        val body = Table()
        body.touchable = Touchable.enabled
        if (content.kind != Kind.City) body.add(getPortrait()).size(portraitSize).padRight(10f)
        val text = getText(textRoom)
        body.add(text).left()
        // Says that a tap leads into the city
        if (content.kind == Kind.City) body.add(ImageGetter.getImage("OtherIcons/ForwardArrow").apply { color = headingColor() })
            .size(18f).padLeft(14f)
        body.onClick { openSelected() }
        body.onRightClick { renameSelected() }
        // A long translation or a large font takes a third line: the card grows rather than let it stick out
        add(body).height(max(rowHeight, text.prefHeight + 20f)).left()

        add(getCloseButton()).size(buttonWidth, rowHeight)
        // The frame's own padding would add a quarter to the height
        pad(0f, 2f, 0f, 2f)
        pack()
    }

    private fun mutedColor() = BaseScreen.skinStrings.getNamedColor("text-muted", Color.LIGHT_GRAY)

    private fun headingColor() = BaseScreen.skinStrings.getNamedColor("brass-200", Color.WHITE)

    private fun getPortrait(): Actor = when (content.kind) {
        Kind.Spy -> ImageGetter.getImage("OtherIcons/Spy_White")
        // The icon brings its own health bar
        else -> Table().apply { unitTable.selectedUnit?.let { add(UnitIconGroup(it, 30f, showWorkTurns = false)) } }
    }

    /** Name on top, numbers below it. The rest goes beside the name, or after the numbers where that is full */
    private fun getText(room: Float): Table {
        val name = content.title.toLabel(headingColor(), nameSize, hideIcons = true)
        if (name.prefWidth > room) name.setFontScale(name.fontScaleX * 0.8f)
        val isTooLong = name.prefWidth > room
        if (isTooLong) name.setEllipsis(true)
        val nameLine = Table()
        val cell = nameLine.add(name)
        if (isTooLong) cell.width(room).minWidth(0f)
        var nameUsed = if (isTooLong) room else name.prefWidth

        val numbers = FlowRows(room)
        for (stat in content.stats) {
            val label: Label = stat.text.toLabel(stat.color ?: Color.WHITE, statSize, hideIcons = true)
            numbers.add(label, label.prefWidth, 8f)
        }

        fun extra(piece: Actor, width: Float) {
            if (nameUsed + 8f + width > room) return numbers.add(piece, width, 6f)
            nameLine.add(piece).padLeft(8f)
            nameUsed += 8f + width
        }
        for (note in content.notes) {
            val label = note.toLabel(mutedColor(), statSize, hideIcons = true)
            extra(label, label.prefWidth)
        }
        for (promotion in content.promotions)
            extra(Table().apply { add(ImageGetter.getPromotionPortrait(promotion, 18f)).size(18f) }, 18f)
        for ((status, turns) in content.statuses) {
            val group = Table()
            group.add(ImageGetter.getPromotionPortrait(status, 18f)).size(18f)
            group.add("$turns${Fonts.turn}".toLabel(fontSize = 13))
            group.pack()
            extra(group, group.width)
        }
        if (content.spyRank > 0) {
            val color = when (content.spyRank) {
                1 -> Color.BROWN
                2 -> Color.LIGHT_GRAY
                else -> Color.GOLD
            }
            repeat(content.spyRank) {
                val star = ImageGetter.getImage("OtherIcons/Star")
                star.color = color
                numbers.add(Table().apply { add(star).size(16f) }, 16f, 2f)
            }
        }

        val text = Table()
        text.defaults().left()
        text.add(nameLine).row()
        for (line in numbers.rows) text.add(line).row()
        return text
    }

    /** Pieces side by side, onto a further row where the next one would be too wide */
    private class FlowRows(private val room: Float) {
        val rows = ArrayList<Table>()
        private var used = 0f
        fun add(piece: Actor, width: Float, padRight: Float) {
            if (rows.isEmpty() || used > 0f && used + width > room) {
                rows.add(Table())
                used = 0f
            }
            rows.last().add(piece).padRight(padRight)
            used += width + padRight
        }
    }

    /** As narrow as it looks, but a finger beside it, away from the card's text, still counts */
    private class CardButton(private val reachLeft: Float, private val reachRight: Float) : Table() {
        init { touchable = Touchable.enabled }
        override fun hit(x: Float, y: Float, touchable: Boolean): Actor? {
            super.hit(x, y, touchable)?.let { return it }
            if (!isVisible || touchable && this.touchable != Touchable.enabled) return null
            return if (x >= -reachLeft && x < width + reachRight && y >= 0f && y < height) this else null
        }
    }

    private fun getNextButton(): Actor {
        val button = CardButton(rowHeight - buttonWidth, 0f)
        val arrow = ImageGetter.getImage("OtherIcons/BackArrow")
        arrow.setSize(20f, 20f)
        arrow.setOrigin(Align.center)
        arrow.rotation = 180f
        button.add(arrow).size(20f).row()
        // How many more are waiting
        button.add(content.idle.tr().toLabel(headingColor(), 14)).padTop(2f)
        button.onActivation { cycle(previous = false) }
        button.onRightClick { cycle(previous = true) }
        return button
    }

    private fun getCloseButton(): Actor {
        val button = CardButton(0f, rowHeight - buttonWidth)
        button.add(ImageGetter.getImage("OtherIcons/Close").apply { color.a = 0.8f }).size(20f)
        button.onActivation {
            worldScreen.mapHolder.clearMovementOffer()
            unitTable.selectUnit()
            worldScreen.selectionChanged()
        }
        return button
    }

    //endregion
    //region What taps do

    private fun openSelected() {
        val unit = unitTable.selectedUnit
        val city = unitTable.selectedCity
        when {
            unit != null && unitTable.selectedUnits.size == 1 -> UnitDetailsPopup(worldScreen, unit, statusWord(unit)).open()
            city != null -> {
                val cityView = city.tryGetCityView() ?: return
                worldScreen.game.pushScreen { CityScreen(cityView) }
            }
            else -> unitTable.centerOnSelection()
        }
    }

    private fun renameSelected() {
        if (!worldScreen.canChangeState) return
        val unit = unitTable.selectedUnit
        val city = unitTable.selectedCity
        when {
            unit != null && unitTable.selectedUnits.size == 1 -> renameUnit(worldScreen, unit)
            city != null -> {
                val cityView = city.tryGetCityView() ?: return
                CityRenamePopup(screen = worldScreen, cityView = cityView, actionOnClose = { worldScreen.shouldUpdate = true })
            }
        }
    }

    private fun idleUnits() = worldScreen.selectedGameView.civView.getUnits().filter { it.isIdle() }.toList()

    private fun cycle(previous: Boolean) {
        if (unitTable.selectedUnit == null || idleUnits().isEmpty()) return
        IdleUnitButton.select(unitTable, worldScreen.mapHolder, previous)
    }

    /** Sideways over the card: left for the next idle unit, right for the previous one */
    private fun addSwipe() = addListener(object : InputListener() {
        private val start = Vector2()
        private var isSwiped = false
        override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int): Boolean {
            // In stage coordinates, as the card is rebuilt under the finger
            start.set(event.stageX, event.stageY)
            isSwiped = false
            return pointer == 0
        }
        override fun touchDragged(event: InputEvent, x: Float, y: Float, pointer: Int) {
            val dx = event.stageX - start.x
            if (isSwiped || pointer != 0 || abs(dx) < max(swipeDistance, 2 * abs(event.stageY - start.y))) return
            isSwiped = true
            // What lay under the finger must not take this as a tap
            event.stage.cancelTouchFocusExcept(this, this@SelectionCard)
            cycle(previous = dx > 0)
        }
    })

    //endregion
}
