package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Container
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.GUI
import com.unciv.models.UncivSound
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.colorFromRGB
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.setFontSize
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.feel.StatMemory
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onLongPress
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.ui.screens.overviewscreen.EspionageOverviewScreen
import com.unciv.ui.screens.pickerscreens.policytree.PolicyTreeScreen
import com.unciv.ui.screens.pickerscreens.TechButton
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.canUndo
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.restoreUndoCheckpoint

/** Game, tech, turns and progress as they were last seen. The screen is new each turn, so this is kept apart from it */
private data class SeenResearch(val game: String, val tech: String, val turns: String, val progress: Float)
private var seenResearch: SeenResearch? = null

/** A holder for Tech, Policies and Diplomacy buttons going in the top left of the WorldScreen just under WorldScreenTopBar */
class TechPolicyDiplomacyButtons(val worldScreen: WorldScreen) : Table(BaseScreen.skin) {
    private val fogOfWarButtonHolder = Container<Button?>()
    private val fogOfWarButton = "Fog of War".toTextButton()

    private val techButtonHolder = Container<Table?>()
    private val pickTechButton = Table(skin)
    private val pickTechLabel = "".toLabel(Color.WHITE, 30)

    private val policyButtonHolder = Container<Button?>()
    private val policyScreenButton = Button(skin)
    private val diplomacyButtonHolder = Container<Button?>()
    private val diplomacyButton = Button(skin)
    private val undoButtonHolder = Container<Button?>()
    private val undoButton = Button(skin)
    private val espionageButtonHolder = Container<Button?>()
    private val espionageButton = Button(skin)
    private val lensButtonHolder = Container<Table?>()
    private val quickLensHolder = Container<Table?>()
    private var shownLenses: Any? = null

    private val viewingCiv = worldScreen.selectedGameView.civView
    private val game = worldScreen.game

    /** Touch devices get one row of labelled chips, which leaves more of the map visible */
    private val isTouch = GUI.isTouchPlatform
    /** Icons alone, named while held */
    private val isIconsOnly = isTouch && worldScreen.game.settings.compactShortcutButtons
    /** What holding the research button says */
    private var techHint = ""

    init {
        defaults().left()
        if (isTouch) {
            add(fogOfWarButtonHolder).colspan(7).row()
            // Undo comes and goes, so it is at the end
            for (holder in listOf(techButtonHolder, policyButtonHolder, diplomacyButtonHolder,
                    espionageButtonHolder, lensButtonHolder, quickLensHolder, undoButtonHolder))
                add(holder)
            lensButtonHolder.onActivation { worldScreen.minimapWrapper.lensBar.toggleExpanded() }
            quickLensHolder.onActivation {
                val lensBar = worldScreen.minimapWrapper.lensBar
                lensBar.quickLens?.let { lensBar.toggle(it) }
            }
            if (isIconsOnly) {
                // A held button says what it is instead of doing it
                for ((holder, name) in listOf(policyButtonHolder to "Policies", diplomacyButtonHolder to "Diplomacy",
                        espionageButtonHolder to "Espionage", undoButtonHolder to "Undo"))
                    holder.onLongPress { HudHint.show(holder, name) }
                techButtonHolder.onLongPress { HudHint.show(techButtonHolder, techHint) }
                lensButtonHolder.onLongPress { HudHint.show(lensButtonHolder, "Lenses") }
                quickLensHolder.onLongPress {
                    worldScreen.minimapWrapper.lensBar.quickLens?.let { HudHint.show(quickLensHolder, it.label) }
                }
            }
        } else {
            add(fogOfWarButtonHolder).colspan(4).row()
            add(techButtonHolder).colspan(4).row()
            add(policyButtonHolder).padTop(10f).padRight(10f)
            add(diplomacyButtonHolder).padTop(10f).padRight(10f)
            add(espionageButtonHolder).padTop(10f).padRight(10f)
            add(undoButtonHolder).padTop(10f).padRight(10f)
            add().growX()  // Allows Policy and Diplo buttons to keep to the left
        }

        fogOfWarButton.label.setFontSize(30)
        fogOfWarButton.labelCell.pad(10f)
        fogOfWarButton.pack()
        fogOfWarButtonHolder.onActivation(UncivSound.Paper, KeyboardBinding.TechnologyTree) {
            worldScreen.fogOfWar = !worldScreen.fogOfWar
            worldScreen.shouldUpdate = true
        }

        pickTechButton.background = BaseScreen.skinStrings.getUiBackground("WorldScreen/PickTechButton", BaseScreen.skinStrings.roundedEdgeRectangleShape, colorFromRGB(7, 46, 43))
        pickTechButton.defaults().pad(20f)
        pickTechButton.add(pickTechLabel)
        techButtonHolder.onActivation(UncivSound.Paper, KeyboardBinding.TechnologyTree) {
            game.pushScreen{ TechTreeScreen.create(viewingCiv.getCiv()) }
        }

        fill(undoButton, "OtherIcons/Undo", "Undo")
        undoButton.onActivation(binding = KeyboardBinding.Undo) {
            handleUndo()
        }

        fill(policyScreenButton, "OtherIcons/Policies", "Policies")
        policyButtonHolder.onActivation(binding = KeyboardBinding.SocialPolicies) {
            game.pushScreen{ PolicyTreeScreen.create(worldScreen.selectedCiv, worldScreen.canChangeState) }
        }

        fill(diplomacyButton, "OtherIcons/DiplomacyW", "Diplomacy")
        diplomacyButtonHolder.onActivation(binding = KeyboardBinding.Diplomacy) {
            game.pushScreen{ DiplomacyScreen(worldScreen.selectedGameView.civView) }
        }

        if (game.gameInfo!!.isEspionageEnabled()) {
            fill(espionageButton, "OtherIcons/Espionage", "Espionage")
            espionageButtonHolder.onActivation(binding = KeyboardBinding.Espionage) {
                // We want to make sure to deselect a spy in the case that the player wants to cancel moving
                // the spy on the map screen by pressing this button
                if (worldScreen.bottomUnitTable.selectedSpy != null) {
                    worldScreen.bottomUnitTable.selectSpy(null)
                }
                game.pushScreen{ EspionageOverviewScreen(worldScreen.selectedCiv, worldScreen) }
            }
        }
    }

