package com.unciv.ui.screens.cityscreen.panels

import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.utils.TimeUtils
import com.unciv.logic.city.CityFlags
import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.IRulesetObject
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.extensions.toCheckBox
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.objectdescriptions.TileDescription
import com.unciv.ui.popups.CityScreenConstructionMenu
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.popups.closeAllPopups
import com.unciv.ui.screens.cityscreen.BuyButtonFactory
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.TileBuyMenu
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.screens.civilopediascreen.FormattedLine.IconDisplay
import com.unciv.ui.screens.civilopediascreen.MarkupRenderer
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.disableWithReason
import com.unciv.view.TileView

/**
 *  The one place for details and decisions: what a construction would do, or what a tile is worth.
 *  The title and the buttons stay put, only the text between them scrolls.
 */
internal class CityCard(private val cityScreen: CityScreen, private val style: PanelStyle,
    /** In place of a drawer: it goes back there rather than being closed, and a tile's card has no button for that at all */
    private val isDocked: Boolean = false) : Table() {
    private val cityView get() = cityScreen.cityView
    private val buyButtonFactory = BuyButtonFactory(cityScreen)
    private var shownSubject: Any? = null
    private var contentWidth = 0f
    /** The player wants to read all about this tile */
    private var detailedTile: TileView? = null

    /** Tiles get a low card with only what decides between them, so that the next one can be seen and tapped */
    val isCompact get() = cityScreen.selectedConstruction == null && cityScreen.selectedTile != null && cityScreen.selectedTile != detailedTile
    val compactHeight get() = compactTextHeight + style.touch + padTop + padBottom
    private val compactTextHeight = if (style.isPhone) 58f else 46f

    companion object {
        private const val guardMillis = 700L
        private var guardedSince = 0L
        /** What was just bought, to say so. Kept here because buying a tile makes a new screen. */
        private var bought: Any? = null
    }

    /** Call this after a purchase and before the update: a second tap that was meant for "Buy" should not hit what comes next */
    fun onPurchase() {
        guardedSince = TimeUtils.millis()
        bought = cityScreen.selectedConstruction ?: cityScreen.selectedTile
    }

    /** The text has links */
    private fun guard(text: Actor, footer: Actor) {
        val remaining = guardMillis - TimeUtils.timeSinceMillis(guardedSince)
        if (remaining <= 0) return
        footer.color.a = 0.4f
        footer.addAction(Actions.delay(remaining / 1000f, Actions.alpha(1f, 0.1f)))
        for (actor in listOf(text, footer)) {
            val touchable = actor.touchable
            actor.touchable = Touchable.disabled
            actor.addAction(Actions.delay(remaining / 1000f, Actions.touchable(touchable)))
        }
    }

    init {
        blocksMap()
        background = style.card()
        isVisible = false
    }

    /** Fills the card for what is selected and sizes it to at most [maxHeight] */
    fun update(width: Float, maxHeight: Float) {
        contentWidth = width - padLeft - padRight
        val construction = cityScreen.selectedConstruction
        val tile = cityScreen.selectedTile
        clearChildren()
        val subject: Any? = construction ?: tile
        if (subject != bought) bought = null
        if (subject == null) {
            isVisible = false
            shownSubject = null
            return
        }
        if (tile != detailedTile) detailedTile = null
        if (isCompact) fillCompact(tile!!, width) else fillDetailed(construction, tile, width, maxHeight)
        isVisible = true
        if (subject != shownSubject) {
            color.a = 0f
            clearActions()
            addAction(Actions.fadeIn(0.15f, Interpolation.pow3Out))
        }
        shownSubject = subject
    }

    /** Why buttons of the card are greyed out, written above them */
    private val rejections = LinkedHashSet<String>()

    private fun fillDetailed(construction: IConstruction?, tile: TileView?, width: Float, maxHeight: Float) {
        rejections.clear()
        // Tall letters and icons reach above the first line, which the scroll pane would cut off
        val body = Table().apply { padTop(3f); defaults().left().growX().padBottom(6f) }
        val buttons = ArrayList<Actor>()
        if (bought != null) body.add(style.text("Bought", style.body, style.good)).row()
        if (construction != null) fillConstruction(construction, body, buttons)
        else fillTile(tile!!, body, buttons)
        finish(body, buttons, width, maxHeight)
    }

    private fun fillCompact(tile: TileView, width: Float) {
        val stats = tile.getTileStats(cityView.viewingCiv(), cityView)
        val yields = style.statChanges(stats, style.body, isSigned = false)
        val head = Table()
        head.add(style.fitted(getTitle(tile), style.body + 2, contentWidth - 14f - yields.prefWidth)).minWidth(0f).growX().left()
        head.add(yields).right()
        val canLock = cityScreen.canCityBeChanged() && cityScreen.canToggleWorked(tile) && !tile.isLocked() && cityScreen.getWorkRejection(tile) == null
        val note = listOfNotNull(getSubtitle(tile), "Double tap to lock".tr().takeIf { canLock }).joinToString("  ·  ")
        val buttons = ArrayList<Actor>()
        rejections.clear()
        addTileButtons(tile, Table(), buttons)
        // Why a button is greyed out matters more than the note, if it can be said in one line
        val reason = rejections.firstOrNull()?.let {
            if (isDocked) style.fitted(it, style.small, contentWidth - 8f, Color.ORANGE) else style.text(it, style.small, Color.ORANGE)
        }?.takeIf { isDocked || it.prefWidth <= contentWidth - 8f }
        val noteLabel = if (bought != null) style.text("Bought", style.small, style.good)
            else reason ?: style.fitted(note, style.small, contentWidth - 8f, style.muted)
        val text = Table()
        text.add(head).growX().row()
        text.add(noteLabel).minWidth(0f).growX().left()
        add(text).width(contentWidth - 8f).height(compactTextHeight).row()

        val actions = Table()
        for (button in buttons) {
            val cell = actions.add(button).height(style.touch - 4f).pad(2f, 3f, 2f, 3f)
            if (button is TextButton) cell.minWidth(0f).growX() else cell.width(style.touch - 6f)
        }
        val textButtons = buttons.filterIsInstance<TextButton>()
        val footer = Table()
        footer.add(actions).growX().minWidth(0f)
        val details = style.iconButton(style.infoMark(), if (style.isPhone) 34f else 30f)
        details.onClick {
            detailedTile = tile
            cityScreen.panels!!.updateSelection()
        }
        footer.add(details).size(style.touch - 6f).pad(3f)
        if (!isDocked) {
            val close = style.iconButton("OtherIcons/Close")
            close.onClick { cityScreen.panels!!.closeCard() }
            footer.add(close).size(style.touch - 6f).pad(3f)
        }
        val space = contentWidth - (if (isDocked) 1 else 2) * style.touch - (buttons.size - textButtons.size) * style.touch
        val share = space / textButtons.sumOf { it.prefWidth.toDouble() + 6 }.toFloat().coerceAtLeast(1f)
        if (share < 1f) for (button in textButtons) {
            // The space around the text gives way first
            button.labelCell.pad(0f, 4f, 0f, 4f)
            val textShare = space / textButtons.sumOf { it.label.prefWidth.toDouble() + 26 }.toFloat()
            if (textShare < 1f) button.label.setFontScale(button.label.fontScaleX * textShare.coerceAtLeast(0.75f))
        }
        guard(text, actions)
        add(footer).width(contentWidth).height(style.touch)
        setSize(width, compactHeight)
        validate()
    }

    private fun addTitle(icon: Actor?, title: String, subtitle: String?, link: String?) {
        val head = Table()
        val text = Table()
        text.touchable = Touchable.enabled
        if (icon != null) text.add(icon).size(style.icon).padRight(10f)
        val texts = Table()
        texts.add(style.fitted(title, 26, contentWidth - style.touch - 16f - if (icon != null) style.icon + 10f else 0f)).minWidth(0f).growX().left().row()
        if (!subtitle.isNullOrBlank()) texts.add(style.text(subtitle, style.small, style.muted)).left()
        text.add(texts).growX().minWidth(0f)
        if (!link.isNullOrEmpty()) text.onClick { cityScreen.openCivilopedia(link) }
        head.add(text).growX().minWidth(0f).height(style.touch).padLeft(4f)
        val close = style.iconButton(if (isDocked) "OtherIcons/BackArrow" else "OtherIcons/Close")
        close.onClick { cityScreen.panels!!.closeCard() }
        head.add(close).size(style.touch - 6f).pad(3f)
        add(head).width(contentWidth).row()
    }

    private fun finish(body: Table, buttons: List<Actor>, width: Float, maxHeight: Float) {
        val pane = style.scroll(body)
        val paneCell = add(pane).width(contentWidth - 8f)
        row()
        val footer = Table()
        val rule = ImageGetter.getDot(ThemeStyles.headingColor.cpy().apply { a = 0.6f }).apply { isVisible = false }
        val ruleCell = footer.add(rule).growX().height(0f)
        footer.row()
        for (reason in rejections) {
            val label = style.wrapped(reason, style.small, Color.ORANGE)
            label.width = contentWidth - 8f
            label.setAlignment(Align.center)
            label.validate()
            footer.add(label).width(contentWidth - 8f).padBottom(2f).row()
        }
        fun getMinWidth(button: Actor) =
            (if (button !is TextButton) style.touch else button.prefWidth.coerceAtLeast(style.touch * 1.4f)) + 6f
        // Slightly smaller text is better than a second row for the last button
        val excess = buttons.sumOf { getMinWidth(it).toDouble() }.toFloat() / contentWidth
        val isOneLine = excess < 1.3f
        if (excess > 1f && isOneLine)
            for (button in buttons) if (button is TextButton) button.label.setFontScale(button.label.fontScaleX * (0.98f / excess).coerceAtLeast(0.8f))
        var line = Table()
        var lineWidth = 0f
        for (button in buttons) {
            val buttonWidth = getMinWidth(button)
            if (!isOneLine && lineWidth > 0f && lineWidth + buttonWidth > contentWidth) {
                footer.add(line).growX().row()
                line = Table()
                lineWidth = 0f
            }
            val cell = line.add(button).height(style.touch - 4f).pad(2f, 3f, 2f, 3f)
            if (button !is TextButton) cell.width(style.touch) else cell.growX().minWidth(0f)
            lineWidth += buttonWidth
        }
        if (lineWidth > 0f) footer.add(line).growX()
        guard(pane, footer)
        add(footer).width(contentWidth)
        // Wrapped text only knows its height after it was given a width
        body.width = contentWidth - 8f
        body.validate()
        body.invalidate()
        var fixedHeight = style.touch + footer.prefHeight + padTop + padBottom
        if (body.prefHeight > maxHeight - fixedHeight) {
            // The text ends in the middle of a line: a rule, so that what follows doesn't seem printed over it
            ruleCell.height(1.5f).padTop(1f).padBottom(5f)
            rule.isVisible = true
            footer.invalidate()
            fixedHeight += 7.5f
        }
        paneCell.height(body.prefHeight.coerceAtMost(maxHeight - fixedHeight).coerceAtLeast(30f))
        setSize(width, prefHeight.coerceAtMost(maxHeight))
        validate()
    }

    private fun MutableList<Actor>.addButton(
        text: String, isPrimary: Boolean = false, rejection: String? = null, styleName: String? = null,
        binding: KeyboardBinding = KeyboardBinding.None, action: () -> Unit
    ): Button {
        val button = style.textButton(text, isPrimary && rejection == null, styleName)
        if (rejection == null) button.onActivation(binding = binding) { action() } else button.disableWithReason(rejection)
        add(button)
        if (rejection != null) rejections += rejection
        return button
    }

    /** Three dots, opening a menu */
    private fun MutableList<Actor>.addMoreButton(openMenu: (Button) -> Unit) {
        val button = style.moreButton()
        button.onClick { openMenu(button) }
        add(button)
    }

    private fun Table.sizedForTouch() = apply { for (cell in cells) if (cell.actor is Button) cell.minHeight(style.touch - 10f) }

    //region Construction
    private fun fillConstruction(construction: IConstruction, body: Table, buttons: MutableList<Actor>) {
        val constructions = cityView.constructions
        val queueIndex = cityScreen.selectedQueueEntry
        val isBuilt = construction is Building && constructions.isBuilt(construction.name)
        val subtitle = when {
            construction is PerpetualConstruction -> cityView.getProductionTooltip(construction).trim()
            isBuilt || construction !is INonPerpetualConstruction -> null
            cityView.isOnlyForPurchase(construction) -> null
            else -> {
                val cost = cityView.getConstructionProductionCost(construction)
                val workDone = constructions.getWorkDone(construction.name)
                "${constructions.turnsToConstruction(construction.name).tr()}${Fonts.turn}   " +
                    (if (workDone > 0) workDone.tr() + "/" else "") + "${cost.tr()}${Fonts.production}"
            }
        }
        addTitle(ImageGetter.getConstructionPortrait(construction.name, style.icon), construction.name, subtitle,
            (construction as? IRulesetObject)?.makeLink())

        if (construction is INonPerpetualConstruction && !isBuilt && queueIndex < 0) {
            val reason = constructions.getRejectionReasons(construction)
                .filter { it.isImportantRejection() }.minByOrNull { it.getRejectionPrecedence() }
            if (reason != null && !constructions.isBeingConstructedOrEnqueued(construction.name))
                body.add(style.wrapped(reason.errorMessage, style.small + 1, style.bad)).row()
        }
        if (construction is Building && !isBuilt && !cityScreen.isSpying) addPreview(construction, body)

        val description = when (construction) {
            is BaseUnit -> cityView.getUnitDescription(construction)
            is Building -> cityView.getBuildingDescription(construction)
            is PerpetualConstruction.StatConversion ->
                construction.description.replace("[rate]", "[${cityView.getConversionRate(construction)}]").tr()
            is PerpetualConstruction -> construction.description.tr()
            else -> ""
        }
        if (description.isNotEmpty()) body.add(style.wrapped(description, style.small)).row()
        if (construction is BaseUnit) addSavedPromotions(construction, body)

        addConstructionButtons(construction, isBuilt, queueIndex, body, buttons)
    }

    private fun addPreview(building: Building, body: Table) {
        val preview = ConstructionPreview.get(cityView.getCity(), building)
        val changes = style.statChanges(preview.change, style.value)
        if (changes.hasChildren()) {
            body.add(style.text("Change per turn in this city", style.small, style.accent)).padBottom(0f).row()
            body.add(Table().apply { add(changes); add().growX() }).row()
        }
        // The description has it too, but without reductions
        if (preview.maintenance != building.maintenance)
            body.add(style.wrapped("{Maintenance cost}: ${preview.maintenance} {Gold}", style.small, style.muted)).row()
        if (preview.unlocks.isEmpty()) return
        body.add(style.text("Unlocks", style.small, style.accent)).padBottom(0f).row()
        for (unlock in preview.unlocks) {
            val row = Table()
            row.touchable = Touchable.enabled
            row.add(ImageGetter.getConstructionPortrait(unlock.building.name, style.inline + 6f)).size(style.inline + 6f).padRight(8f)
            val condition = listOfNotNull(
                unlock.missingTech?.let { "Required tech: [$it]".tr() },
                if (unlock.citiesMissing > 0) "Needed in [${unlock.citiesMissing}] other cities".tr() else null
            ).joinToString(", ")
            row.add(style.text(unlock.building.name, style.small, hideIcons = true)).padRight(8f)
            row.add(style.ellipsis(condition, style.small - 1, style.muted)).minWidth(0f).growX()
            row.onClick { cityScreen.openCivilopedia(unlock.building.makeLink()) }
            body.add(row).minHeight(style.touch * 0.6f).padBottom(2f).row()
        }
    }

    private fun addSavedPromotions(unit: BaseUnit, body: Table) {
        val isUsed = cityView.getUnitShouldUseSavedPromotion(unit.name) ?: return
        body.add("Use default promotions".toCheckBox(isUsed) {
            cityView.trySetUnitShouldUseSavedPromotion(unit.name, it)
        }.left()).minHeight(style.touch).row()
    }

    private fun addConstructionButtons(construction: IConstruction, isBuilt: Boolean, queueIndex: Int, body: Table, buttons: MutableList<Actor>) {
        if (isBuilt) {
            // Not right after buying it: Sell would lie just where Buy was. It is there when the card is opened again.
            if (construction is Building && construction.isSellable() && bought == null) addSellButton(construction, buttons)
            return
        }
        if (!cityScreen.canChangeState) return
        val production = cityScreen.panels!!.production
        val canChange = cityScreen.canCityBeChanged()
        if (queueIndex >= 0) {
            if (canChange) {
                buttons.addButton("Remove", binding = KeyboardBinding.AddConstruction) { production.removeFromQueue(queueIndex) }
                addMoveButtons(queueIndex, buttons)
            }
        } else if (production.canAddToQueue(construction))
            buttons.addButton("Add to queue", isPrimary = true, binding = KeyboardBinding.AddConstruction) {
                cityScreen.clearSelection() // Done, the queue shows it
                production.addToQueue(construction)
            }
        else production.getAddRejection(construction)?.let { buttons.addButton("Add to queue", rejection = it) {} }

        val buyButtons = buyButtonFactory.getBuyButtons(construction)
        for (button in buyButtons) {
            style.fitText(button)
            buttons += button
        }
        rejections += buyButtonFactory.rejections
        mergePuppetRejections()
        // Say what is there to spend when the answer to "why can't I" may be the price
        if (construction is INonPerpetualConstruction)
            for (stat in Stat.statsUsableToBuy.filter { cityView.canBePurchasedWithStat(construction, it) })
                if (cityView.getStatReserve(stat) < (cityView.constructions.getStatBuyCost(construction, stat) ?: 0))
                    body.add(style.text("Currently you have [${cityView.getStatReserve(stat)}] [${stat.name}].", style.small, style.muted)).row()

        if (canChange) {
            buttons.addMoreButton { more ->
                object : CityScreenConstructionMenu(cityScreen.stage, more, cityView, construction, {
                    cityScreen.selectedQueueEntry = -1
                    cityView.tryReassignPopulation()
                    cityScreen.updateAsync()
                }) {
                    override fun createContentTable() = super.createContentTable()?.sizedForTouch()
                }
            }
        }
    }

    /** A puppet would otherwise say twice that it has to be annexed first */
    private fun mergePuppetRejections() {
        val queue = "Puppets decide themselves what they build. Annex the city first."
        val buy = "You can't buy anything in a puppet. Annex the city first."
        if (queue !in rejections || buy !in rejections) return
        rejections -= queue
        rejections -= buy
        rejections += "A puppet builds on its own and can't buy. Annex the city first."
    }

    /** For the entries in the middle of the queue, whose rows only have the button for up */
    private fun addMoveButtons(index: Int, buttons: MutableList<Actor>) {
        val production = cityScreen.panels!!.production
        for (isUp in listOf(true, false)) {
            if (!production.canMove(index, isUp)) continue
            val button = style.iconButton(style.arrow(if (isUp) Align.top else Align.bottom, style.touch * 0.34f), style.touch * 0.34f)
            button.onClick { production.moveQueueEntry(index, isUp) }
            buttons += button
        }
    }

    private fun addSellButton(building: Building, buttons: MutableList<Actor>) {
        val text = "{Sell} ${cityView.getGoldForSellingBuilding(building.name)} ${Fonts.gold}"
        val rejection = when {
            !cityScreen.canChangeState -> "You can only do this on your turn."
            cityView.isPuppet() -> "Annex the city first."
            cityScreen.hasFreeBuilding(building) -> "You got this for free, so you can't sell it."
            cityView.hasSoldBuildingThisTurn() && !cityView.isGodModeEnabled() -> "This city already sold a building this turn."
            else -> null
        }
        buttons.addButton(text, rejection = rejection, styleName = if (rejection == null) "negative" else null) {
            cityScreen.closeAllPopups()
            ConfirmPopup(cityScreen, "Are you sure you want to sell this [${building.name}]?", text) {
                SoundPlayer.play(UncivSound.Coin)
                cityView.trySellBuilding(building)
                cityScreen.clearSelection()
                cityScreen.updateAsync()
            }.open()
        }
    }
    //endregion

    //region Tile
    private fun fillTile(tile: TileView, body: Table, buttons: MutableList<Actor>) {
        val stats = tile.getTileStats(cityView.viewingCiv(), cityView)
        val lines = TileDescription.toMarkup(tile, hideUnits = cityScreen.isSpying, spyCity = if (cityScreen.isSpying) cityView else null)
        addTitle(null, getTitle(tile), getSubtitle(tile), null)
        if (!stats.isEmpty())
            body.add(Table().apply { add(style.statChanges(stats, style.value, isSigned = false)); add().growX() }).row()
        body.add(MarkupRenderer.render(lines, contentWidth - 16f, iconDisplay = IconDisplay.None) { cityScreen.openCivilopedia(it) }).row()
        addTileButtons(tile, body, buttons)
    }

    private fun getTitle(tile: TileView) = tile.improvement ?: tile.terrainFeatures.lastOrNull() ?: tile.baseTerrain

    private fun getSubtitle(tile: TileView): String? = when (tile) {
        cityScreen.nextTileToOwn -> cityView.getTurnsToNextTile()?.let { turnsToExpansion(it) }
        else -> tile.getWorkingCity()?.let { "Worked by [${it.name}]".tr() } ?: tile.owningCity()?.let { "Owned by [${it.name}]".tr() }
    }

    private fun addTileButtons(tile: TileView, body: Table, buttons: MutableList<Actor>) {
        if (cityView.canBuyTile(tile)) addBuyTileButtons(tile, body, buttons)
        else if (cityScreen.canChangeState && tile.owningCity() == null && cityView.isInRange(tile))
            buttons.addButton("Buy", rejection = when {
                cityView.isPuppet() -> "You can't buy anything in a puppet. Annex the city first."
                cityView.isBeingRazed() -> "The city is being razed."
                cityView.isInResistance() -> "You can't buy anything while the city resists: [${cityView.getFlag(CityFlags.Resistance)}] more turns"
                else -> "The city can only buy tiles next to its own."
            }) {}
        val canChange = cityScreen.canCityBeChanged()
        if (canChange && cityScreen.canToggleWorked(tile)) {
            val isWorked = cityView.isWorked(tile)
            buttons.addButton(if (isWorked) "Stop working" else "Work this tile",
                isPrimary = !isWorked, rejection = cityScreen.getWorkRejection(tile)
            ) { cityScreen.toggleWorked(tile) }
            if (isWorked) buttons.addButton(if (tile.isLocked()) "Unlock" else "Lock") {
                if (tile.isLocked()) cityView.tryUnlockTile(tile) else cityView.tryLockTile(tile)
                cityScreen.updateAsync()
            }
        }
        if (canChange && cityScreen.isBlockaded(tile))
            buttons.addButton("Work this tile", rejection = "An enemy unit keeps your citizens away.") {}
        if (tile.isCityCenter()) {
            val otherCity = tile.owningCity()?.tryGetCityView()
            if (otherCity != null && otherCity != cityView)
                buttons.addButton("Move to city", isPrimary = true) { cityScreen.game.replaceCurrentScreen { CityScreen(otherCity) } }
        }
    }

    private fun addBuyTileButtons(tile: TileView, body: Table, buttons: MutableList<Actor>) {
        if (!cityScreen.canChangeState) return
        val price = cityView.getGoldCostOfTile(tile)
        val canAfford = cityView.viewingCiv().hasStatToBuy(Stat.Gold, price)
        val gold = cityView.viewingCiv().gold
        if (!canAfford)
            body.add(style.text("Currently you have [$gold] [Gold].", style.small, style.muted)).row()
        buttons.addButton("{Buy} ${price.tr()} ${Fonts.gold}", isPrimary = true,
            rejection = if (canAfford) null else "You need [${price - gold}] more [Gold]", binding = KeyboardBinding.BuyTile) {
            cityScreen.askToBuyTile(tile)
        }
        if (!TileBuyMenu.isUseful(cityView)) return
        buttons.addMoreButton { more ->
            object : TileBuyMenu(cityScreen, more) {
                override fun createContentTable() = super.createContentTable()?.sizedForTouch()
            }
        }
    }
    //endregion
}
