package com.unciv.ui.screens.worldscreen.bottombar

import com.unciv.ui.components.UnitMovementMemoryType
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.actions.FloatAction
import com.badlogic.gdx.scenes.scene2d.actions.RelativeTemporalAction
import com.badlogic.gdx.scenes.scene2d.actions.SequenceAction
import com.badlogic.gdx.scenes.scene2d.actions.TemporalAction
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.WidgetGroup
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.logic.battle.AttackLog
import com.unciv.logic.map.HexMath
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.translations.tr
import com.unciv.ui.components.tilegroups.TileSetStrings
import com.unciv.ui.components.widgets.ShadowedLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DamageNumbers
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Fight3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Weapon
import com.unciv.utils.Concurrency
import com.unciv.view.CombatantView
import com.unciv.view.ForeignMapUnitView
import com.unciv.view.MapUnitCombatantView
import com.unciv.view.TileView


object BattleTableHelpers {
    /** Duration of the red-tint transition, used once per direction */
    private const val flashRedDuration = 0.2f
    /** Duration of the attacker displacement, used once per direction */
    private const val moveActorsDuration = 0.3f
    /** Max distance of the attacker displacement, in world coords */
    private const val moveActorsDisplacement = 10f
    /** If a mod provides attack animations (e.g. swinging a sword), they're played with this duration per frame */
    private const val attackAnimationFrameDuration = 0.1f
    /** Duration a damage number label is visible */
    private const val damageLabelDuration = 1.2f
    /** Size of a damage number label - currently fixed independednt of map zoom */
    private const val damageLabelFontSize = 40
    /** Total distance a damage number label is displaced upwards during that time in world coords */
    private const val damageLabelDisplacement = 90f
    /** Renaissance */
    private const val FIRST_ERA_OF_GUNS = 3
    private const val LAST_ERA_OF_BALLS = 3
    /** All other engines throw stones */
    private val ENGINES_WITH_ARROWS = setOf("Ballista", "Hwach'a")
    /** Fight as people on foot do, but what they fire is a shell */
    private val GUNS_IN_CLOSE_COMBAT = setOf("Anti-Tank Gun")


    class FlashRedAction(
        start: Float, end: Float,
        private val actorsToOriginalColors: Map<Actor, Color>
    ) : FloatAction(start, end, flashRedDuration, Interpolation.sine) {
        private fun updateRedPercent(percent: Float) {
            for ((actor, color) in actorsToOriginalColors)
                actor.color = color.cpy().lerp(Color.RED, start + percent * (end - start))
        }

        override fun update(percent: Float) = updateRedPercent(percent)
    }


    class MoveActorsAction(
        private val actorsToMove: List<Actor>,
        private val movementVector: Vector2
    ) : RelativeTemporalAction() {
        init {
            duration = moveActorsDuration
            interpolation = Interpolation.sine
        }
        override fun updateRelative(percentDelta: Float) {
            for (actor in actorsToMove) {
                actor.moveBy(movementVector.x * percentDelta, movementVector.y * percentDelta)
            }
        }
    }


    class AttackAnimationAction(
        private val attacker: CombatantView,
        defenderActors: List<Actor>,
        private val currentTileSetStrings: TileSetStrings
    ): SequenceAction() {
        init {
            if (defenderActors.any()) {
                val attackAnimationLocation = getAttackAnimationLocation()
                if (attackAnimationLocation != null) {
                    var i = 1
                    while (ImageGetter.imageExists(attackAnimationLocation + i)) {
                        val image = ImageGetter.getImage(attackAnimationLocation + i)

                        val defenderParentGroup = defenderActors.first().parent
                        addAction(Actions.run {
                            defenderParentGroup.addActor(image)
                        })
                        addAction(Actions.delay(attackAnimationFrameDuration))
                        addAction(Actions.removeActor(image))
                        i++
                    }
                }
            }
        }

        private fun getAttackAnimationLocation(): String? {
            fun TileSetStrings.getLocation(name: String) = getString(unitsLocation, name, "-attack-")

            if (attacker is MapUnitCombatantView) {
                val unitSpecificAttackAnimationLocation = currentTileSetStrings.getLocation(attacker.getCombatantName())
                if (ImageGetter.imageExists(unitSpecificAttackAnimationLocation + "1"))
                    return unitSpecificAttackAnimationLocation
            }

            val unitTypeAttackAnimationLocation = currentTileSetStrings.getLocation(attacker.getUnitType().name)
            if (ImageGetter.imageExists(unitTypeAttackAnimationLocation + "1"))
                return unitTypeAttackAnimationLocation
            return null
        }
    }


    /** The animation for the Damage labels */
    private class DamageLabelAnimation(actor: WidgetGroup) : TemporalAction(damageLabelDuration) {
        val startX = actor.x
        val startY = actor.y

