package com.unciv.ui.screens.cityscreen.panels

import com.unciv.logic.city.managers.OccupationForecast
import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.city.CityFlags
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.DetailedStatsPopup
import com.unciv.ui.screens.pickerscreens.CityRenamePopup

/** City name between the arrows to the previous and next city */
class CityHeader(private val cityScreen: CityScreen, private val style: PanelStyle) : Table() {

    fun update(width: Float) {
        clear()
        val cityView = cityScreen.cityView
        val hasOthers = cityScreen.viewableCities.size > 1
        fun addArrow(align: Int, delta: Int) {
            if (!hasOthers) return
            val button = Table()
            button.touchable = Touchable.enabled
            button.add(style.arrow(align, style.touch * 0.36f))
            button.onClick { cityScreen.page(delta) }
            add(button).size(style.touch)
        }

        addArrow(Align.left, -1)
        val name = Table()
        name.touchable = Touchable.enabled
        val iconSize = style.inline
        fun addIcon(image: String, color: Color? = null) {
            val icon = ImageGetter.getImage(image)
            if (color != null) icon.color = color
            name.add(icon).size(iconSize).padRight(6f)
        }
        if (cityView.isBeingRazed()) addIcon("OtherIcons/Fire")
        if (cityView.isPuppet()) addIcon("OtherIcons/Puppet", style.muted)
        if (cityView.isInResistance()) addIcon("StatIcons/Resistance")
        if (cityView.isCapital()) addIcon("OtherIcons/Star", style.accent)
        name.add(style.fitted(cityView.name, style.title, width - 2 * style.touch - 2 * iconSize - 60f)).minWidth(0f).padTopDescent()
        val population = Table()
        population.add(ImageGetter.getImage("StatIcons/Population")).size(iconSize).padRight(3f)
        population.add(style.text(cityView.getPopulationCount().tr(), style.title)).padTopDescent()
        name.add(population).padLeft(10f)
        // Renaming is also in the menu, for those who don't try tapping the name
        if (cityScreen.canChangeState) name.onClick { openRenamePopup(cityScreen) }
        add(name).width(width - if (hasOthers) 2 * style.touch else 0f).height(style.touch)
        addArrow(Align.right, 1)
    }
}

/** The menu for rare actions, and the way out */
class CityCornerButtons(private val cityScreen: CityScreen, private val style: PanelStyle) : Table() {
    init {
        val more = style.moreButton()
        more.onClick { CityActionsPopup(cityScreen, style).open(true) }
        add(more).size(style.touch - 6f).pad(3f)

        val exit = style.iconButton("OtherIcons/Close")
        // The key first puts away the card, the button always leaves
        exit.keyShortcuts.add(KeyCharAndCode.BACK) { if (!cityScreen.panels!!.closeCard()) cityScreen.exit() }
        exit.onActivation { cityScreen.exit() }
        add(exit).size(style.touch - 6f).pad(3f)
    }
}

private fun openRenamePopup(cityScreen: CityScreen) {
    CityRenamePopup(cityScreen, cityScreen.cityView) {
        cityScreen.game.replaceCurrentScreen { CityScreen(cityScreen.cityView) }
    }
}

internal class CityAction(val text: String, val styleName: String? = null, val run: () -> Unit)

/** Everything done once in a city's life rather than every turn. The drastic ones ask first. */
internal fun getCityActions(cityScreen: CityScreen): List<CityAction> {
    val cityView = cityScreen.cityView
    val actions = ArrayList<CityAction>()
    actions += CityAction("Stats") { DetailedStatsPopup(cityScreen).open(true) }
    if (!cityScreen.canChangeState) return actions
    actions += CityAction("Rename") { openRenamePopup(cityScreen) }
    val canAnnex = !cityView.viewingCiv().hasUnique(UniqueType.MayNotAnnexCities)
    if (cityView.isPuppet() && canAnnex) actions += CityAction("Annex city") {
        val happiness = cityView.getCity().civ.getHappiness()
        val afterwards = OccupationForecast.getHappiness(cityView.getCity().civ, cityView.getCity(), isPuppet = false)
        val question = "Annexed cities become part of your regular empire.".tr() + "\n" +
            "Your happiness will change from [$happiness] to [$afterwards].".tr() +
            (if (afterwards < 0 && happiness >= 0) "\n" + "Your people will be unhappy.".tr() else "")
        ConfirmPopup(cityScreen, question, "Annex city", true) {
            cityView.tryAnnexCity()
            cityScreen.updateAsync()
        }.open(true)
    }
    if (cityView.isBeingRazed()) actions += CityAction("Stop razing city") {
        cityView.trySetRazing(false)
        cityScreen.updateAsync()
    }
    if (cityScreen.canStartRazing()) actions += CityAction("Raze city", "negative") { cityScreen.askToRaze() }
    return actions
}

