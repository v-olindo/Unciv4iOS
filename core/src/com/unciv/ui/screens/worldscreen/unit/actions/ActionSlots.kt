package com.unciv.ui.screens.worldscreen.unit.actions

import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.models.UnitActionType.*

/**
 *  Which unit action goes where in the touch [UnitActionBar]. Each slot always means the same kind of thing,
 *  so buttons don't move under the player's finger when another unit gets selected.
 */
class ActionSlots(
    /** One entry per [Slot], `null` if the unit has nothing of that kind */
    val slots: List<UnitAction?>,
    /** Everything else that is harmless */
    val more: List<UnitAction>,
    /** Irreversible actions, shown apart */
    val destructive: List<UnitAction>
) {
    /** [Rest] is fortifying for those who fight and sleeping for the others: one place for both, always beside Skip.
     *  Only the first slot is often empty, so a gap is at the far end. */
    enum class Slot { Signature, Orders, Rest, Skip }

    operator fun get(slot: Slot) = slots[slot.ordinal]

    companion object {
        private val destructiveTypes = setOf(DisbandUnit, GiftUnit)

        /** What a unit is for, most urgent first */
        private val signature = listOf(Promote, FoundCity, ConstructImprovement, Repair, CreateImprovement,
            FoundReligion, EnhanceReligion, SpreadReligion, RemoveHeresy,
            HurryResearch, HurryPolicy, HurryWonder, HurryBuilding, ConductTradeMission, AddInCapital,
            Paradrop, AirSweep, SetUp, TriggerUnique)
        private val running = listOf(StopMovement, StopExploration, StopAutomation)
        private val fortify = listOf(Fortify, FortifyUntilHealed, Guard)
        private val sleep = listOf(Sleep, SleepUntilHealed)

        /**
         * @param actions All actions of one unit, most used first
         * @param isBuilder Builders are more often automated than sent exploring
         * @param defaultPage Upstream's preference between variants, for example healing when the unit is hurt
         */
        fun of(actions: List<UnitAction>, isBuilder: Boolean, defaultPage: (UnitActionType) -> Int): ActionSlots {
            val (destructive, routine) = actions.partition { it.type in destructiveTypes }
            fun first(types: List<UnitActionType>) =
                types.asSequence().mapNotNull { type -> routine.firstOrNull { it.type == type } }

            val orders = running + if (isBuilder) listOf(Automate, Explore) else listOf(Explore, Automate)
            fun preferred(types: List<UnitActionType>) =
                first(types).firstOrNull { defaultPage(it.type) == 0 } ?: first(types).firstOrNull()

            val slots = listOf(
                first(signature).firstOrNull { it.action != null } ?: first(signature).firstOrNull(),
                first(orders).firstOrNull(),
                preferred(fortify) ?: preferred(sleep),
                first(listOf(UnitActionType.Skip)).firstOrNull()
            )
            return ActionSlots(slots, routine.filter { action -> slots.none { it === action } }, destructive)
        }
    }
}