        /* A tested version with smooth scale-out in addition to the alpha fade
        val width = actor.width
        val height = actor.height
        init {
            actor.isTransform = true
        }
        override fun update(percent: Float) {
            actor.color.a = Interpolation.fade.apply(1f - percent)
            val scale = Interpolation.smooth.apply(1f - percent)
            actor.setScale(scale)
            val x = startX + (1f - scale) * width / 2
            val y = startY + (1f - scale) * height / 2 +
                    Interpolation.smooth.apply(percent) * damageLabelDisplacement
            actor.setPosition(x, y)
        }
        */

        override fun update(percent: Float) {
            actor.color.a = Interpolation.fade.apply(1f - percent)
            actor.setPosition(startX, startY + percent * damageLabelDisplacement)
        }
        override fun end() {
            actor.remove()
        }
    }

    fun WorldScreen.battleAnimationDeferred(
        attacker: CombatantView, damageToAttacker: Int,
        defender: CombatantView, damageToDefender: Int
    ){
        // This ensures that we schedule the animation to happen AFTER the worldscreen.update(),
        //    where the spriteGroup of the attacker is created on the tile it moves to
        Concurrency.runOnGLThread { battleAnimation(attacker, damageToAttacker, defender, damageToDefender) }
    }

    /** Call before an attack is carried out, so that the 3D map can show it afterwards. Must be followed by [battleAnimationDeferred] or [cancelBattleAnimation]. */
    fun WorldScreen.prepareBattleAnimation(attacker: CombatantView, tileToAttackFrom: TileView, defender: CombatantView?) {
        if (defender == null) return
        mapHolder.map3d?.prepareFight(
            (attacker as? MapUnitCombatantView)?.getUnitView(), tileToAttackFrom, (defender as? MapUnitCombatantView)?.getUnitView(), defender.getTile(),
            cityHealth = if (defender.isCity()) defender.getHealth() else null
        )
    }

    private fun WorldScreen.eraOf(combatant: CombatantView): Int = when (combatant) {
        is MapUnitCombatantView -> combatant.getUnitView().getBaseUnit().era(gameInfo.ruleset)?.eraNumber ?: 0
        else -> combatant.getCivInfo().getEraNumber()
    }

    /** How the 3D map is to show an attack made by another player */
    internal fun WorldScreen.outcomeOf(attack: AttackLog.Entry): Fight3D.Outcome {
        val attacker = attack.attacker
        val era = if (attacker != null) attacker.baseUnit.era(gameInfo.ruleset)?.eraNumber ?: 0
            else gameInfo.tileMap[attack.from].getOwner()?.getEraNumber() ?: 0
        return Fight3D.Outcome(
            attack.damageToAttacker, attack.damageToDefender, attack.attackerDies, attack.defenderDies, attack.isRanged, attack.advances,
            isGunpowder = era >= FIRST_ERA_OF_GUNS, isExpended = attacker?.hasUnique(UniqueType.SelfDestructs) == true,
            weapon = weaponOf(attacker?.baseUnit, attack.isRanged, era),
            interceptDamage = attack.interception?.damage ?: 0,
            isWithdrawal = attack.withdrew,
            sweep = if (attack.isSweep) Fight3D.Sweep(attack.interception?.damageToInterceptor ?: 0, attack.interception?.interceptor?.isDestroyed == true) else null,
            answer = weaponOf(attack.defender?.baseUnit, false, attack.defender?.baseUnit?.era(gameInfo.ruleset)?.eraNumber ?: attack.defenderCiv.getEraNumber())
        )
    }

    /** @param unit `null` for a city */
    private fun weaponOf(unit: BaseUnit?, isRanged: Boolean, era: Int): Weapon {
        val hasGuns = era >= FIRST_ERA_OF_GUNS
        if (unit == null) return if (hasGuns) Weapon.Shell else Weapon.Arrow
        if (unit.isAirUnit()) return if (unit.unitType == "Fighter") Weapon.Bullet else Weapon.Bomb
        // The ships that close in have guns too
        if (!isRanged) return if (unit.unitType == "Armored" || unit.isWaterUnit && hasGuns || unit.name in GUNS_IN_CLOSE_COMBAT) Weapon.Shell else if (hasGuns) Weapon.Bullet else Weapon.Blade
        if (unit.isProbablySiegeUnit() && !unit.isWaterUnit && era <= LAST_ERA_OF_BALLS) return if (hasGuns) Weapon.Ball else if (unit.name in ENGINES_WITH_ARROWS) Weapon.Arrow else Weapon.Stone
        if (unit.isProbablySiegeUnit() || unit.isWaterUnit) return if (hasGuns) Weapon.Shell else Weapon.Stone
        return if (hasGuns) Weapon.Bullet else Weapon.Arrow
    }

