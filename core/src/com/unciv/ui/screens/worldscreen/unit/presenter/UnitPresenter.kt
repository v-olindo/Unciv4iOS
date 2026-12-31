package com.unciv.ui.screens.worldscreen.unit.presenter

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.ui.components.input.onRightClick
import com.unciv.GUI
import com.badlogic.gdx.utils.Align
import com.unciv.logic.map.HexCoord
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.pickerscreens.PromotionPickerScreen
import com.unciv.ui.screens.pickerscreens.UnitRenamePopup
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.unit.StatSlots
import com.unciv.ui.screens.worldscreen.unit.UnitTable
import com.unciv.view.MapUnitView
import yairm210.purity.annotations.Readonly

class UnitPresenter(private val unitTable: UnitTable, private val worldScreen: WorldScreen) : UnitTable.Presenter {

    val selectedUnit : MapUnitView?
        get() = selectedUnits.firstOrNull()

    /** This is in preparation for multi-select and multi-move  */
    val selectedUnits = ArrayList<MapUnitView>()

    // Whether the (first) selected unit is in unit-swapping mode
    var selectedUnitIsSwapping = false

    // Whether the (first) selected unit is in road-connecting mode
    var selectedUnitIsConnectingRoad = false

    override val position: HexCoord?
        get() = selectedUnit?.getTile()?.position()

    fun selectUnit(unitView: MapUnitView? = null, append: Boolean = false) {
        if (!append) selectedUnits.clear()
        if (unitView != null) {
            selectedUnits.add(unitView)
            if (unitView.isPreparingParadrop() || unitView.isPreparingAirSweep())
                unitView.tryResetAction()
        }
        selectedUnitIsSwapping = false
        selectedUnitIsConnectingRoad = false
    }

    override fun update() {
        val unit = selectedUnit ?: return
        // The unit that was selected, was captured. It exists but is no longer ours.
        val civView = worldScreen.selectedGameView.civView
        val captured = unit.civ() != civView && !civView.isSpectator()
        // The unit that was there no longer exists
        val disappeared = unit.hasDisappeared()
        if (captured || disappeared) {
            unitTable.selectUnit()
            worldScreen.shouldUpdate = true
            return
        }
        // The compact card reads the unit for itself
        if (unitTable.isCompact) return

        // set texts - this is valid even when it's the same unit, because movement points and health change
        // single selected unit
        if (selectedUnits.size == 1) with(unitTable) {
            separator.isVisible = true
            nameLabelText = buildNameLabelText(unit)
            unitNameLabel.clearListeners()
            fun rename() {
                if (!worldScreen.canChangeState) return
                UnitRenamePopup(
                    screen = worldScreen,
                    unit = unit.getUnit(),
                    actionOnClose = {
                        unitNameLabel.setText(buildNameLabelText(unit))
                        shouldUpdate = true
                    }
                )
            }
            // A finger that meant an arrow must not open the keyboard: hold the name to rename
            if (GUI.isTouchPlatform) unitNameLabel.onRightClick { rename() }
            else unitNameLabel.onClick { rename() }

            descriptionTable.clear()
            fillStats(unit)

            if (unit.getPromotions().promotions.size != promotionsTable.children.size) // The unit has been promoted! Reload promotions!
                shouldUpdate = true
        } else with(unitTable) { // multiple selected units
            nameLabelText = ""
            descriptionTable.clear()
        }
    }

