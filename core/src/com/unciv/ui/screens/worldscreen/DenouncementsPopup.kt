package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PopupAlert
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.ImageWithCustomSize
import com.unciv.ui.popups.Popup
import com.unciv.ui.theme.LeaderPortraits

/**
 *  Many who denounce us in the same turn are one piece of news: one card with all their faces, one tap.
 *  There is no declaration of war on it, where a finger meant for "Very well" would find it; that goes through Diplomacy.
 */
class DenouncementsPopup(worldScreen: WorldScreen, alerts: List<PopupAlert>) : Popup(worldScreen) {

    init {
        val civ = worldScreen.selectedGameView.civView.getCiv()
        val denouncers = alerts.map { civ.gameInfo.getCivilization(it.value) }.filterNot { it.isDefeated() }.distinct()
        val stage = worldScreen.stage

        add("[${denouncers.size}] nations denounce you".toLabel(fontSize = 30, alignment = Align.center, hideIcons = true)
            .apply { wrap = true }).width(stage.width * 0.8f).padBottom(12f).row()

        val columns = if (stage.width > stage.height) 8 else 4
        val cellWidth = minOf(120f, stage.width * 0.84f / columns)
        val faces = Table()
        for ((index, denouncer) in denouncers.withIndex()) {
            faces.add(face(denouncer, cellWidth - 20f)).width(cellWidth).top().padBottom(10f)
            if (index % columns == columns - 1) faces.row()
        }
        add(faces).row()

        addCloseButton("Very well.") {
            civ.popupAlerts.removeAll(alerts.toSet())
            worldScreen.shouldUpdate = true
        }
    }

    private fun face(civ: Civilization, size: Float): Table {
        val cell = Table()
        // Loaded here and not while drawing, see LeaderPortraits
        val painted = LeaderPortraits.getName(civ.nation)?.let { name ->
            LeaderPortraits.getFace(name)?.let { texture ->
                ImageWithCustomSize(TextureRegion(texture)).apply { color = LeaderPortraits.getTint(name, civ.nation) }
            }
        }
        cell.add(painted ?: ImageGetter.getNationPortrait(civ.nation, size)).size(size).row()
        cell.add(civ.civName.tr(hideIcons = true).toLabel(fontSize = 15, alignment = Align.center, hideIcons = true)
            .apply { wrap = true }).width(size + 16f)
        return cell
    }

    companion object {
        /** From this many on they share a card */
        const val FROM = 3
    }
}