    /** Call right after it. On the flat map there is only the notification. */
    fun WorldScreen.showAirSweep(attacker: ForeignMapUnitView) {
        val map3d = mapHolder.map3d ?: return
        val meeting = gameInfo.attackLog.lastInterception
        val isDown = attacker.getUnit().isDestroyed
        // After the map has been updated, as for attacks
        Concurrency.runOnGLThread {
            map3d.showFight(
                Fight3D.Outcome(
                    meeting?.damage ?: 0, 0, attackerDies = isDown, defenderDies = false, isRanged = true, advances = false, isGunpowder = true, weapon = Weapon.Bullet,
                    interceptDamage = meeting?.damage ?: 0,
                    sweep = Fight3D.Sweep(meeting?.damageToInterceptor ?: 0, meeting?.interceptor?.isDestroyed == true)
                ),
                meeting?.interceptor
            )
        }
    }

    fun WorldScreen.cancelBattleAnimation() {
        mapHolder.map3d?.cancelFight()
    }

    private fun WorldScreen.battleAnimation(
        attacker: CombatantView, damageToAttacker: Int,
        defender: CombatantView, damageToDefender: Int
    ) {
        val map3d = mapHolder.map3d
        val interception = gameInfo.attackLog.lastInterception
        // No damage to either side, and the defender has just moved of its own accord
        val isWithdrawal = damageToDefender == 0 && damageToAttacker == 0 && !attacker.isRanged() && !defender.isDefeated()
            && (defender as? MapUnitCombatantView)?.getUnitView()?.getMostRecentMoveType() == UnitMovementMemoryType.UnitWithdrew
        if (map3d != null) return map3d.showFight(
            Fight3D.Outcome(
                damageToAttacker, damageToDefender, attackerDies = attacker.isDefeated(), defenderDies = defender.isDefeated(),
                isRanged = attacker.isRanged(), advances = !attacker.isDefeated() && attacker.getTile() == defender.getTile(),
                isGunpowder = eraOf(attacker) >= FIRST_ERA_OF_GUNS,
                isExpended = attacker is MapUnitCombatantView && attacker.hasUnique(UniqueType.SelfDestructs),
                weapon = weaponOf((attacker as? MapUnitCombatantView)?.getUnitView()?.getBaseUnit(), attacker.isRanged(), eraOf(attacker)),
                interceptDamage = interception?.damage ?: 0,
                isWithdrawal = isWithdrawal,
                answer = weaponOf((defender as? MapUnitCombatantView)?.getUnitView()?.getBaseUnit(), false, eraOf(defender))
            ),
            interception?.interceptor
        )

        fun getMapActorsForCombatant(combatant: CombatantView): Sequence<Actor> =
            sequence {
                val tileGroup = mapHolder.tileGroups[combatant.getTile()]!!
                if (combatant.isCity()) {
                    val icon = tileGroup.layerImprovement.improvementIcon
                    if (icon != null) yield (icon)
                } else if (combatant is MapUnitCombatantView && !combatant.getUnitView().isAirUnit()) {
                    val slot = tileGroup.layerUnitArt.getSpriteSlot(combatant.getUnitView())
                    if (slot != null) yieldAll(slot.spriteGroup.children)
                }
            }


        val actorsToFlashRed =
                sequence {
                    if (damageToDefender != 0) yieldAll(getMapActorsForCombatant(defender))
                    if (damageToAttacker != 0) yieldAll(getMapActorsForCombatant(attacker))
                }.associateWith { it.color.cpy() }

        val actorsToMove = getMapActorsForCombatant(attacker).toList()

        val attackVectorHexCoords = defender.getTile().position().minus(attacker.getTile().position())
        val attackVectorWorldCoords = HexMath.hex2WorldCoords(attackVectorHexCoords)
            .nor()  // normalize vector to length of "1"
            .scl(moveActorsDisplacement)

        val attackerGroup = mapHolder.tileGroups[attacker.getTile()]!!
        val defenderGroup = mapHolder.tileGroups[defender.getTile()]!!
        val hideDefenderDamage = defender.isDefeated() &&
                attacker.getTile().position() == defender.getTile().position()

        stage.addAction(
            Actions.sequence(
                MoveActorsAction(actorsToMove, attackVectorWorldCoords),
                Actions.run {
                    createDamageLabel(damageToAttacker, attackerGroup, isOwnLoss(attacker))
                    if (isWithdrawal) createTextLabel("Withdrew".tr(), defenderGroup.stage,
                        defenderGroup.run { localToStageCoordinates(Vector2(width, height * 0.5f)) }, DamageNumbers.OTHERS_LOSS)
                    if (!hideDefenderDamage)
                        createDamageLabel(damageToDefender, defenderGroup, isOwnLoss(defender) && !isOwnLoss(attacker)) // it may have been conquered since
                },
                Actions.parallel( // While the unit is moving back to its normal position, we flash the damages on both units
                    MoveActorsAction(actorsToMove, attackVectorWorldCoords.cpy().scl(-1f)),
                    AttackAnimationAction(attacker,
                        if (damageToDefender != 0) getMapActorsForCombatant(defender).toList() else listOf(),
                        mapHolder.currentTileSetStrings
                    ),
                    AttackAnimationAction(
                        defender,
                        if (damageToAttacker != 0) getMapActorsForCombatant(attacker).toList() else listOf(),
                        mapHolder.currentTileSetStrings
                    ),
                    Actions.sequence(
                        FlashRedAction(0f,1f, actorsToFlashRed),
                        FlashRedAction(1f,0f, actorsToFlashRed)
                    )
                )
        ))
    }

