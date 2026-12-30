package com.unciv.ui.screens.worldscreen.bottombar

import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.battle.Battle
import com.unciv.logic.civilization.diplomacy.WarForecast
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.feel.Appear
import com.unciv.utils.Haptics
import com.unciv.GUI
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.extensions.addBorderAllowOpacity
import com.unciv.ui.components.extensions.addRoundCloseButton
import com.unciv.ui.components.extensions.fitName
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.setSize
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.utils.Display
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.clearUndoCheckpoints
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.battleAnimationDeferred
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.cancelBattleAnimation
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.getHealthBar
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.prepareBattleAnimation
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.showAirSweep
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.dimWithReason
import com.unciv.view.AttackableTileView
import com.unciv.ui.screens.worldscreen.UnavailableReason
import com.unciv.view.CityCombatantView
import com.unciv.view.CombatantView
import com.unciv.view.MapUnitCombatantView
import com.unciv.view.MapUnitView
import com.unciv.view.TileView
import com.unciv.view.View
import yairm210.purity.annotations.Pure
import yairm210.purity.annotations.Readonly
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class BattleTable(val worldScreen: WorldScreen) : Table() {


    init {
        isVisible = false
        skin = BaseScreen.skin
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/BattleTable",
            tintColor = BaseScreen.skinStrings.skinConfig.baseColor.apply { a = 0.8f }
        )

        defaults().pad(5f)
        pad(5f)
        touchable = Touchable.enabled
    }

    /** A phone has little map to spare: names and outcome only, the modifiers on request */
    private val isCompact get() = Display.isPhoneSized()
    private var showModifiers = false
    private val columnWidth get() = if (isCompact) 140f else quarterScreen

    /** The fight just had, until something else is tapped. Its forecast would only cover the fight, with a button that no longer works. */
    private var finishedFight: Pair<View<*>, TileView>? = null

    /** Call when the player taps the map, which may ask for the forecast again */
    fun forgetFinishedFight() {
        finishedFight = null
        outOfReach = null
    }

    /** Combatants are made anew for each question, units and cities are not */
    @Readonly
    private fun fighterOf(combatant: CombatantView): View<*> = when (combatant) {
        is MapUnitCombatantView -> combatant.getUnitView()
        is CityCombatantView -> combatant.getCityView()
    }

    @Readonly
    private fun isFinished(attacker: CombatantView): Boolean {
        val (fighter, target) = finishedFight ?: return false
        return fighter == fighterOf(attacker) && target == worldScreen.mapHolder.selectedTile && !attacker.canAttack()
    }

    private fun hide() {
        isVisible = false
        clear()
        pack()
    }

    fun update() {
        isNukePreview = false
        val attackerUnitView = tryGetAttackerUnit()
        val attackerCityView = if (attackerUnitView == null) worldScreen.bottomUnitTable.selectedCity else null
        if (attackerUnitView == null && attackerCityView == null) return hide()

        if (attackerUnitView != null) {
            val attacker = attackerUnitView.asCombatant()
            if (isFinished(attacker)) return hide()
            if (attackerUnitView.isNuclearWeapon()) {
                val selectedTileView = worldScreen.mapHolder.targetTile
                    ?: return hide() // no selected tile
                if (selectedTileView == attackerUnitView.getTile()) return hide() // mayUseNuke would test this again, but not actually seeing the nuke-yourself table just by selecting the nuke is nicer
                simulateNuke(attacker, selectedTileView)
            } else if (attackerUnitView.isPreparingAirSweep()) {
                val selectedTileView = worldScreen.mapHolder.targetTile
                    ?: return hide() // no selected tile
                simulateAirsweep(attacker, selectedTileView)
            } else {
                val defender = tryGetDefender() ?: return hide()
                // This seems inefficient as the tileToAttack is already known - but the method also calculates tileToAttackFrom
                val tileToAttackFromView = attackerUnitView.getAttackableEnemies(attackerUnitView.getUnit().movement.getDistanceToTiles())
                    .firstOrNull { it.getTileToAttack() == defender.getTile() }?.getTileToAttackFrom()
                    ?: attackerUnitView.getTile()
                simulateBattle(attacker, defender, tileToAttackFromView)
            }
        } else {
            val attacker = attackerCityView!!.asCombatant()
            if (isFinished(attacker)) return hide()
            val defender = tryGetDefender() ?: return hide()
            if (defender.isCity()) return hide()
            simulateBattle(attacker, defender, attacker.getTile())
        }

        if (!hasChildren()) return // Nothing to say but a toast
        val isNew = !isVisible
        isVisible = true
        worldScreen.collapseLensBar() // an attack is being weighed up
        pack()

        // Limit height - will force the reduction down to the modifier ScrollPanes
        // Calculating a cell maxHeight for the ScrollPanes before the pack might be faster, but this is simpler
        // Use a larget padding on top (10f) to make sure the addRoundCloseButton isn't clipped
        if (height > stage.height - 15f) {
            height = stage.height - 15f
            validate()
        }

        addBorderAllowOpacity(2f, ThemeStyles.lineColor(Color.WHITE))
        val close = addRoundCloseButton(this) {
            isVisible = false
            if (isNukePreview) worldScreen.shouldUpdate = true // the unit card comes back
        }
        if (isCompact) {
            enlargeTouchArea(close)
            dockAboveUnitPanel()
            if (isNew) Appear.play(this)
            return
        }

        // Centered, but shifted right off the unit panel where there's room
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        val unitTableRight = worldScreen.bottomUnitTable.x + worldScreen.getBottomLeftWidth() + 5f
        val centeredX = stage.width / 2 - width / 2
        var x = if (unitTableRight + width <= safeArea.x + safeArea.width) centeredX.coerceAtLeast(unitTableRight)
            else centeredX
        var y = safeArea.y + 5f
        if (GUI.isTouchPlatform) {
            // The turn button must always stay reachable
            val turnButton = worldScreen.turnCluster
            if (stage.width > stage.height) x = x.coerceAtMost(turnButton.x - width - 5f).coerceAtLeast(safeArea.x)
            else y = maxOf(y, turnButton.y + turnButton.height + 5f, worldScreen.getBottomLeftTop() + 5f)
                .coerceAtMost(safeArea.y + safeArea.height - height - 5f)
        }
        setPosition(x, y)
        if (isNew) Appear.play(this)
    }

    /** The round button is drawn small, a finger needs 44pt around it */
    private fun enlargeTouchArea(close: Group) {
        val target = Actor()
        val size = 72f
        target.setBounds(close.x + close.width / 2 - size / 2, close.y + close.height / 2 - size / 2, size, size)
        target.onClick { isVisible = false }
        addActor(target)
        close.toFront()
    }

    override fun act(delta: Float) {
        super.act(delta)
        // The unit panel and its actions are filled in after this card is
        if (isVisible && isCompact && !isNukePreview) dockAboveUnitPanel()
    }

    /** On a phone the card has one place, just above the unit panel and its actions, whatever the target:
     *  its button is where the thumb last found it. It may cover the map and its plates. */
    private fun dockAboveUnitPanel() {
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        val margin = 8f
        var x = safeArea.x + margin
        var y = worldScreen.getBottomLeftTop() + margin
        // Sideways it can reach up into the buttons for tech, policies and diplomacy: then it goes beside them
        val buttons = worldScreen.techPolicyAndDiplomacy
        if (stage.width > stage.height && y + height > buttons.y)
            x = max(x, buttons.x + buttons.width + margin)
        // The turn button must always stay reachable
        val turnButton = worldScreen.turnCluster
        if (x + width > turnButton.x) y = max(y, turnButton.y + turnButton.height + margin)
        // Below the top bar, the close button sticking out on top included. A tall card comes down over the actions
        val ceiling = min(safeArea.y + safeArea.height, worldScreen.topBar.y) - 15f
        setPosition(x, max(min(y, ceiling - height), safeArea.y + margin))
    }

    /** A target that cannot be reached gets one line, not a card with a button that does not work */
    private fun hideOutOfReach(attacker: CombatantView, target: TileView) {
        val asked = fighterOf(attacker) to target
        if (outOfReach != asked) ToastPopup("Out of range", worldScreen)
        outOfReach = asked
        hide()
    }

    /** What [hideOutOfReach] last told about, so that redrawing the screen does not repeat it */
    private var outOfReach: Pair<View<*>, TileView>? = null

    /** The selected unit, if it's eligible to attack (purely cosmetic checks - hide the battle table otherwise). */
    @Readonly
    private fun tryGetAttackerUnit(): MapUnitView? {
        val unit = worldScreen.bottomUnitTable.selectedUnit ?: return null
        if (unit.isCivilian() || unit.hasUnique(UniqueType.CannotAttack)) return null
        return unit
    }

    @Readonly
    private fun tryGetDefender(): CombatantView? {
        val selectedTileView = worldScreen.mapHolder.targetTile ?: return null // no selected tile
        return tryGetDefenderAtTile(selectedTileView, false)
    }

    @Readonly
    private fun tryGetDefenderAtTile(selectedTileView: TileView, includeFriendly: Boolean): CombatantView? {
        val defenderView = selectedTileView.getCombatant() ?: return null // no visible combatant in tile
        val attackerCivView = worldScreen.selectedGameView.civView

        if (!includeFriendly && defenderView.getCivInfo() == attackerCivView)
            return null  // no enemy combatant in tile

        return defenderView
    }

    private fun getIcon(combatantView: CombatantView) =
        (combatantView as? MapUnitCombatantView)?.let { UnitIconGroup(it.getUnitView(), 25f) }
            ?: ImageGetter.getNationPortrait(combatantView.getCivInfo().getNation(), 25f)

    private val quarterScreen get() = worldScreen.stage.width / 4

    private fun getModifierTable(key: String, value: Int) = Table().apply {
        val description = if (key.startsWith("vs "))
            ("vs [" + key.drop(3) + "]").tr()
        else key.tr()
        val percentage = (if (value > 0) "+" else "") + value + "%"
        val upOrDownLabel = if (value > 0f) "⬆".toLabel(Color.GREEN) // U+2B06 UPWARDS BLACK ARROW
        else "⬇".toLabel(Color.RED) // U+2B07 DOWNWARDS BLACK ARROW

        add(upOrDownLabel)
        val modifierLabel = "$percentage $description".toLabel(fontSize = 14).apply { wrap = true }
        add(modifierLabel).width(columnWidth - upOrDownLabel.minWidth)
    }

    private fun createModifiersScroll(modifiers: Iterable<Table>): ScrollPane {
        val wrapper = Table()
        wrapper.defaults().pad(2.5f)
        wrapper.top()
        for (modifier in modifiers)
            wrapper.add(modifier).row()
        return AutoScrollPane(wrapper, skin).apply {
            fadeScrollBars = false
            setScrollbarsVisible(true)
            setOverscroll(false, false)
            setScrollingDisabled(true, false)
        }
    }

    companion object {
        /** Whether a fight could end either way: each side can take enough damage to fall */
        @Pure
        fun mayBothFall(attackerHealth: Int, maxDamageToAttacker: Int,
                        defenderHealth: Int, maxDamageToDefender: Int, defenderFallsAt: Int = 0) =
            maxDamageToAttacker >= attackerHealth && maxDamageToDefender >= defenderHealth - defenderFallsAt
    }

    private fun simulateBattle(
        attacker: CombatantView, defender: CombatantView,
        tileToAttackFromView: TileView
    ) {
        clearChildren() // Not clear(), which would stop the table from fading in half way

        val attackerNameWrapper = Table()
        val attackerLabel = attacker.getCombatantName().toLabel(hideIcons = true)
        attackerNameWrapper.add(getIcon(attacker)).padRight(5f)
        val attackerNameCell = attackerNameWrapper.add(attackerLabel)
        add(attackerNameWrapper)

        val defenderNameWrapper = Table()
        val defenderLabel = Label(defender.getCombatantName().tr(hideIcons = true), skin)
        defenderNameWrapper.add(getIcon(defender)).padRight(5f)

        val defenderNameCell = defenderNameWrapper.add(defenderLabel)
        add(defenderNameWrapper).padRight(if (isCompact) 24f else 5f).row() // The close button sits on the corner

        if (isCompact) for ((label, cell) in listOf(attackerLabel to attackerNameCell, defenderLabel to defenderNameCell)) {
            val space = min(label.prefWidth, columnWidth - 30f)
            label.fitName(space)
            cell.width(space)
        }

        addSeparator().pad(0f)

        val attackIcon = if (attacker.isRanged()) Fonts.rangedStrength else Fonts.strength
        val defenceIcon =
            if (attacker.isRanged() && defender.isRanged() && !defender.isCity() && !(defender is MapUnitCombatantView && defender.getUnitView().isEmbarked()))
                Fonts.rangedStrength
            else Fonts.strength // use strength icon if attacker is melee, defender is melee, defender is a city, or defender is embarked
        val showDetails = !isCompact || showModifiers
        if (showDetails) {
            add(attacker.getAttackingStrength(defender).tr() + attackIcon)
            add(defender.getDefendingStrength(attacker).tr() + defenceIcon).row()
        }

        val attackerModifiers =
                attacker.getAttackModifiers(defender, tileToAttackFromView).map {
                    getModifierTable(it.key, it.value)
                }
        val defenderModifiers =
                if (!defender.isCity())
                    defender.getDefenceModifiers(attacker, tileToAttackFromView).map {
                        getModifierTable(it.key, it.value)
                    }
                else listOf()

        val hasModifiers = attackerModifiers.any() || defenderModifiers.any()
        if (showDetails) {
            add(createModifiersScroll(attackerModifiers)).pad(0f).uniformX().fillY()
            add(createModifiersScroll(defenderModifiers)).pad(0f).uniformX().fillY().row()
        }

        if (hasModifiers || !showDetails) {
            if (showDetails) addSeparator()
            val attackerStrength = attacker.getFinalAttackingStrength(defender, tileToAttackFromView).roundToInt()
            val defenderStrength = defender.getFinalDefendingStrength(attacker, tileToAttackFromView).roundToInt()
            add(attackerStrength.tr() + attackIcon)
            add(defenderStrength.tr() + defenceIcon).row()
        }

        // from Battle.addXp(), check for can't gain more XP from Barbarians
        if (attacker is MapUnitCombatantView && attacker.getUnitView().hasReachedMaxXPFromBarbarians() && defender.getCivInfo().isBarbarian()) {
            add("Cannot gain more XP from Barbarians".toLabel(fontSize = 16).apply { wrap = true }).width(columnWidth)
            row()
        }

        val defenderIsCivilian = defender is MapUnitCombatantView && defender.getUnitView().isCivilian()
        if (!attacker.isRanged() &&
                (defenderIsCivilian || defender.isCity() && defender.isDefeated())) {
            add()
            val defeatedText = when {
                !defenderIsCivilian -> "Occupied!"
                defender.hasUnique(UniqueType.Uncapturable) -> ""
                else -> "Captured!"
            }
            add(defeatedText.toLabel())
        } else {
            var maxDamageToDefender = attacker.calculateDamageToDefender(defender, tileToAttackFromView, 1f)
            var minDamageToDefender = attacker.calculateDamageToDefender(defender, tileToAttackFromView, 0f)

            val maxDamageToAttacker = attacker.calculateDamageToAttacker(defender, tileToAttackFromView, 1f)
            val minDamageToAttacker = attacker.calculateDamageToAttacker(defender, tileToAttackFromView, 0f)

            if (!defender.isCity() && attacker is MapUnitCombatantView && attacker.hasUnique(UniqueType.ExtraRangedAttack)) {
                add("Will perform an extra ranged attack".toLabel(fontSize = 16).apply { wrap = true }).width(columnWidth)
                row()

                val (maxExtraDamageToDefender, minExtraDamageToDefender) = attacker.getExtraRangedAttackBonusDamage(defender, tileToAttackFromView)
                maxDamageToDefender += maxExtraDamageToDefender
                minDamageToDefender += minExtraDamageToDefender
            }

            val attackerHealth = attacker.getHealth()
            val minRemainingLifeAttacker = max(attackerHealth-maxDamageToAttacker, 0)
            val maxRemainingLifeAttacker = max(attackerHealth-minDamageToAttacker, 0)

            val defenderHealth = defender.getHealth()
            val minRemainingLifeDefender = max(defenderHealth-maxDamageToDefender, 0)
            val maxRemainingLifeDefender = max(defenderHealth-minDamageToDefender, 0)

            add(getHealthBar(attacker.getMaxHealth(), attacker.getHealth(), maxRemainingLifeAttacker, minRemainingLifeAttacker))
            add(getHealthBar(defender.getMaxHealth(), defender.getHealth(), maxRemainingLifeDefender, minRemainingLifeDefender, true)).row()

            fun avg(vararg values: Int) = values.average().roundToInt()
            // Don't use original damage estimates - they're raw, before clamping to 0..max
            val avgDamageToDefender = avg(defenderHealth - minRemainingLifeDefender, defenderHealth - maxRemainingLifeDefender)
            val avgDamageToAttacker = avg(attackerHealth - minRemainingLifeAttacker, attackerHealth - maxRemainingLifeAttacker)

            // A missile is gone whatever the fight costs it
            if (attacker is MapUnitCombatantView && attacker.hasUnique(UniqueType.SelfDestructs))
                add("Used up".toLabel(Color.ORANGE))
            else if (minRemainingLifeAttacker == attackerHealth)
                add(attackerHealth.toLabel())
            else if (maxRemainingLifeAttacker == minRemainingLifeAttacker)
                add("$attackerHealth → $maxRemainingLifeAttacker ($avgDamageToAttacker)".toLabel()) // U+2192 RIGHTWARDS ARROW
            else
                add("$attackerHealth → $minRemainingLifeAttacker-$maxRemainingLifeAttacker (~$avgDamageToAttacker)".toLabel())

            if (minRemainingLifeDefender == maxRemainingLifeDefender) add("$defenderHealth → $maxRemainingLifeDefender ($avgDamageToDefender)".toLabel())
            else add("$defenderHealth → $minRemainingLifeDefender-$maxRemainingLifeDefender (~$avgDamageToDefender)".toLabel())

            // Then nothing of the above happens, and the attack is spent all the same
            val withdrawalChance = if (attacker is MapUnitCombatantView && defender is MapUnitCombatantView)
                Battle.withdrawalChance(MapUnitCombatant(attacker.getUnitView().getUnit()), MapUnitCombatant(defender.getUnitView().getUnit()))
                else null
            if (withdrawalChance != null) {
                row()
                add("May withdraw ([$withdrawalChance]%)".toLabel(Color.ORANGE, 16)).colspan(2)
            }
            // Each side's forecast is by itself, but a melee ends as soon as one side falls: "enemy dies" may not happen
            val isAttackerAtRisk = mayBothFall(attackerHealth, maxDamageToAttacker, defenderHealth, maxDamageToDefender,
                defenderFallsAt = if (defender.isCity()) 1 else 0)
            if (isAttackerAtRisk) {
                row()
                add("You may fall first".toLabel(Color.ORANGE, 16)).colspan(2)
            }
            val flyer = (attacker as? MapUnitCombatantView)?.getUnitView()?.getUnit()
            if (flyer != null && flyer.baseUnit.isAirUnit() && flyer.receivedInterceptDamageFactor() == 0f) {
                row()
                add("Interception cannot harm it".toLabel(fontSize = 16)).colspan(2)
            }
            // The health bars are about the fight alone, an interception comes on top of it
            val interception = (attacker as? MapUnitCombatantView)?.getUnitView()?.tryGetMapUnitView()
                ?.getPossibleInterceptDamage(defender) ?: 0
            if (interception > 0) {
                row()
                add("May be intercepted: up to [$interception] more damage".toLabel(Color.ORANGE, 16, Align.center)
                    .apply { wrap = true }).width(columnWidth * 2).colspan(2)
            }
        }

        row().pad(5f)

        val detailsButton = if (!isCompact || !hasModifiers) null
            else (if (showModifiers) "Less" else "Details").toTextButton().apply {
                onClick {
                    showModifiers = !showModifiers
                    update()
                }
            }

        if (!worldScreen.canChangeState) {
            if (detailsButton != null) add(detailsButton).colspan(2)
        } else {
            val attackText: String = if (attacker.isCity()) "Bombard" else "Attack"
            val attackButton = attackText.toTextButton().apply { color = Color.RED }

            var attackableTileView: AttackableTileView? = null

            if (attacker.canAttack()) {
                when (attacker) {
                    is MapUnitCombatantView -> {
                        val unitView = attacker.getUnitView().tryGetMapUnitView()!!
                        attackableTileView = unitView
                            .getAttackableEnemies(unitView.getUnit().movement.getDistanceToTiles())
                            .firstOrNull { it.getTileToAttack() == defender.getTile() }
                    }
                    is CityCombatantView -> {
                        val cityView = attacker.getCityView()
                        val canBombard = cityView.getBombardableTiles().contains(defender.getTile())
                        if (canBombard) {
                            val gameView = worldScreen.selectedGameView
                            attackableTileView = attacker.buildBombardAttackableTile(
                                defender.getTile(), defender,
                                gameView.civView.getCiv(), gameView.spectatorMode, gameView
                            )
                        }
                    }
                }
            }

            if (!worldScreen.isPlayersTurn || attackableTileView == null) {
                val tileMap = worldScreen.gameInfo.tileMap
                val target = tileMap[defender.getTile().position()]
                val reason = if (!worldScreen.isPlayersTurn) "It is not your turn" else when (attacker) {
                    is MapUnitCombatantView -> UnavailableReason.forAttack(
                        attacker.getUnitView().tryGetMapUnitView()!!.getUnit(), target)
                    is CityCombatantView -> UnavailableReason.forBombard(
                        tileMap[attacker.getTile().position()].getCity()!!, target)
                }
                if (isCompact && reason == "Out of range") return hideOutOfReach(attacker, defender.getTile())
                addUnavailableButton(attackButton, detailsButton, reason)
            } else {
                attackButton.onClick(UncivSound.Silent) {  // onAttackButtonClicked will do the sound
                    onAttackButtonClicked(attacker, defender, attackableTileView)
                }
                addButtons(attackButton, detailsButton)
            }
        }
    }

    private fun onAttackButtonClicked(
        attacker: CombatantView,
        defender: CombatantView,
        attackableTileView: AttackableTileView
    ) {
        worldScreen.collapseLensBar()
        worldScreen.prepareBattleAnimation(attacker, attackableTileView.getTileToAttackFrom(), defender)
        val canStillAttack = if (attacker is MapUnitCombatantView) attacker.getUnitView().tryGetMapUnitView()!!.tryMovePreparingAttack(attackableTileView) else true
        worldScreen.mapHolder.removeUnitActionOverlay() // the overlay was one of attacking
        // There was a direct worldScreen.update() call here, removing its 'private' but not the comment justifying the modifier.
        // My tests (desktop only) show the red-flash animations look just fine without.
        worldScreen.shouldUpdate = true
        worldScreen.clearUndoCheckpoints()
        //Gdx.graphics.requestRendering()  // Use this if immediate rendering is required

        if (!canStillAttack) return worldScreen.cancelBattleAnimation()

        if (!SoundPlayer.play(UncivSound(attacker.getCombatantName())))
            SoundPlayer.play(attacker.getAttackSound())

        val (damageToDefender, damageToAttacker) = when (attacker) {
            is MapUnitCombatantView -> attacker.getUnitView().tryGetMapUnitView()!!.attackOrNuke(attackableTileView)
            is CityCombatantView -> attacker.getCityView().tryGetCityView()!!.tryBombard(attackableTileView)
        }

        if (defender.getHealth() <= 0) Haptics.heavy() else Haptics.medium()

        worldScreen.battleAnimationDeferred(attacker, damageToAttacker, defender, damageToDefender)
        finishedFight = fighterOf(attacker) to attackableTileView.getTileToAttack()
        if (!attacker.canAttack()) hide()
    }


    /** A button that can't be used says why, below it and on tap */
    private fun addUnavailableButton(button: TextButton, detailsButton: TextButton?, reason: String) {
        button.label.color = Color.GRAY
        button.dimWithReason(reason)
        addButtons(button, detailsButton)
        row()
        add(reason.toLabel(Color.ORANGE, 16, Align.center)).colspan(2).padTop(4f)
    }

    private fun addButtons(button: TextButton, detailsButton: TextButton?) {
        if (detailsButton == null) {
            add(button).colspan(2)
            return
        }
        add(detailsButton)
        add(button)
    }

    private class NukeTarget(val name: String, val icon: Actor, val isOurs: Boolean)

    /** Cities and units within the blast that the player knows about, ours first */
    private fun getNukeTargets(targetTileView: TileView, blastRadius: Int): List<NukeTarget> {
        val ours = worldScreen.selectedGameView.civView
        return targetTileView.getVisibleTilesInDistance(blastRadius).flatMap { tileView ->
            val city = if (tileView.isCityCenter()) tileView.owningCity() else null
            listOfNotNull(
                city?.let {
                    NukeTarget(it.name, ImageGetter.getNationPortrait(it.owningCiv().getNation(), 25f), it.owningCiv() == ours)
                }
            ) + listOfNotNull(tileView.militaryUnit, tileView.civilianUnit).map {
                NukeTarget(it.name, UnitIconGroup(it, 25f), it.civ() == ours)
            }
        }.sortedByDescending { it.isOurs }.toList()
    }

    /** Whom the strike would bring into a war with us, or `null` if nobody new */
    private fun getNukeWarWarning(targetTileView: TileView, blastRadius: Int): String? {
        val us = worldScreen.selectedGameView.civView.getCiv()
        val target = us.gameInfo.tileMap[targetTileView.position()]
        val enemies = WarForecast.ofNuke(us, target, blastRadius)
        if (enemies.isEmpty()) return null
        val known = enemies.filter { us.knows(it) }
        val named = known.take(4).map { it.civName.tr(hideIcons = true) }
        val more = enemies.size - named.size
        return "This starts a war with [${enemies.size}] enemies".tr() + ": " + named.joinToString(", ") +
            (if (more > 0) ", " + "[$more] more".tr() else "")
    }

    /** On a phone, the preview of a nuclear strike takes the unit card's place, see [WorldScreen.arrangeNukePreview] */
    var isNukePreview = false
        private set

    private fun simulateNuke(attacker: MapUnitCombatantView, targetTileView: TileView) {
        isNukePreview = true
        val attackerView = attacker.getUnitView().tryGetMapUnitView()!!
        clearChildren() // Not clear(), which would stop the table from fading in half way

        val attackerNameWrapper = Table()
        val attackerLabel = attacker.getCombatantName().toLabel(hideIcons = true)
        attackerNameWrapper.add(getIcon(attacker)).padRight(5f)
        attackerNameWrapper.add(attackerLabel)
        // The close button sits on the top right corner: keep the name clear of it
        add(attackerNameWrapper).colspan(2).padLeft(28f).padRight(28f)

        val canNuke = attackerView.mayUseNuke(targetTileView)

        val blastRadius = attackerView.getNukeBlastRadius()

        row()

        add("Blast radius: [$blastRadius] tiles".toLabel(fontSize = 16)).colspan(2).row()
        val hits = getNukeTargets(targetTileView, blastRadius)
        // No scrolling: a list that goes on out of sight reads as complete. Our own come first, the rest is counted
        val list = Table()
        val stage = worldScreen.stage
        val lines = if (stage.height > stage.width) 6 else 3
        val shown = hits.sortedByDescending { it.isOurs }.take(lines)
        for (hit in shown) {
            val line = Table()
            line.add(hit.icon).padRight(5f)
            line.add(hit.name.toLabel(if (hit.isOurs) Color.SCARLET else Color.WHITE, 16, hideIcons = true))
            list.add(line).left().row()
        }
        if (hits.size > shown.size) list.add("[${hits.size - shown.size}] more".toLabel(fontSize = 16)).left().row()
        if (hits.isEmpty()) list.add("Nothing you can see is within reach".toLabel(fontSize = 16))
        add(list).colspan(2).row()
        if (hits.any { it.isOurs })
            add("This will hit your own cities or units!".toLabel(Color.SCARLET, 16, Align.center).apply { wrap = true })
                .width(columnWidth * 2).colspan(2).row()
        getNukeWarWarning(targetTileView, blastRadius)?.let {
            add(it.toLabel(Color.SCARLET, 16, Align.center, hideIcons = true).apply { wrap = true })
                .width(columnWidth * 2).colspan(2).row()
        }
        addSeparator().pad(0f)
        row().pad(5f)

        val attackButton = "NUKE".toTextButton().apply { color = Color.RED }

        val nukeReason = when {
            !worldScreen.isPlayersTurn -> "It is not your turn"
            !attackerView.canAttack() -> "Already attacked"
            !canNuke -> "Cannot strike this tile"
            else -> null
        }
        if (nukeReason == null) {
            attackButton.onClick(attacker.getAttackSound()) {
                val map3d = worldScreen.mapHolder.map3d
                // The blast in the middle of the screen, or half of it is out of sight in portrait
                worldScreen.mapHolder.panTo(targetTileView.position(), immediately = false)
                map3d?.showNuke(attacker.getUnitView(), targetTileView, blastRadius)
                attackerView.tryNuke(targetTileView)

                // The bomb is gone, and the world is not redrawn before it has arrived
                if (map3d != null) hide()

                if (map3d == null) {
                    val nukeCircle = ImageGetter.getCircle()
                    nukeCircle.setSize(10f)
                    nukeCircle.setOrigin(Align.center)
                    nukeCircle.addAction(Actions.sequence(
                        Actions.fadeOut(0f),
                        Actions.parallel(
                            Actions.fadeIn(1f, Interpolation.pow2In),
                            Actions.scaleTo(200f, 200f, 1f, Interpolation.linear),
                        ),
                        Actions.delay(1f),
                        Actions.fadeOut(1f, Interpolation.pow2Out),
                        Actions.removeActor()
                        )
                    )
                    val targetTileGroup = worldScreen.mapHolder.tileGroups[targetTileView]!!
                    nukeCircle.x = targetTileGroup.x
                    nukeCircle.y = targetTileGroup.y
                    worldScreen.mapHolder.addActorToTileGroupMap(nukeCircle)
                }

                worldScreen.mapHolder.removeUnitActionOverlay() // the overlay was one of attacking
                worldScreen.shouldUpdate = true
            }
            add(attackButton).colspan(2)
        } else addUnavailableButton(attackButton, null, nukeReason)
    }

    private fun simulateAirsweep(attacker: MapUnitCombatantView, targetTileView: TileView) {
        val attackerView = attacker.getUnitView().tryGetMapUnitView()!!
        clearChildren() // Not clear(), which would stop the table from fading in half way

        val attackerNameWrapper = Table()
        val attackerLabel = attacker.getCombatantName().toLabel(hideIcons = true)
        attackerNameWrapper.add(getIcon(attacker)).padRight(5f)
        attackerNameWrapper.add(attackerLabel)
        add(attackerNameWrapper)

        val canAttack = attackerView.canAttack()

        val defenderLabel = Label("???", skin)
        add(defenderLabel).row()

        addSeparator().pad(0f)

        val attackIcon = Fonts.rangedStrength
        add(attacker.getAttackingStrength().tr() + attackIcon)
        add("???$attackIcon").row()

        val attackerModifiers =
                attackerView.getAirSweepAttackModifiers().map {
                    getModifierTable(it.key, it.value)
                }

        add(createModifiersScroll(attackerModifiers)).pad(0f).uniformX().fillY()
        add().uniformX().row()

        add(getHealthBar(attacker.getMaxHealth(), attacker.getHealth(), attacker.getHealth(), attacker.getHealth()))
        add(getHealthBar(attacker.getMaxHealth(), attacker.getMaxHealth(), attacker.getMaxHealth(), attacker.getMaxHealth()))
        row().pad(5f)

        val attackButton = "Air Sweep".toTextButton().apply { color = Color.RED }

        val canReach = attackerView.getTilesInAttackRange().contains(targetTileView)

        val sweepReason = when {
            !worldScreen.isPlayersTurn -> "It is not your turn"
            !canAttack -> "Already attacked"
            !canReach -> "Out of range"
            else -> null
        }
        if (sweepReason == null) {
            attackButton.onClick(attacker.getAttackSound()) {
                worldScreen.mapHolder.map3d?.prepareFight(attackerView, attackerView.getTile(), null, targetTileView)
                attackerView.tryAirSweep(targetTileView)
                worldScreen.showAirSweep(attackerView)
                // As after an attack: no forecast of one on whoever is under the tap
                finishedFight = fighterOf(attacker) to targetTileView
                hide()
                worldScreen.mapHolder.removeUnitActionOverlay() // the overlay was one of attacking
                worldScreen.shouldUpdate = true
            }
            add(attackButton).colspan(2)
        } else if (isCompact && sweepReason == "Out of range") hideOutOfReach(attacker, targetTileView)
        else addUnavailableButton(attackButton, null, sweepReason)
    }
}