    private fun fill(button: Button, iconName: String, label: String) {
        if (!isTouch) {
            button.add(ImageGetter.getImage(iconName)).size(30f).pad(15f)
            return
        }
        button.style = Button.ButtonStyle() // the chip brings its own background
        val icon = (StatArt.painted(iconName) ?: ImageGetter.getImage(iconName)).apply { setSize(30f, 30f) }
        val chip = if (isIconsOnly) HudIcon(icon) else getChip(icon, label)
        button.add(chip).pad(0f).padRight(6f)
    }

    private fun getChip(icon: Actor, label: String, number: String? = null) = HudChip(icon, label, number)

    /** @param isHeld Keep the turns to the tech as they were last seen: a loss not yet shown would be told by them */
    fun update(isHeld: Boolean = false): Boolean {
        updateFogOfWarButton()
        updateTechButton(isHeld)
        updateUndoButton()
        updatePolicyButton()
        val result = updateDiplomacyButton()
        if (game.gameInfo!!.isEspionageEnabled())
            updateEspionageButton()
        updateLensButtons()
        pack()
        setPosition(worldScreen.safeAreaBoundsInWorld().x + 10f, worldScreen.topBar.y - height - 15f)
        return result
    }

    private fun updateFogOfWarButton() {
        if (viewingCiv.isSpectator()) {
            fogOfWarButtonHolder.actor = fogOfWarButton
            fogOfWarButtonHolder.touchable = Touchable.enabled
        } else {
            fogOfWarButtonHolder.touchable = Touchable.disabled
            fogOfWarButtonHolder.actor = null
        }
    }

    /** The turns to [tech] and how far along it is */
    private fun researchToShow(tech: String, isHeld: Boolean): SeenResearch {
        val game = StatMemory.keyOf(viewingCiv.getCiv())
        val before = seenResearch?.takeIf { isHeld && it.game == game && it.tech == tech }
        if (before != null) return before
        val manager = viewingCiv.getCiv().tech
        val progress = manager.researchOfTech(tech).toFloat() / manager.costOfTech(tech).coerceAtLeast(1)
        return SeenResearch(game, tech, viewingCiv.turnsToTech(tech), progress).also { seenResearch = it }
    }