    /** Someone who looks on without playing has nothing to lose */
    private fun WorldScreen.isOwnLoss(combatant: CombatantView): Boolean {
        val viewer = selectedGameView.civView.getCiv()
        return combatant.getCivInfo().getCiv() == viewer && !viewer.isSpectator()
    }

    private fun createDamageLabel(damage: Int, target: Actor, isOwnLoss: Boolean) {
        if (damage == 0) return

        createDamageLabel(damage, target.stage, target.run { localToStageCoordinates(Vector2(width, height * 0.5f)) }, isOwnLoss)
    }

    internal fun createDamageLabel(damage: Int, stage: Stage, position: Vector2, isOwnLoss: Boolean) =
        createTextLabel((-damage).tr(), stage, position, if (isOwnLoss) DamageNumbers.OWN_LOSS else DamageNumbers.OTHERS_LOSS)

    private fun createTextLabel(text: String, stage: Stage, position: Vector2, color: Color) {
        val container = ShadowedLabel(text, damageLabelFontSize, color)
        container.setPosition(position.x, position.y, Align.center)
        stage.addActor(container)

        container.addAction(DamageLabelAnimation(container))
    }

    fun getHealthBar(maxHealth: Int, currentHealth: Int, maxRemainingHealth: Int, minRemainingHealth: Int, forDefender: Boolean = false): Table {
        val healthBar = Table()
        val totalWidth = 120f
        fun addHealthToBar(image: Image, amount: Int) {
            val width = totalWidth * amount / maxHealth
            healthBar.add(image).size(width.coerceIn(0f, totalWidth),4f)
        }

        fun animateHealth(health: Image, healthDecreaseWidth: Float, move: Float) {
            health.addAction(Actions.sequence(
                Actions.sizeBy(healthDecreaseWidth, 0f),
                Actions.sizeBy(-healthDecreaseWidth, 0f, 0.5f)
            ))
            health.addAction(Actions.sequence(
                Actions.moveBy(-move, 0f),
                Actions.moveBy(move, 0f, 0.5f)
            ))
        }
        
        val damagedHealth = ImageGetter.getDot(Color.FIREBRICK)
        val remainingHealthDot = ImageGetter.getDot(Color.GREEN)
        val maybeDamagedHealth = ImageGetter.getDot(Color.ORANGE)
        val missingHealth = ImageGetter.getDot(ImageGetter.CHARCOAL)
        if (UncivGame.Current.settings.isContinuousRenderingNow) {
            maybeDamagedHealth.addAction(Actions.forever(Actions.sequence(
                Actions.color(Color.FIREBRICK, 0.7f),
                Actions.color(Color.ORANGE, 0.7f)
            )))
        }
        
        val healthDecreaseWidth = (currentHealth - minRemainingHealth) * totalWidth / 100 // Used for animation only
        if (forDefender) {
            addHealthToBar(missingHealth, maxHealth - currentHealth)
            addHealthToBar(damagedHealth, currentHealth - maxRemainingHealth)
            addHealthToBar(maybeDamagedHealth, maxRemainingHealth - minRemainingHealth)
            addHealthToBar(remainingHealthDot, minRemainingHealth)

            remainingHealthDot.toFront()
            animateHealth(remainingHealthDot, healthDecreaseWidth, healthDecreaseWidth)
        }
        else {
            addHealthToBar(remainingHealthDot, minRemainingHealth)
            addHealthToBar(maybeDamagedHealth, maxRemainingHealth - minRemainingHealth)
            addHealthToBar(damagedHealth, currentHealth - maxRemainingHealth)
            addHealthToBar(missingHealth, maxHealth - currentHealth)

            remainingHealthDot.toFront()
            animateHealth(remainingHealthDot, healthDecreaseWidth, 0f)
        }
        healthBar.pack()
        return healthBar
    }
}
