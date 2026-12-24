package com.unciv.ui.screens.worldscreen.moments

import com.unciv.logic.civilization.Notification
import com.unciv.logic.city.City
import com.unciv.logic.map.HexCoord
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.managers.ReligionState
import com.unciv.models.ruleset.Policy
import java.util.Collections
import java.util.IdentityHashMap
import kotlin.math.abs

/**
 *  Finds milestones by comparing a civilization with how it looked the last time.
 *
 *  This keeps them out of the game logic and out of saves.
 */
class MomentTracker {
    private class LostCity(val name: String, val location: HexCoord, val isCapital: Boolean, val isBeingRazed: Boolean)

    private class Civilian(val name: String, val location: HexCoord)

    private class Snapshot(civ: Civilization) {
        val turn = civ.gameInfo.turns
        val era = civ.getEra()
        val isGoldenAge = civ.goldenAges.isGoldenAge()
        val cities = civ.cities.mapTo(HashSet()) { it.id }
        val enemies = civ.getCivsAtWarWith().filterNot { it.isBarbarian }.mapTo(LinkedHashSet()) { it.civID }
        /** What would be told if one of them were lost */
        val lostWithThem = civ.cities.associate { it.id to LostCity(it.name, it.location, it.isCapital(), it.isBeingRazed) }
        val completedBranches = civ.policies.getAdoptedPolicies().filterTo(HashSet()) { Policy.isBranchCompleteByName(it) }
        val religionState = civ.religionManager.religionState
        val naturalWonders = civ.naturalWonders.toHashSet()
        val greatPeople = civ.units.getCivUnits().filter { it.isGreatPerson() }.mapTo(HashSet()) { it.id }
        val civilians = civ.units.getCivUnits().filter { it.isCivilian() }.associate { it.id to Civilian(it.name, it.currentTile.position) }
        /** Those there are now: what one of them reports has been looked at. They stay until the turn ends. */
        val reports: MutableSet<Notification> = Collections.newSetFromMap(IdentityHashMap<Notification, Boolean>())
            .apply { addAll(civ.notifications) }
        /** Wonders our cities have put production into */
        val unfinishedWonders = civ.cities.flatMap { it.cityConstructions.inProgressConstructions.filterValues { done -> done > 0 }.keys }
            .filterTo(HashSet()) { civ.gameInfo.ruleset.buildings[it]?.isWonder == true }
    }

    private val snapshots = HashMap<String, Snapshot>()
    private val lineages = HashMap<String, Any>()

    /** A save that has been loaded is compared with nothing: what is missing from it has not been lost */
    private fun forgetIfLoaded(civ: Civilization) {
        // Online, every turn of the others arrives as a new file
        if (civ.gameInfo.gameParameters.isOnlineMultiplayer) return
        val key = civ.gameInfo.gameId + civ.civID
        val before = lineages.put(key, civ.gameInfo.lineage)
        if (before == null || before === civ.gameInfo.lineage) return
        snapshots.remove(key)
        announced.remove(key)
        toldConquests.removeAll { it.startsWith(key) }
        endedGames.remove(key)
    }
    private val endedGames = HashSet<String>()

    /** Those we are at war with since the last [update], also by our own doing, about which there is no alert */
    var newEnemies: List<String> = emptyList()
        private set

    /** @return what [civ] achieved since the last call. Nothing for the first call, or if that was not in this or the last turn. */
    fun update(civ: Civilization): List<Moment> {
        forgetIfLoaded(civ)
        val key = civ.gameInfo.gameId + civ.civID
        val told = announced.remove(key).orEmpty()
        val now = Snapshot(civ)
        newEnemies = emptyList()
        val before = snapshots.put(key, now) ?: return told
        if (abs(now.turn - before.turn) > 1) return told
        return told + compare(civ, before, now)
    }

    private val announced = HashMap<String, ArrayList<Moment>>()

    private fun captureReport(unit: String) = Regex("""An enemy \[(.+)] has (captured|destroyed) our \[${Regex.escape(unit)}]""")

    private val toldConquests = HashSet<String>()

    /** A conquest is celebrated before the player says what becomes of the city, so it is not announced again when it
     *  joins. @return `true` only the first time */
    fun tellConquest(civ: Civilization, city: City): Boolean {
        forgetIfLoaded(civ)
        return toldConquests.add(civ.gameInfo.gameId + civ.civID + city.id)
    }

    /** For what no comparison can tell, to be returned by the next [update] */
    fun announce(civ: Civilization, moment: Moment) {
        announced.getOrPut(civ.gameInfo.gameId + civ.civID) { ArrayList() }.add(moment)
    }

