package com.unciv.ui.screens.pickerscreens.policytree

import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.Policy
import com.unciv.models.ruleset.Policy.PolicyBranchType
import com.unciv.models.ruleset.PolicyBranch
import com.unciv.models.ruleset.unique.GameContext
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import kotlin.math.ceil
import kotlin.math.max

/** State of a civilization's policies as the policy picker shows it */
class PolicyTreeModel(val civ: Civilization, private val canChangeState: Boolean) {
    enum class State(val title: String) {
        Adopted("Adopted"),
        /** Can be adopted right now */
        Adoptable("Can be adopted"),
        /** Only culture is missing */
        Open("Not enough Culture"),
        Locked("Locked")
    }

    val ruleset = civ.gameInfo.ruleset
    val branches: Collection<PolicyBranch> = ruleset.policyBranches.values
    private val manager = civ.policies

    val freePolicies get() = manager.freePolicies
    val storedCulture get() = manager.storedCulture
    val neededCulture get() = manager.getCultureNeededForNextPolicy()
    val isEverythingAdopted get() = manager.allPoliciesAdopted(checkEra = false)
    val canChange get() = canChangeState && civ.isCurrentPlayer() && !civ.isDefeated()

    fun isAdopted(policy: Policy) = manager.isAdopted(policy.name)

    fun stateOf(policy: Policy): State = when {
        isAdopted(policy) -> State.Adopted
        !manager.isAdoptable(policy) -> State.Locked
        manager.canAdoptPolicy() -> State.Adoptable
        else -> State.Open
    }

    fun canAdopt(policy: Policy) = canChange && stateOf(policy) == State.Adoptable

    /** Loading a ruleset drops a policy that shares its place with another one, but leaves it in the branch */
    fun membersOf(branch: PolicyBranch) = branch.policies.filter {
        it.policyBranchType == PolicyBranchType.Member && ruleset.policies[it.name] === it
    }
    fun completionOf(branch: PolicyBranch): Policy? = branch.policies.lastOrNull { it.policyBranchType == PolicyBranchType.BranchComplete }
    fun adoptedMembers(branch: PolicyBranch) = membersOf(branch).count(::isAdopted)

    /** Turns until the next policy can be paid for, `null` if that won't happen */
    fun turnsToNext(): String? {
        val missing = neededCulture - storedCulture
        val perTurn = civ.stats.statsForNextTurn.culture
        return when {
            missing <= 0 -> 0.tr()
            perTurn <= 0f -> null
            else -> max(1, ceil(missing / perTurn).toInt()).tr()
        }
    }

    fun isEraReached(branch: PolicyBranch) =
        (ruleset.eras[branch.era]?.eraNumber ?: 0) <= civ.getEraNumber()

    /** Conditions of [policy] that are not met, translated */
    private fun unmetConditions(policy: Policy): List<String> =
        policy.getMatchingUniques(UniqueType.OnlyAvailable, GameContext.IgnoreConditionals)
            .filter { !it.conditionalsApply(civ.state) }.map { it.getDisplayText().tr() }.toList() +
            policy.getMatchingUniques(UniqueType.Unavailable, civ.state).map { it.getDisplayText().tr() }

    /** Why [policy] can't be adopted now, translated. Empty if it can be, or already is. */
    fun reasons(policy: Policy): List<String> {
        if (isAdopted(policy)) return emptyList()
        if (policy.policyBranchType == PolicyBranchType.BranchComplete)
            return listOf("Comes with the last policy of this branch".tr())
        val reasons = ArrayList<String>()
        if (!isEraReached(policy.branch)) reasons += "{Unlocked at} {${policy.branch.era}}".tr()
        reasons += unmetConditions(policy)
        // One reason at a time: a policy deep in a locked branch would get a long list
        if (reasons.isEmpty()) policy.requires.orEmpty().filterNot(manager::isAdopted)
            .forEach { reasons += "Requires [$it]".tr() }
        if (reasons.isEmpty() && stateOf(policy) == State.Open)
            reasons += "[${neededCulture - storedCulture}] more Culture needed".tr() +
                (turnsToNext()?.let { " ($it${Fonts.turn})" } ?: "")
        return reasons
    }

    /** What [policy] does, one translated line per effect */
    fun effects(policy: Policy): List<String> = policy.uniqueObjects.filterNot {
        it.isHiddenToUsers() || it.type == UniqueType.OnlyAvailable || it.type == UniqueType.OneTimeGlobalAlert
    }.map { it.getDisplayText().tr() }

    /** Slow with many cities, not for the GL thread */
    fun adopt(policy: Policy) = manager.adopt(policy)
}