    private fun updateTechButton(isHeld: Boolean) {
        techButtonHolder.touchable = Touchable.disabled
        techButtonHolder.actor = null
        if (worldScreen.gameInfo.ruleset.technologies.isEmpty() || viewingCiv.cities().isEmpty()) return
        techButtonHolder.touchable = Touchable.enabled

        val currentTech = viewingCiv.currentTechnologyName()
        if (isTouch) {
            if (currentTech != null || viewingCiv.canResearchTech() || viewingCiv.hasResearchedAnyTech()) {
                val science = { ImageGetter.getImage("StatIcons/Science").apply { setSize(30f, 30f) } }
                val chip = if (currentTech == null) {
                    val canPick = viewingCiv.canResearchTech()
                    techHint = if (canPick) "Pick a tech" else "Technologies"
                    if (isIconsOnly) HudIcon(science(), mark = if (canPick) "!" else null, isCalling = canPick)
                    else getChip(science(), "Technologies")
                } else {
                    val research = researchToShow(currentTech, isHeld)
                    techHint = "{$currentTech} ${research.turns}${Fonts.turn}"
                    val icon = ImageGetter.getTechIconPortrait(currentTech, 30f)
                    if (isIconsOnly) HudIcon(icon, mark = research.turns, progress = research.progress)
                    else getChip(icon, "{$currentTech}", "${research.turns}${Fonts.turn}")
                }
                techButtonHolder.actor = Table().apply { add(chip).padRight(6f) }
            }
        } else if (currentTech != null) {
            val innerButton = TechButton(currentTech, viewingCiv.getCiv().tech)
            innerButton.setButtonColor(colorFromRGB(7, 46, 43))
            techButtonHolder.actor = innerButton
            val turnsToTech = researchToShow(currentTech, isHeld).turns
            innerButton.text.setText(currentTech.tr(true))
            innerButton.turns.setText(turnsToTech + Fonts.turn)
        } else {
            val canResearch = viewingCiv.canResearchTech()
            if (canResearch || viewingCiv.hasResearchedAnyTech()) {
                // On touch devices the turn button prompts, this one is only navigation
                val text = if (canResearch && !GUI.isTouchPlatform) "{Pick a tech}!" else "Technologies"
                pickTechLabel.setText(text.tr())
                techButtonHolder.actor = pickTechButton
            }
        }
    }

    private fun updateUndoButton() {
        // Don't show the undo button if there is no action to undo
        if (worldScreen.canUndo()) {
            undoButtonHolder.touchable = Touchable.enabled
            undoButtonHolder.actor = undoButton
        } else {
            undoButtonHolder.touchable = Touchable.disabled
            undoButtonHolder.actor = null
        }
    }

    private fun updatePolicyButton() {
        // Don't show policies until they become relevant
        if (viewingCiv.hasAdoptedPolicies() || viewingCiv.canAdoptPolicy()) {
            policyButtonHolder.touchable = Touchable.enabled
            policyButtonHolder.actor = policyScreenButton
        } else {
            policyButtonHolder.touchable = Touchable.disabled
            policyButtonHolder.actor = null
        }
    }

    private fun updateDiplomacyButton(): Boolean {
        return if (viewingCiv.isDefeated() || viewingCiv.isSpectator()
                || !viewingCiv.hasMetAnyMajorCiv()
        ) {
            diplomacyButtonHolder.touchable = Touchable.disabled
            diplomacyButtonHolder.actor = null
            false
        } else {
            diplomacyButtonHolder.touchable = Touchable.enabled
            diplomacyButtonHolder.actor = diplomacyButton
            true
        }
    }

    private fun updateLensButtons() {
        val lensBar = worldScreen.minimapWrapper.lensBar
        if (!lensBar.isInTopRow) return
        val quickLens = lensBar.quickLens
        val state = Triple(quickLens, worldScreen.lensController.active, lensBar.isExpanded)
        if (state == shownLenses) return
        shownLenses = state
        lensButtonHolder.touchable = Touchable.enabled
        lensButtonHolder.actor = getLensButton("Lenses", "OtherIcons/Search", lensBar.isExpanded)
        quickLensHolder.touchable = if (quickLens == null) Touchable.disabled else Touchable.enabled
        quickLensHolder.actor = quickLens?.let {
            getLensButton(it.label, it.iconName, worldScreen.lensController.active == it)
        }
    }

    private fun getLensButton(label: String, iconName: String, isActive: Boolean): Table {
        val painted = StatArt.painted(iconName)
        val icon = (painted ?: ImageGetter.getImage(iconName)).apply { setSize(30f, 30f) }
        // Stat icons bring their own colors
        if (painted == null && !iconName.startsWith("StatIcons/") && isActive && isIconsOnly) icon.color = ImageGetter.CHARCOAL
        val button = if (isIconsOnly) HudIcon(icon, isActive = isActive) else getChip(icon, label)
        return Table().apply { add(button).padRight(6f) }
    }

    private fun updateEspionageButton() {
        if (worldScreen.selectedCiv.espionageManager.spyList.isEmpty()) {
            espionageButtonHolder.touchable = Touchable.disabled
            espionageButtonHolder.actor = null
        } else {
            espionageButtonHolder.touchable = Touchable.enabled
            espionageButtonHolder.actor = espionageButton
        }
    }

    private fun handleUndo() {
        undoButton.disable()
        worldScreen.restoreUndoCheckpoint()
    }

    override fun act(delta: Float) = super.act(delta)
    override fun draw(batch: Batch?, parentAlpha: Float) {
        super.draw(batch, parentAlpha)
    }
    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? = super.hit(x, y, touchable)
}