    /** @return `true` only once per game and civilization */
    fun isFirstEnd(civ: Civilization) = endedGames.add(civ.gameInfo.gameId + civ.civID)

    private fun compare(civ: Civilization, before: Snapshot, now: Snapshot): List<Moment> {
        val moments = ArrayList<Moment>()

        for (city in civ.cities) {
            if (city.id in before.cities) continue
            val previousOwner = civ.gameInfo.civilizations.firstOrNull { it.civID == city.previousOwner }
            val kind = when {
                previousOwner == null -> if (city.foundingCivObject == civ) MomentKind.CityFounded else continue
                // City.hasJustBeenConquered is reset before the city becomes ours. What was at war with us did not sell or marry.
                civ.isAtWarWith(previousOwner) ->
                    if (city.foundingCivObject == civ) MomentKind.CityLiberated else MomentKind.CityCaptured
                else -> continue
            }
            if (kind == MomentKind.CityCaptured && civ.gameInfo.gameId + civ.civID + city.id in toldConquests) continue
            moments += Moment(kind, city.name, city.name, city.location, civ.cities.size)
        }

        newEnemies = (now.enemies - before.enemies).toList()

        // One that is gone may have founded a city or been spent: only the game's own report tells that it was taken
        val reports = civ.notifications.filter { it !in before.reports }.mapTo(ArrayList()) { it.text }
        for (id in before.civilians.keys - now.civilians.keys) {
            val civilian = before.civilians[id]!!
            val report = reports.firstOrNull { captureReport(civilian.name).matches(it) } ?: continue
            reports.remove(report) // one report, one of them
            val (captor, deed) = captureReport(civilian.name).matchEntire(report)!!.destructured
            moments += Moment(MomentKind.CivilianLost, civilian.name, captor, civilian.location, if (deed == "destroyed") 1 else 0)
        }

        for (id in before.cities - now.cities) {
            val lost = before.lostWithThem[id]!!
            val city = civ.gameInfo.getCities().firstOrNull { it.id == id }
            // We were burning it down ourselves: that is no defeat
            if (city == null && lost.isBeingRazed) {
                moments += Moment(MomentKind.CityRazed, lost.name, location = lost.location)
                continue
            }
            // One given away or traded is no news, one gone altogether was destroyed
            if (city != null && !civ.isAtWarWith(city.civ)) continue
            moments += Moment(MomentKind.CityLost, lost.name, city?.civ?.civName.orEmpty(), lost.location,
                if (lost.isCapital) 1 else 0)
        }

        for (name in now.naturalWonders - before.naturalWonders) {
            val tile = civ.gameInfo.tileMap.tileList.firstOrNull { it.naturalWonder == name }
            moments += Moment(MomentKind.NaturalWonderFound, name, location = tile?.position)
        }

        for (unit in civ.units.getCivUnits())
            if (unit.isGreatPerson() && unit.id !in before.greatPeople)
                moments += Moment(MomentKind.GreatPersonBorn, unit.baseUnit.name, unit.instanceName.orEmpty(),
                    if (unit.hasTile()) unit.getTile().position else null)

        if (now.era.eraNumber > before.era.eraNumber) moments += Moment(MomentKind.EraEntered, now.era.name, location = civ.getCapital()?.location)
        if (before.isGoldenAge && !now.isGoldenAge) moments += Moment(MomentKind.GoldenAgeEnded)

        for (name in now.completedBranches - before.completedBranches)
            moments += Moment(MomentKind.PolicyBranchCompleted, name.removeSuffix(Policy.branchCompleteSuffix))

        val religion = civ.religionManager.religion
        val holyCity = civ.religionManager.getHolyCity()
        if (religion != null && now.religionState > before.religionState) when (now.religionState) {
            ReligionState.Pantheon -> moments += Moment(MomentKind.PantheonFounded, religion.name, location = civ.getCapital()?.location)
            ReligionState.Religion -> moments += Moment(MomentKind.ReligionFounded, religion.name, holyCity?.name.orEmpty(), holyCity?.location)
            ReligionState.EnhancedReligion -> moments += Moment(MomentKind.ReligionEnhanced, religion.name, location = holyCity?.location)
            else -> {}
        }

        // Production for a wonder that is gone gets removed when our turn starts
        for (wonder in before.unfinishedWonders - now.unfinishedWonders) {
            val city = civ.gameInfo.getCities().firstOrNull { it.cityConstructions.isBuilt(wonder) } ?: continue
            if (city.civ == civ) continue
            val isKnown = civ.knows(city.civ) && civ.hasExplored(city.getCenterTile())
            moments += Moment(MomentKind.WonderLost, wonder, if (isKnown) city.name else "")
        }
        return moments
    }
}
