package com.unciv.ui.screens.pickerscreens

import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.ui.components.extensions.toLabel
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.unciv.utils.Display
import com.badlogic.gdx.graphics.Color
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.translations.tr
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.components.extensions.isEnabled
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onDoubleClick
import com.unciv.ui.screens.worldscreen.WorldScreen

class GreatPersonPickerScreen(val worldScreen: WorldScreen, val civInfo: Civilization) : PickerScreen(), RecreateOnResize {
    override fun recreate(): BaseScreen = GreatPersonPickerScreen(worldScreen, civInfo)

    private var theChosenOne: BaseUnit? = null

    init {
        worldScreen.autoPlay.stopAutoPlay()
        closeButton.isVisible = false
        rightSideButton.setText("Choose a free great person".tr())

        val greatPersonUnits = civInfo.greatPeople.getGreatPeople()
        val availableGreatPeople = civInfo.greatPeople.getFreeGreatPersonOptions()
        if (availableGreatPeople.isEmpty()) {
            descriptionLabel.setText("Unavailable".tr())
            allowClose()
        }

        // The default charcoal icon is invisible on the theme's dark buttons
        val iconColor = skinStrings.getNamedColor("text", Color.WHITE)
        val minButtonHeight = if (Display.isPhoneSized()) 72f else 0f

        // Phones: cards that say what each one does, two to a row where there is width for it
        val isPhone = Display.isPhoneSized()
        val columns = if (isPhone && !isNarrowerThan4to3()) 2 else 1
        val cardWidth = (stage.width - 24f) / columns - 16f
        for ((index, unit) in greatPersonUnits.withIndex()) {
            val icon = ImageGetter.getUnitIcon(unit, iconColor)
            val button = if (!isPhone) PickerPane.getPickerOptionButton(icon, unit.name)
                else Button(skin).apply {
                    add(icon).size(48f).pad(6f, 6f, 6f, 14f)
                    val texts = Table()
                    texts.defaults().left()
                    texts.add(unit.name.toLabel(skinStrings.getNamedColor("brass-200", Color.GOLD), 24, hideIcons = true)).row()
                    val description = unit.getShortDescription().toLabel()
                    description.wrap = true
                    description.setAlignment(Align.topLeft)
                    texts.add(description).width(cardWidth - 90f)
                    add(texts).expandX().left()
                }
            button.pack()
            button.isEnabled = unit in availableGreatPeople
            if (button.isEnabled) {
                button.onClick {
                    theChosenOne = unit
                    pick("Get [${unit.name}]".tr())
                    // The card already says what it does
                    if (!isPhone) descriptionLabel.setText(unit.getShortDescription())
                }

                button.onDoubleClick(UncivSound.Choir) { confirmAction() }
            }
            val cell = topTable.add(button).pad(if (isPhone) 6f else 10f).minHeight(minButtonHeight)
            if (isPhone) cell.width(cardWidth).fillY()
            if (index % columns == columns - 1) topTable.row()
        }

        rightSideButton.onClick(UncivSound.Choir) {
            confirmAction()
        }

        descriptionLabel.onActivation {
            openCivilopedia(theChosenOne?.makeLink().orEmpty())
        }
        descriptionLabel.keyShortcuts.add(KeyboardBinding.Civilopedia)
    }

    private fun confirmAction() {
        val chosenUnit = theChosenOne ?: return
        val currentOptions = civInfo.greatPeople.getFreeGreatPersonOptions()
        if (currentOptions.none { it.name == chosenUnit.name }) {
            descriptionLabel.setText("Unavailable".tr())
            if (currentOptions.isEmpty()) {
                worldScreen.deferFreeGreatPersonPicker = worldScreen.hasPendingFreeGreatPerson()
                UncivGame.Current.popScreen()
            } else {
                theChosenOne = null
                setRightSideButtonEnabled(false)
                // Reopening rebuilds buttons if the set of available choices changed.
                allowClose()
            }
            return
        }
        if (civInfo.greatPeople.chooseFreeGreatPerson(chosenUnit.name) == null) {
            descriptionLabel.setText("No space to place this unit".tr())
            allowClose()
            return
        }
        worldScreen.deferFreeGreatPersonPicker = false
        UncivGame.Current.popScreen()
    }

    private fun allowClose() {
        if (closeButton.isVisible) return
        worldScreen.deferFreeGreatPersonPicker = true
        closeButton.isVisible = true
        setDefaultCloseAction()
    }
}
