package com.unciv.ui.screens.cityscreen.panels

import com.unciv.models.UncivSound
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.stats.Stat
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.screens.cityscreen.CityScreen

/**
 *  What can be done with a city's queue, whatever it looks like.
 *  @param onChange Called right after, with what was added, if anything
 */
internal class ProductionActions(private val cityScreen: CityScreen, private val onChange: (added: IConstruction?) -> Unit) {
    private val cityView get() = cityScreen.cityView

    /** Position in the queue of the construction shown on the card, -1 if it isn't from the queue */
    var selectedQueueEntry = -1

    fun canMove(index: Int, isUp: Boolean): Boolean {
        val constructions = cityView.constructions
        val queue = constructions.constructionQueue
        val other = if (isUp) index - 1 else index + 1
        // "Produce gold" and the like stay at the end
        return index in queue.indices && other in queue.indices
            && constructions.getConstruction(queue[maxOf(index, other)]) !is PerpetualConstruction
    }

    fun moveQueueEntry(index: Int, isUp: Boolean) {
        val newIndex = (if (isUp) cityView.tryRaisePriority(index) else cityView.tryLowerPriority(index)) ?: return
        // The card keeps showing the same construction
        selectedQueueEntry = QueueSelection.afterSwap(selectedQueueEntry, index, newIndex)
        afterQueueChange()
    }

    fun removeFromQueue(index: Int) {
        if (!cityView.tryRemoveFromQueue(index, false)) return
        if (selectedQueueEntry == index) cityScreen.clearSelection()
        selectedQueueEntry = QueueSelection.afterRemoval(selectedQueueEntry, index)
        afterQueueChange()
    }

    /** What can be hurried or built may influence where citizens should work */
    private fun afterQueueChange() {
        cityView.tryReassignPopulation()
        onChange(null)
        cityScreen.updateAsync()
    }

    /** Selects an entry, or nothing if it is selected already */
    fun selectQueueEntry(index: Int) {
        if (selectedQueueEntry == index) {
            selectedQueueEntry = -1
            cityScreen.clearSelection()
        } else {
            cityScreen.selectConstructionFromQueue(index)
            selectedQueueEntry = index
        }
        cityScreen.panels!!.updateSelection()
    }

    fun canAddToQueue(construction: IConstruction): Boolean {
        val constructions = cityView.constructions
        return cityScreen.canCityBeChanged()
            && !constructions.isQueueFull()
            && constructions.isBuildable(construction)
            && !(construction is PerpetualConstruction && constructions.isBeingConstructedOrEnqueued(construction.name))
            && !(construction is Building && constructions.isBeingConstructedOrEnqueued(construction.name))
    }

    /** Why something that could be built can't be added, or `null` if that is obvious or said elsewhere */
    fun getAddRejection(construction: IConstruction): String? = when {
        !cityView.constructions.isBuildable(construction) -> null
        cityView.isPuppet() -> "Puppets decide themselves what they build. Annex the city first."
        cityView.constructions.isQueueFull() -> "The queue is full."
        else -> null
    }

    fun addToQueue(construction: IConstruction) {
        // The list may be older than the state
        if (!canAddToQueue(construction)) return
        if (construction is Building && construction.hasCreateOneImprovementUnique()) {
            cityScreen.startPickTileForCreatesOneImprovement(construction, Stat.Gold, false)
            return
        }
        cityScreen.stopPickTileForCreatesOneImprovement()
        SoundPlayer.play(getSound(construction))
        cityView.tryAddToQueue(construction.name)
        if (cityView.constructions.constructionQueue.first() == construction.name) cityView.tryReassignPopulation()
        cityScreen.game.settings.addCompletedTutorialTask("Pick construction")
        onChange(construction)
        cityScreen.updateAsync()
    }

    private fun getSound(construction: IConstruction) = when (construction) {
        is Building -> UncivSound.Construction
        is BaseUnit -> UncivSound.Promote
        PerpetualConstruction.Gold -> UncivSound.Coin
        PerpetualConstruction.Science -> UncivSound.Paper
        PerpetualConstruction.Culture -> UncivSound.Policy
        PerpetualConstruction.Faith -> UncivSound.Choir
        else -> UncivSound.Click
    }
}