class CityActionsPopup(cityScreen: CityScreen, private val style: PanelStyle) : Popup(cityScreen) {
    init {
        add(style.text(cityScreen.cityView.name, 28, hideIcons = true)).padBottom(8f).row()
        for (action in getCityActions(cityScreen)) {
            val button = style.textButton(action.text, styleName = action.styleName)
            button.onClick {
                close()
                action.run()
            }
            add(button).width(style.touch * 4.5f).height(style.touch - 4f).pad(2f).row()
        }
        addCloseButton().minSize(style.touch * 2, style.touch).padTop(12f)
    }
}

/** What is special about this city right now, in short. Details are in the panel. */
class StatusChips(private val cityScreen: CityScreen, private val style: PanelStyle,
    /** Leaves out what can wait until the player looks for it */
    private val isBrief: Boolean = false) : Table() {

    fun update(maxWidth: Float) {
        clear()
        val cityView = cityScreen.cityView
        val chips = ArrayList<Table>()
        fun icon(name: String, tint: Color? = null) = ImageGetter.getImage(name).apply { if (tint != null) color = tint }
        fun openMenu() = CityActionsPopup(cityScreen, style).open(true)

        cityScreen.pickTileData?.let {
            // Alone, so that it gets noticed and the tiles stay free
            add(getPickTileHint(it.improvement.name, maxWidth))
            isVisible = true
            pack()
            return
        }
        if (cityScreen.isSpying) chips += chip(icon("OtherIcons/Spy_White"), cityView.owningCiv().civName)
        if (cityView.isBeingRazed()) chips += chip(icon("OtherIcons/Fire"), "Razing", if (cityScreen.canChangeState) ::openMenu else null)
        if (cityView.isPuppet()) chips += chip(icon("OtherIcons/Puppet", style.muted), "Puppet", if (cityScreen.canChangeState) ::openMenu else null)
        if (cityView.isInResistance())
            chips += chip(icon("StatIcons/Resistance"), cityView.getFlag(CityFlags.Resistance).tr() + Fonts.turn)
        val openKingDayHelp = { cityScreen.openCivilopedia("Tutorial/We Love The King Day") }
        if (cityView.isWeLoveTheKingDayActive())
            chips += chip(icon("OtherIcons/WLTKD"), cityView.getFlag(CityFlags.WeLoveTheKing).tr() + Fonts.turn, openKingDayHelp)
        else if (cityView.demandedResource.isNotEmpty() && !isBrief)
            chips += chip(ImageGetter.getResourcePortrait(cityView.demandedResource, style.inline), "Demanding [${cityView.demandedResource}]", openKingDayHelp)

        var line = Table()
        var lineWidth = 0f
        for (chip in chips) {
            if (lineWidth > 0f && lineWidth + chip.prefWidth > maxWidth) {
                add(line).row()
                line = Table()
                lineWidth = 0f
            }
            line.add(chip).maxWidth(maxWidth)
            lineWidth += chip.prefWidth
        }
        if (lineWidth > 0f) add(line)
        isVisible = chips.isNotEmpty()
        pack()
    }

    private fun getPickTileHint(improvementName: String, width: Float): Table {
        val hint = Table()
        hint.background = style.chip()
        hint.add(style.wrapped("Please select a tile for this building's [$improvementName]", style.small))
            .width(width - style.touch - 40f).pad(8f, 12f, 8f, 4f)
        val cancel = style.iconButton("OtherIcons/Close")
        cancel.onClick {
            cityScreen.stopPickTileForCreatesOneImprovement()
            cityScreen.panels!!.updateSelection()
        }
        hint.add(cancel).size(style.touch - 6f).pad(3f)
        hint.touchable = Touchable.enabled
        return hint
    }

    /** The visible chip is lower than the area that can be tapped */
    private fun chip(icon: Actor, text: String, action: (() -> Unit)? = null): Table {
        val visible = Table()
        visible.background = style.chip()
        visible.add(icon).size(style.inline).pad(6f, 10f, 6f, 6f)
        visible.add(style.ellipsis(text, style.small)).minWidth(0f).padRight(10f)
        val chip = Table()
        chip.add(visible).minWidth(0f).pad(4f)
        if (action != null) {
            chip.touchable = Touchable.enabled
            chip.padTop(8f).padBottom(12f)
            chip.onClick { action() }
        }
        return chip
    }
}
