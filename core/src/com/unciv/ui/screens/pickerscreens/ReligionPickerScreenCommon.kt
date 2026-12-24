package com.unciv.ui.screens.pickerscreens

import com.unciv.ui.screens.basescreen.BaseScreen
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Label.LabelStyle
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.managers.ReligionManager
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.Belief
import com.unciv.models.ruleset.BeliefType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.enable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.WrappableLabel
import com.unciv.ui.screens.civilopediascreen.MarkupRenderer
import com.unciv.utils.Display
import yairm210.purity.annotations.Readonly

abstract class ReligionPickerScreenCommon(
    protected val choosingCiv: Civilization,
    disableScroll: Boolean = false
) : PickerScreen(disableScroll) {
    protected val gameInfo = choosingCiv.gameInfo
    protected val ruleset = gameInfo.ruleset

    private val descriptionTable = Table(skin)
    private var civilopediaLink = defaultLink

    protected class Selection {
        var button: Button? = null
            private set
        private var plainStyle: Button.ButtonStyle? = null
        fun switch(newButton: Button) {
            button?.let { it.style = plainStyle; it.touchable = Touchable.enabled }
            button = newButton
            plainStyle = newButton.style
            // Lit up, not greyed out: it is the one that is wanted
            newButton.style = chosenStyle()
            newButton.touchable = Touchable.disabled
        }
        fun clear() { button = null }
        @Readonly fun isEmpty() = button == null
    }

    init {
        // Replace the PickerScreen's descriptionLabel
        descriptionTable.defaults().top().left().pad(10f)
        descriptionLabel.remove()
        descriptionScroll.apply {
            setScrollingDisabled(true, false)
            setupFadeScrollBars(0f, 0f)
            setScrollbarsOnTop(true)
            actor = descriptionTable
        }

        closeButton.isVisible = true
        setDefaultCloseAction()

        globalShortcuts.add(KeyboardBinding.Civilopedia) { openCivilopedia(civilopediaLink) }
    }

    override fun getCivilopediaRuleset() = ruleset

    protected fun setOKAction(buttonText: String, action: ReligionManager.() -> Unit) {
        rightSideButton.setText(buttonText.tr())
        rightSideButton.onClick(UncivSound.Choir) {
            choosingCiv.religionManager.action()
            UncivGame.Current.popScreen()
        }
    }

    protected fun getBeliefButton(
        belief: Belief? = null,
        beliefType: BeliefType? = null,
        withTypeLabel: Boolean = true,
        /** Share of the stage's width the card may fill */
        widthShare: Float = 0.5f
    ): Button {
        val labelWidth = stage.width * widthShare - 52f  // 32f empirically measured padding inside button, 20f outside padding
        return Button(skin).apply {
            when {
                belief != null -> {
                    // A card as in the other pickers: the name as its heading, then what it gives, from the left
                    defaults().left().width(labelWidth)
                    pad(10f, 16f, 10f, 16f)
                    if (withTypeLabel) {
                        val typeColor = Color.valueOf(belief.type.color)
                        // The dark red of "Founder" is hard to read on the theme's button background
                        if (Display.isPhoneSized()) typeColor.lerp(Color.WHITE, 0.45f)
                        add(belief.type.name.toLabel(typeColor, 16)).row()
                    }
                    val nameColor = BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD)
                    add(belief.name.toLabel(nameColor, Constants.headingFontSize, hideIcons = true).apply { wrap = true }).row()
                    val effectLabel = WrappableLabel(belief.uniqueObjects.filter { !it.isHiddenToUsers() }.map { it.getDisplayText() }
                        .joinToString("\n") { it.tr() }, labelWidth)
                    add(effectLabel.apply { wrap = true })
                }
                beliefType == BeliefType.Any ->
                    add("Choose any belief!".toLabel())
                beliefType != null ->
                    add((if (beliefType == BeliefType.Enhancer) "Choose an [$beliefType] belief!"
                        else "Choose a [$beliefType] belief!").toLabel())
                else -> throw(IllegalArgumentException("getBeliefButton must have one non-null parameter"))
            }
        }
    }

    protected fun Button.onClickSelect(selection: Selection, belief: Belief?, function: () -> Unit) {
        onClick {
            selection.switch(this)
            function()
            descriptionTable.clear()
            civilopediaLink = belief?.makeLink() ?: defaultLink
            // On a phone the card says it all, and the bar below has no room to say it again
            if (belief == null || Display.isPhoneSized()) return@onClick
            descriptionScroll.scrollY = 0f
            descriptionScroll.updateVisualScroll()
            val labelWidth = if (descriptionScroll.width < 700f) descriptionScroll.width - 60f else 0f
            descriptionTable.apply {
                add(
                    MarkupRenderer.render(
                        belief.getCivilopediaTextLines(withHeader = true), labelWidth
                    ) { openCivilopedia(it) }
                )
                // Icon should it be needed:  CivilopediaImageGetters.belief(belief.getIconName(), 50f)
            }
        }
    }

    /** A word on the card for why it cannot be taken */
    protected fun Button.addNote(note: String) {
        row()
        add(note.toLabel(Color.WHITE, 16, hideIcons = true).apply { wrap = true }).left().growX().padTop(4f)
    }

    /** Who has a belief or symbol, as far as the player knows them */
    protected fun takenNote(owner: Civilization?) =
        if (owner != null && (owner == choosingCiv || choosingCiv.knows(owner))) "Taken by [${owner.civName}]" else "Taken by another civilization"

    /** Disable a [Button] by setting its [touchable][Button.touchable] and the given [color] */
    protected fun Button.disable(color: Color) {
        touchable = Touchable.disabled
        this.color = color
    }

    // This forces this label to use an own clone of the default style. If not, hovering over the button will gray
    // out all the default-styled Labels on the screen - exact cause and why this does not affect other buttons unknown.
    // Note - only used for "Choose a [$beliefType] belief!"," "Choose an Icon and name..", "Found [$newReligionName]"
    // and displayName, and those are the labels _not_ affected by the quirk!
    protected fun String.toLabel() = Label(this.tr(), LabelStyle(skin[LabelStyle::class.java]))

    protected companion object {
        /** How a belief or symbol looks that is part of the religion */
        fun chosenStyle(): Button.ButtonStyle {
            val brass = BaseScreen.skinStrings.getNamedColor("brass-400", Color(0.84f, 0.68f, 0.38f, 1f))
            val drawable = BaseScreen.skinStrings.getUiBackground("ReligionPickerScreen/Chosen",
                BaseScreen.skinStrings.roundedEdgeRectangleShape, brass.cpy().lerp(Color.BLACK, 0.45f))
            return Button.ButtonStyle().apply { up = drawable; down = drawable; disabled = drawable }
        }

        val redDisableColor = Color.RED.darken(0.25f)
        val greenDisableColor = Color.GREEN.darken(0.25f)
        const val defaultLink = "Tutorial/Religion"
    }
}
