package com.unciv.ui.screens.worldscreen.moments

import com.unciv.UncivGame
import com.unciv.logic.city.City
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.Civilization
import com.unciv.ui.screens.worldscreen.AlertToast
import com.unciv.ui.screens.worldscreen.WorldScreen

/** Celebrates milestones on the world screen. See docs/ios-port/Reward-moments.md. */
object Moments {
    private val tracker = MomentTracker()

    /** A city the player gave back to its founder, which never stays among their own */
    fun announceLiberation(civ: Civilization, city: City) =
        tracker.announce(civ, Moment(MomentKind.CityLiberated, city.name, city.foundingCivObject!!.civName, city.location))

    /**
     *  Shows what [civ] achieved since the last call, the way the player wants it.
     *  @return `true` if this opened a popup, so that others have to wait
     */
    fun showPending(worldScreen: WorldScreen, civ: Civilization): Boolean {
        if (civ.isSpectator()) return false
        val moments = MomentQueue.ordered(collect(civ))
        if (moments.isEmpty()) return false
        val setting = UncivGame.Current.settings.rewardMoments
        if (setting == MomentSetting.Full) {
            MomentPopup(worldScreen, civ, MomentQueue(moments))
            return true
        }
        // The victory screen follows at once, nobody would see a toast below it
        val toasts = setting.toasts(moments).filterNot { it.kind == MomentKind.Victory || it.kind == MomentKind.Defeat }
        if (toasts.isNotEmpty()) AlertToast.show(worldScreen, toasts.map { MomentContent.toastText(it, civ) })
        return false
    }

    /**
     *  Our own achievements come before what the others did: a finished wonder does not wait behind their fights.
     *  Only what arrives as an alert; all else is collected with [showPending] once the replay is over.
     *
     *  @return `true` if this opened a popup
     */
    fun showRewardsFirst(worldScreen: WorldScreen, civ: Civilization): Boolean {
        if (civ.isSpectator() || UncivGame.Current.settings.rewardMoments != MomentSetting.Full) return false
        val alerts = civ.popupAlerts.filter { it.type == AlertType.WonderBuilt }
        if (alerts.isEmpty()) return false
        civ.popupAlerts.removeAll(alerts.toSet())
        MomentPopup(worldScreen, civ, MomentQueue(alerts.map { wonderBuilt(civ, it.value) }))
        return true
    }

    /**
     *  The victory is seen before the question what to do with the city.
     *  @return `true` if this opened a popup; the question stays waiting behind it
     */
    fun showConquestFirst(worldScreen: WorldScreen, civ: Civilization): Boolean {
        if (civ.isSpectator() || UncivGame.Current.settings.rewardMoments != MomentSetting.Full) return false
        val conquest = nextConquest(civ) ?: return false
        MomentPopup(worldScreen, civ, MomentQueue(listOf(conquest)))
        return true
    }

    /** @return the first conquest awaiting its decision that has not been told yet */
    fun nextConquest(civ: Civilization, tracker: MomentTracker = this.tracker): Moment? {
        for (alert in civ.popupAlerts) {
            if (alert.type != AlertType.CityConquered) continue
            val city = civ.gameInfo.getCities().firstOrNull { it.id == alert.value } ?: continue
            if (!tracker.tellConquest(civ, city)) continue
            return Moment(MomentKind.CityCaptured, city.name, city.name, city.location, civ.cities.size + 1)
        }
        return null
    }

    private fun wonderBuilt(civ: Civilization, wonder: String): Moment {
        val city = civ.cities.firstOrNull { it.cityConstructions.isBuilt(wonder) }
        return Moment(MomentKind.WonderBuilt, wonder, city?.name.orEmpty(), city?.location)
    }

    /**
     *  A war can draw in a dozen at once, which is one piece of news. Those who declared war on us have sent an
     *  alert, told apart here from everybody we are newly at war with, which the tracker reports.
     */
    private fun mergeWars(civ: Civilization, moments: ArrayList<Moment>, fromState: List<String>) {
        val fromAlerts = moments.filter { it.kind == MomentKind.WarDeclared }
        if (fromAlerts.isEmpty() && fromState.isEmpty()) return
        moments.removeAll(fromAlerts)
        fun idOf(subject: String) = civ.gameInfo.civilizations.firstOrNull { it.civID == subject || it.civName == subject }?.civID ?: subject
        val declared = fromAlerts.map { idOf(it.subject) }.distinct()
        val all = (declared + fromState).distinct()
        // Our own declaration with nobody joining is no news to us
        if (declared.isEmpty() && all.size < 2) return
        val isOurDoing = all.any { it !in declared }
        moments += Moment(MomentKind.WarDeclared, all.first(), number = if (isOurDoing) 1 else 0, others = all.drop(1))
    }

    /** Takes the alerts that became moments from [civ], and adds what changed since the last call */
    fun collect(civ: Civilization, tracker: MomentTracker = this.tracker): List<Moment> {
        val moments = ArrayList<Moment>()
        val gameInfo = civ.gameInfo
        for (alert in civ.popupAlerts.toList()) {
            moments += when (alert.type) {
                AlertType.TechResearched -> if (alert.value in gameInfo.ruleset.technologies) Moment(MomentKind.TechResearched, alert.value) else null
                AlertType.GoldenAge -> Moment(MomentKind.GoldenAgeBegun, subject = alert.value, location = civ.getCapital()?.location, number = civ.goldenAges.turnsLeftForCurrentGoldenAge)
                AlertType.WonderBuilt -> wonderBuilt(civ, alert.value)
                AlertType.WarDeclaration ->
                    if (gameInfo.getCivilization(alert.value).isDefeated()) null
                    else Moment(MomentKind.WarDeclared, alert.value)
                else -> continue
            } ?: run {
                civ.popupAlerts.remove(alert)
                continue
            }
            civ.popupAlerts.remove(alert)
        }
        moments += tracker.update(civ)
        mergeWars(civ, moments, tracker.newEnemies)
        if (!gameInfo.oneMoreTurnMode && (civ.isDefeated() || gameInfo.checkForVictory()) && tracker.isFirstEnd(civ))
            moments += Moment(if (gameInfo.victoryData?.winningCiv == civ.civID) MomentKind.Victory else MomentKind.Defeat,
                location = civ.getCapital()?.location)
        return moments
    }
}