    private fun UnitTable.fillStats(unit: MapUnitView) {
        // On a phone the panel has to fit beside the turn button, a desktop has room for one line
        val slots = StatSlots(descriptionTable, if (GUI.isTouchPlatform) statsWidth() else Float.MAX_VALUE)
        val baseUnit = unit.getBaseUnit()

        fun stat(text: String) = slots.add(text.toLabel())
        fun iconStat(icon: String, value: String) = slots.add(Table().apply {
            add(ImageGetter.getStatIcon(icon)).size(20f).padRight(2f)
            add(value.toLabel())
        }, if (value.length > 3) 2 else 1) // "1,000" does not fit one slot

        if (shownHealth(unit) < 100 && GUI.isTouchPlatform) {
            val color = if (shownHealth(unit) > 66) Color.GREEN else if (shownHealth(unit) > 33) Color.ORANGE else Color.RED
            slots.add(Table().apply {
                add(ImageGetter.getHealthBar(shownHealth(unit).toFloat(), 100f, 64f, 10f)).padRight(8f)
                add(shownHealth(unit).tr().toLabel(color))
            }, 2)
        }
        stat(Fonts.movement + unit.getMovementString())

        if (!unit.isCivilian()) stat(Fonts.strength + baseUnit.strength.tr())
        if (baseUnit.rangedStrength != 0) stat(Fonts.rangedStrength + baseUnit.rangedStrength.tr())
        if (baseUnit.isRanged()) stat(Fonts.range + unit.getRange().tr())

        val interceptionRange = unit.getInterceptionRange()
        if (interceptionRange > 0) iconStat("InterceptRange", interceptionRange.tr())

        if (!unit.isCivilian()) {
            val xp = unit.getPromotions().XP.tr() + "/" + unit.getPromotions().xpForNextPromotion().tr()
            slots.add("{XP} $xp".toLabel().apply {
                onClick {
                    if (selectedUnit == null) return@onClick
                    worldScreen.game.pushScreen{ PromotionPickerScreen(unit.getUnit()) }
                }
            }, 2)
        }

        if (baseUnit.religiousStrength > 0)
            iconStat("ReligiousStrength", (baseUnit.religiousStrength - unit.religiousStrengthLost).tr())
    }

    override fun updateWhenNeeded() {
        val unit = selectedUnit ?: return
        // single selected unit
        if (selectedUnits.size == 1) with(unitTable) {

            unitIconHolder.add(UnitIconGroup(unit, 30f)).pad(5f)

            for (promotion in unit.getPromotions().getPromotions(true))
                if (!promotion.hasUnique(UniqueType.NotShownOnWorldScreen))
                    promotionsTable.add(ImageGetter.getPromotionPortrait(promotion.name, 20f))
                        .padBottom(2f)

            for (status in unit.getStatusMap().values) {
                if (status.uniques.any { it.type == UniqueType.NotShownOnWorldScreen }) continue

                val group = ImageGetter.getPromotionPortrait(status.name)
                val turnsLeft = "${status.turnsLeft}${Fonts.turn}".toLabel(fontSize = 8)
                    .surroundWithCircle(15f, color = ImageGetter.CHARCOAL)
                group.addActor(turnsLeft)
                turnsLeft.setPosition(group.width, 0f, Align.bottomRight)
                promotionsTable.add(group).padBottom(2f)
            }

            // Since Clear also clears the listeners, we need to re-add them every time
            promotionsTable.onClick {
                if (selectedUnit == null || promotionsTable.children.isEmpty) return@onClick
                worldScreen.game.pushScreen{ PromotionPickerScreen(unit.getUnit()) }
            }

            unitIconHolder.onClick {
                worldScreen.openCivilopedia(unit.getBaseUnit().makeLink())
            }
        } else { // multiple selected units
            for (selectedUnitView in selectedUnits)
                unitTable.unitIconHolder.add(UnitIconGroup(selectedUnitView, 30f)).pad(5f)
        }
    }

    @Readonly
    private fun buildNameLabelText(unit: MapUnitView) : String {
        var nameLabelText = unit.displayName().tr(true)
        // On touch the name is cut off where it is long, so health has a place of its own, see below
        if (unit.unitHealth < 100 && !GUI.isTouchPlatform) nameLabelText += " (${unit.unitHealth.tr()})"
        return nameLabelText
    }


    /** Before the bomb that is on its way in the replay has done what the game already knows */
    private fun shownHealth(unit: MapUnitView) = worldScreen.mapHolder.map3d?.heldUnitHealth(unit.id) ?: unit.unitHealth
}
