package com.unciv.ui.screens.worldscreen.worker

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.models.UncivSound
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.SafeAreaViewport
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.civilopediascreen.CivilopediaScreen
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.recordUndoCheckpoint
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.unit.actions.UnitActionsFromUniques
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.ThemeStyles

/**
 *  Choosing what a worker builds, on a sheet beside the map (below it when upright), so that the tile stays in view.
 *  One tap on a card gives the order; a message then offers to take it back.
 *  Replaces ImprovementPickerScreen where the setting `improvementSheet` is on. See docs/ios-port/Worker-flow.md.
 */
internal class ImprovementSheet(
    private val worldScreen: WorldScreen,
    private val unit: MapUnit,
    private val tile: Tile,
    private val onAccept: () -> Unit
) : Popup(worldScreen, Scrollability.None) {
    private val model = ImprovementChoices(tile, unit)
    private val isPortrait = worldScreen.stage.height > worldScreen.stage.width
    private val style = PanelStyle(isPortrait)
    private val viewport = worldScreen.stage.viewport as SafeAreaViewport

    /** The choices are folded away while something is underway, so that it is not replaced by accident */
    private var isChanging = model.inProgress == null
    private var isLockedOpen = false
    private var mapScrollBefore: Vector2? = null

    private var sheetWidth = 0f

    /** Of the column with the turns: the word under the number is never broken, whatever the language and font size */
    private val turnsWidth = maxOf(72f, style.text("turns", style.small).prefWidth + 8f)

    private companion object {
        /** The same for "turns left", which may take two lines */
        const val LEFT_WIDTH = 170f
    }
    private val body = Table()
    private val scroll = com.unciv.ui.components.widgets.AutoScrollPane(body)
    private val backing = ImageGetter.getDot(BaseScreen.skinStrings.getNamedColor("ink-900", ImageGetter.CHARCOAL))
        .apply { touchable = Touchable.disabled }

    init {
        background = null // the map stays as it is
        clickBehindToClose = true
        keyShortcuts.add(KeyCharAndCode.BACK) { close() }
        innerTable.background = style.card()
        // The skin's panels let a little through, which over the map's own buttons reads as clutter
        super.addActorBefore(innerTable, backing)
        scroll.setOverscroll(false, false)
        scroll.setScrollingDisabled(true, false)
        closeListeners.add { mapScrollBefore?.let { worldScreen.mapHolder.restoreScroll(it) } }
    }

    fun show() {
        build()
        open()
        frameTile()
    }

    //region Placement

    /** In stage coordinates, out to the edges of the screen */
    private val sheetLeft get() = if (isPortrait) viewport.drawingBounds.x
        else safe.x + safe.width - sheetWidth
    private val sheetTop get() = if (isPortrait) safe.y + safe.height * 0.62f
        else viewport.drawingBounds.y + viewport.drawingBounds.height
    private val safe get() = viewport.safeAreaBoundsInWorld

    private fun widthForSheet() =
        if (isPortrait) viewport.drawingBounds.width else minOf(640f, safe.width * 0.48f)

    override fun layout() {
        val bounds = viewport.drawingBounds
        val right = bounds.x + bounds.width
        sheetWidth = widthForSheet()
        innerTable.setBounds(sheetLeft, bounds.y, right - sheetLeft, sheetTop - bounds.y)
        innerTable.validate()
        backing.setBounds(innerTable.x + 3f, innerTable.y + 3f, innerTable.width - 6f, innerTable.height - 6f)
    }

    /** The popup's usual centring would move the sheet */
    override fun onVisibleAreaChanged(visibleArea: com.badlogic.gdx.math.Rectangle) = invalidate()

    /** Moves the map so that the tile is in the middle of what the sheet leaves free */
    private fun frameTile() {
        val bounds = viewport.drawingBounds
        val free = if (isPortrait) Vector2(bounds.x + bounds.width / 2, (sheetTop + safe.y + safe.height - 80f) / 2)
            else Vector2((safe.x + sheetLeft) / 2, safe.y + safe.height / 2 - 30f)
        val tileView = worldScreen.selectedGameView.tileMapView.getTile(tile)
        mapScrollBefore = worldScreen.mapHolder.frameTile(tileView, free)
    }

    //endregion
    //region Contents

    private fun build() {
        sheetWidth = widthForSheet()
        innerTable.clear()
        innerTable.pad(0f)
        // Content stays clear of the notch and the home bar, the panel itself reaches the edges
        val bounds = viewport.drawingBounds
        val padRight = bounds.x + bounds.width - (safe.x + safe.width)
        val padLeft = if (isPortrait) safe.x - bounds.x else 0f
        val padTop = if (isPortrait) 0f else bounds.y + bounds.height - (safe.y + safe.height)
        val padBottom = safe.y - bounds.y
        val content = Table()
        val textWidth = minOf(sheetWidth, safe.width) - 32f
        content.add(header(textWidth)).growX().pad(12f, 16f, 6f, 12f).row()
        fillBody(textWidth)
        content.add(scroll).grow().row()
        innerTable.add(content).grow().pad(padTop, padLeft, padBottom, padRight)
    }

    private fun rebuild() {
        val y = scroll.scrollY
        fillBody(minOf(sheetWidth, safe.width) - 32f)
        body.invalidateHierarchy()
        invalidate()
        validate()
        scroll.layout()
        scroll.scrollY = y
        scroll.updateVisualScroll()
    }

    private fun header(width: Float): Table {
        val header = Table()
        header.defaults().left()
        val top = Table()
        val titleColumn = Table().apply { defaults().left() }
        val terrain = terrainInWords()
        titleColumn.add(terrain.toLabel(ThemeStyles.headingColor, style.title).apply { wrap = true })
            .width(width - 100f).row()
        titleColumn.add(statLine(model.currentStats, width - 100f)).row()
        top.add(titleColumn).expandX().left()
        val close = Table().apply {
            touchable = Touchable.enabled
            add(ImageGetter.getImage("OtherIcons/Close")).size(28f)
            onActivation { close() }
        }
        top.add(close).size(style.touch).top()
        header.add(top).growX().row()

        val owner = tile.getOwner()
        val resource = tile.tileResource?.takeIf { unit.civ.canSeeResource(it) }
        val line = Table().apply { defaults().left().padRight(10f) }
        if (resource != null) {
            val icon = ImageGetter.getResourcePortrait(resource.name, style.inline)
            icon.onClick { openCivilopedia(resource.makeLink()) }
            line.add(icon).size(style.inline).padRight(4f)
            line.add(style.text(resource.name, style.small, hideIcons = true))
        }
        val ownership = style.text(when {
            owner == null -> "Unowned tile"
            owner == unit.civ -> "Your tile"
            else -> "Tile owned by [${owner.civName}]"
        }, style.small, style.muted, hideIcons = true)
        if (owner != null) ownership.onClick { openCivilopedia(owner.nation.makeLink()) }
        line.add(ownership).height(style.touch).expandX()
        if (owner != null && owner.isCurrentPlayer()) tile.getCity()?.let { city ->
            val button = city.name.toTextButton(hideIcons = true)
            button.onClick {
                val cityView = worldScreen.selectedGameView.getCityView(city)
                close()
                worldScreen.game.pushScreen { CityScreen(cityView, null, cityView.tileView(tile)) }
            }
            line.add(button).height(style.touch).right().padRight(0f)
        }
        header.add(line).growX().row()
        return header
    }

    private fun terrainInWords(): String {
        val parts = ArrayList<String>()
        parts += tile.baseTerrain.plain()
        for (feature in tile.terrainFeatures) parts += feature.plain()
        if (tile.isAdjacentToRiver()) parts += "River".plain()
        val words = parts.joinToString(", ")
        return tile.improvement?.let { "$words · ${it.plain()}" } ?: words
    }

    private fun statLine(stats: com.unciv.models.stats.Stats, width: Float): Table {
        val table = Table()
        var used = 0f
        var row = Table()
        for ((stat, value) in stats) {
            if (value == 0f) continue
            val piece = Table()
            piece.add(ImageGetter.getStatIcon(stat.name)).size(style.inline).padRight(3f)
            piece.add("${value.short()} ${stat.name.plain()}".toLabel(Color.WHITE, style.small))
            piece.pack()
            if (used > 0f && used + piece.width > width) {
                table.add(row).left().row()
                row = Table()
                used = 0f
            }
            row.add(piece).padRight(12f)
            used += piece.width + 12f
        }
        if (used == 0f && table.cells.isEmpty) row.add(style.text("Nothing", style.small, style.muted))
        table.add(row).left()
        return table
    }

    /** Translated, without the little icons the game puts before names: here the picture stands beside them */
    private fun String.plain() = tr(hideIcons = true, hideStats = true)

    private fun Float.short() = if (this == toInt().toFloat()) toInt().tr() else tr()

    private fun fillBody(width: Float) {
        body.clear()
        body.top()
        body.defaults().growX().pad(4f, 12f, 4f, 12f)
        val cardWidth = width - 8f

        if (model.isReserved) body.add(style.wrapped("This tile is reserved for a wonder", style.body)).row()
        if (model.inProgress != null) body.add(progressCard(cardWidth)).row()
        repairCard(cardWidth)?.let { body.add(it).row() }

        if (!isChanging) return
        val available = model.choices.filter { it.isAvailable && !model.isReserved && it.improvement.name != model.inProgress }
        val recommended = model.recommended?.first
        fun section(title: String?, list: List<ImprovementChoices.Choice>) {
            if (list.isEmpty()) return
            if (title != null) body.add(style.text(title, style.small, style.muted)).padTop(10f).left().row()
            for (choice in list.sortedByDescending { it.improvement.name == recommended })
                body.add(card(choice, cardWidth)).minHeight(style.touch).row()
        }
        section(if (model.inProgress != null) "Build instead" else null,
            available.filter { it.section == ImprovementChoices.Section.Improvement })
        section("Clear the land", available.filter { it.section == ImprovementChoices.Section.Terrain })
        section("Roads", available.filter { it.section == ImprovementChoices.Section.Road })

        val locked = model.choices.filter { !it.isAvailable }
        if (locked.isNotEmpty()) lockedSection(locked, cardWidth)
        if (available.isEmpty() && locked.isEmpty() && model.inProgress == null)
            body.add(style.wrapped("There is nothing to build here", style.body, style.muted)).row()
    }

    private fun progressCard(width: Float): Table {
        val name = model.inProgress!!
        val improvement = tile.getTileImprovementInProgress()
        val card = Table().apply { background = style.rowSelected(); pad(10f, 12f, 10f, 12f) }
        val turns = tile.turnsToImprovement

        val top = Table()
        improvement?.let { top.add(ImageGetter.getImprovementPortrait(it.name, 48f)).size(48f).padRight(10f) }
        val words = Table().apply { defaults().left() }
        val doing = if (name.startsWith(Constants.remove) || name == Constants.repair) "Now: [$name]" else "Building: [$name]"
        words.add(style.wrapped(doing, style.body, ThemeStyles.headingColor, hideIcons = true))
            .width(width - LEFT_WIDTH - 24f - 58f).row()
        tile.improvementQueue.drop(1).firstOrNull()?.let {
            words.add(style.text("Then: [${it.improvement}]", style.small, style.muted, hideIcons = true)).row()
        }
        top.add(words).expandX().left()
        if (turns > 0) top.add(turnsBlock(turns, isLeft = true, width = LEFT_WIDTH)).right()
        card.add(top).growX().row()

        card.add(ProgressBar(model.progress(), width - 24f, style)).padTop(8f).padBottom(8f).row()

        val buttons = Table().apply { defaults().height(style.touch).growX().uniformX().pad(0f, 4f, 0f, 4f) }
        val keep = "Keep building".toTextButton()
        ThemeStyles.setPrimary(keep)
        keep.onClick { keepBuilding() }
        keep.keyShortcuts.add(KeyCharAndCode.RETURN)
        buttons.add(keep)
        val change = (if (isChanging) "Hide choices" else "Change").toTextButton()
        change.onClick {
            isChanging = !isChanging
            rebuild()
        }
        buttons.add(change)
        card.add(buttons).growX().row()

        if (!model.isReserved) {
            val stop = Table().apply {
                touchable = Touchable.enabled
                add(style.text("Stop building (work done is lost)", style.small, style.bad))
                onActivation(UncivSound.Click) { stop() }
            }
            card.add(stop).height(style.touch).growX()
        }
        return card
    }

    /** The number large, what it counts below it. @param isLeft of work already begun */
    private fun turnsBlock(turns: Int, isLeft: Boolean = false, width: Float = turnsWidth): Table {
        val block = Table()
        block.add(style.text(turns.tr(), 44, ThemeStyles.headingColor)).row()
        val word = (if (turns == 1) "turn" else "turns") + if (isLeft) " left" else ""
        val label = style.wrapped(word, style.small, style.muted)
        label.setAlignment(Align.center)
        block.add(label).width(width)
        return block
    }

    private fun repairCard(width: Float): Table? {
        if (!tile.isPillaged()) return null
        val action = UnitActionsFromUniques.getRepairAction(unit) ?: return null
        if (tile.improvementInProgress == Constants.repair) return null
        val pillaged = tile.getImprovementToRepair() ?: return null
        val card = baseCard()
        card.add(ImageGetter.getImprovementPortrait(pillaged.name, 48f)).size(48f).padRight(10f)
        card.add(style.wrapped("Repair [${pillaged.name}]", style.body, ThemeStyles.headingColor, hideIcons = true))
            .width(width - 48f - 24f - 10f - turnsWidth).left().expandX()
        card.add(turnsBlock(UnitActionsFromUniques.getRepairTurns(unit))).width(turnsWidth)
        val run = action.action
        if (run == null) card.color.a = 0.6f
        else card.onActivation {
            worldScreen.recordUndoCheckpoint()
            run()
            finish("Repairing [${pillaged.name}]", tile.turnsToImprovement)
        }
        return card
    }

    private fun baseCard() = Table().apply {
        background = style.row()
        pad(8f, 12f, 8f, 8f)
        touchable = Touchable.enabled
    }

    private fun card(choice: ImprovementChoices.Choice, width: Float): Table {
        val name = choice.improvement.name
        val recommended = model.recommended?.takeIf { it.first == name }
        // The "?" stands beside what starts the work, not inside it: a tap on a child is a tap on its parents too
        val frame = Table().apply { background = if (recommended != null) style.rowSelected() else style.row() }
        val card = Table().apply {
            pad(8f, 12f, 8f, 0f)
            touchable = Touchable.enabled
        }

        val textWidth = width - 48f - 10f - turnsWidth - style.touch * 0.8f - 24f
        val words = Table().apply { defaults().left() }
        words.add(style.wrapped(name, style.body, ThemeStyles.headingColor, hideIcons = true)).width(textWidth).row()
        fun note(text: String, color: Color = Color.WHITE) =
            words.add(style.wrapped(text, style.small, color, hideIcons = true)).width(textWidth).row()
        if (recommended != null) note(when (recommended.second) {
            ImprovementChoices.Reason.Resource -> "Recommended: connects [${choice.provides}]"
            ImprovementChoices.Reason.ClearsTheWay -> "Recommended: clears the way"
            ImprovementChoices.Reason.Automation -> "Recommended: best for this tile"
        }, style.accent)
        if (choice.changes.isNotEmpty()) words.add(changeLine(choice.changes, textWidth)).padTop(2f).row()
        if (choice.provides != null && recommended?.second != ImprovementChoices.Reason.Resource)
            note("Provides [${choice.provides}]", style.good)
        choice.loses?.let { note("Loses [$it]", style.bad) }
        choice.removalFirst?.let { note("First: [${it.name}]", style.muted) }
        choice.replaces?.let { note("Replaces [$it]", style.muted) }
        if (choice.isOutOfCityRange) note("Not in city work range", style.bad)
        if (model.inProgress != null) note("[${model.inProgress}] progress is lost", style.bad)

        card.add(ImageGetter.getImprovementPortrait(name, 48f)).size(48f).padRight(10f)
        card.add(words).left().expandX()
        card.add(turnsBlock(choice.turns)).width(turnsWidth)

        card.onActivation { start(choice) }
        card.onRightClick { openCivilopedia(choice.improvement.makeLink()) }
        choice.shortcutKey?.let { key -> card.keyShortcuts.add(key) { start(choice) } }
        frame.add(card).growX().minHeight(style.touch)
        frame.add(infoButton(choice)).size(style.touch * 0.8f, style.touch).padRight(8f)
        return frame
    }

    /** The upstream screen showed a description on selecting; here the whole card starts the work */
    private fun infoButton(choice: ImprovementChoices.Choice): Actor {
        val button = Table()
        button.touchable = Touchable.enabled
        val circle = ImageGetter.getImage("OtherIcons/Question")
        circle.color = style.muted
        button.add(circle).size(26f)
        button.onActivation { openCivilopedia(choice.improvement.makeLink()) }
        return button
    }

    private fun changeLine(changes: List<ImprovementChoices.Change>, width: Float): Table {
        val table = Table()
        var row = Table()
        var used = 0f
        for (change in changes) {
            val piece = Table()
            piece.add(ImageGetter.getStatIcon(change.stat.name)).size(style.inline).padRight(3f)
            piece.add("${change.before.short()} ${Fonts.rightArrow} ${change.after.short()} ${change.stat.name.plain()}"
                .toLabel(if (change.after > change.before) style.good else style.bad, style.small))
            piece.pack()
            if (used > 0f && used + piece.width > width) {
                table.add(row).left().row()
                row = Table()
                used = 0f
            }
            row.add(piece).padRight(10f)
            used += piece.width + 10f
        }
        table.add(row).left()
        return table
    }

    private fun lockedSection(locked: List<ImprovementChoices.Choice>, width: Float) {
        val needsResearchOnly = locked.all { choice -> choice.problems.all { it.first.startsWith("Research") || it.first.startsWith(Constants.remove) } }
        val title = if (needsResearchOnly) "Needs research" else "Not possible yet"
        val header = Table().apply {
            background = style.section()
            touchable = Touchable.enabled
            add(style.text("{$title} (${locked.size})".tr(), style.body, style.muted)).left().expandX().padLeft(12f)
            add(ImageGetter.getImage("OtherIcons/ForwardArrow").apply {
                setSize(20f, 20f)
                setOrigin(Align.center)
                rotation = if (isLockedOpen) -90f else 0f
            }).size(20f).padRight(14f)
            onActivation {
                isLockedOpen = !isLockedOpen
                rebuild()
            }
        }
        body.add(header).height(style.touch).padTop(10f).row()
        if (!isLockedOpen) return
        for (choice in locked) {
            val row = baseCard()
            row.add(ImageGetter.getImprovementPortrait(choice.improvement.name, 32f)).size(32f).padRight(10f)
            val words = Table().apply { defaults().left() }
            words.add(style.wrapped(choice.improvement.name, style.small, hideIcons = true)).width(width - 100f).row()
            for ((text, _) in choice.problems)
                words.add(style.wrapped(text, style.small, style.muted, hideIcons = true)).width(width - 100f).row()
            row.add(words).left().expandX()
            val link = choice.problems.firstNotNullOfOrNull { it.second } ?: choice.improvement.makeLink()
            row.onActivation { openCivilopedia(link) }
            body.add(row).minHeight(style.touch).row()
        }
    }

    //endregion
    //region What taps do

    private fun openCivilopedia(link: String) {
        if (link.isEmpty()) return
        worldScreen.game.pushScreen { CivilopediaScreen(worldScreen.gameInfo.ruleset, link = link) }
    }

    private fun start(choice: ImprovementChoices.Choice) {
        if (!worldScreen.canChangeState || model.isReserved) return
        worldScreen.recordUndoCheckpoint()
        model.start(choice)
        finish("Building [${choice.improvement.name}]", choice.turns)
    }

    private fun keepBuilding() {
        if (worldScreen.canChangeState && unit.action != null) unit.action = null // wake up a sleeping worker
        close()
        worldScreen.shouldUpdate = true
    }

    private fun stop() {
        if (!worldScreen.canChangeState) return
        val name = model.inProgress
        worldScreen.recordUndoCheckpoint()
        model.stop()
        close()
        worldScreen.shouldUpdate = true
        UndoNotice.show(worldScreen, "Stopped: [$name]".plain(), true)
    }

    private fun finish(what: String, turns: Int) {
        close()
        val word = if (turns == 1) "turn" else "turns"
        UndoNotice.show(worldScreen, "{$what} · ${turns.tr()} {$word}".plain(), true)
        onAccept()
        worldScreen.shouldUpdate = true
    }

    //endregion
}

/** A bar saying how much of a job is done */
private class ProgressBar(fraction: Float, width: Float, style: PanelStyle) : Table() {
    init {
        val height = 12f
        val groove = ImageGetter.getDot(Color(0f, 0f, 0f, 0.55f))
        val fill: Image = ImageGetter.getDot(style.accent)
        val bar = com.badlogic.gdx.scenes.scene2d.Group()
        bar.setSize(width, height)
        groove.setSize(width, height)
        fill.setSize(width * fraction.coerceIn(0.02f, 1f), height)
        bar.addActor(groove)
        bar.addActor(fill)
        add(bar).size(width, height)
    }
}
