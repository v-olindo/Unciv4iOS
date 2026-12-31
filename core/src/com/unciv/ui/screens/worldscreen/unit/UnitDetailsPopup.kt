package com.unciv.ui.screens.worldscreen.unit

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.pickerscreens.PromotionPickerScreen
import com.unciv.ui.screens.pickerscreens.UnitRenamePopup
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.view.MapUnitView

internal fun renameUnit(worldScreen: WorldScreen, unit: MapUnitView) {
    UnitRenamePopup(screen = worldScreen, unit = unit.getUnit(), actionOnClose = { worldScreen.shouldUpdate = true })
}

/** Everything about the selected unit that the [SelectionCard] leaves out, and what can be done with that */
internal class UnitDetailsPopup(worldScreen: WorldScreen, unit: MapUnitView, status: String?) : Popup(worldScreen) {
    init {
        val baseUnit = unit.getBaseUnit()

        val header = Table()
        header.add(UnitIconGroup(unit, 40f)).padRight(12f)
        header.add(unit.displayName().tr(hideIcons = true).toLabel(fontSize = 24, hideIcons = true))
        add(header).padBottom(8f).row()

        val stats = Table()
        stats.defaults().left().pad(3f, 12f, 3f, 12f)
        fun row(name: String, value: String) {
            stats.add(name.tr().toLabel())
            stats.add(value.toLabel()).right().row()
        }
        row("Health", "${unit.unitHealth.tr()}/${100.tr()}")
        row("Movement", unit.getMovementString())
        if (!unit.isCivilian()) row("Strength", baseUnit.strength.tr())
        if (baseUnit.rangedStrength != 0) row("Ranged strength", baseUnit.rangedStrength.tr())
        if (baseUnit.isRanged()) row("Range", unit.getRange().tr())
        if (unit.getInterceptionRange() > 0) row("Air interception", "${Fonts.range} ${unit.getInterceptionRange().tr()}")
        if (baseUnit.religiousStrength > 0)
            row("Religious Strength", (baseUnit.religiousStrength - unit.religiousStrengthLost).tr())
        if (!unit.isCivilian())
            row("XP", "${unit.getPromotions().XP.tr()}/${unit.getPromotions().xpForNextPromotion().tr()}")
        if (status != null) row("Status", status)
        add(stats).row()

        val promotions = Table()
        promotions.defaults().left().pad(3f, 8f, 3f, 8f)
        var column = 0
        fun promotion(name: String, text: String) {
            val entry = Table()
            entry.add(ImageGetter.getPromotionPortrait(name, 24f)).size(24f).padRight(6f)
            entry.add(text.toLabel(hideIcons = true))
            promotions.add(entry)
            if (++column % 2 == 0) promotions.row()
        }
        for (entry in unit.getPromotions().getPromotions(true))
            if (!entry.hasUnique(UniqueType.NotShownOnWorldScreen)) promotion(entry.name, entry.name.tr(true))
        for (entry in unit.getStatusMap().values)
            if (entry.uniques.none { it.type == UniqueType.NotShownOnWorldScreen })
                promotion(entry.name, "${entry.name.tr(true)} ${entry.turnsLeft}${Fonts.turn}")
        if (column > 0) {
            addSeparator().padTop(6f)
            add(promotions).row()
        }

        val buttons = Table()
        buttons.defaults().pad(4f).minHeight(72f).fillX()
        var count = 0
        // On its side a phone has no height for a second row, upright it has no width for four in one
        val columns = if (worldScreen.stage.width > worldScreen.stage.height) 4 else 2
        fun button(text: String, action: () -> Unit) {
            val button = text.toTextButton()
            button.label.setAlignment(Align.center)
            button.onClick {
                close()
                action()
            }
            buttons.add(button)
            if (++count % columns == 0) buttons.row()
        }
        button("Show on map") { worldScreen.bottomUnitTable.centerOnSelection() }
        if (worldScreen.canChangeState) button("Rename") { renameUnit(worldScreen, unit) }
        button("Civilopedia") { worldScreen.openCivilopedia(baseUnit.makeLink()) }
        if (!unit.isCivilian()) button("Promotions") {
            worldScreen.game.pushScreen { PromotionPickerScreen(unit.getUnit()) }
        }
        add(buttons).padTop(8f).row()
        addCloseButton()
    }
}
