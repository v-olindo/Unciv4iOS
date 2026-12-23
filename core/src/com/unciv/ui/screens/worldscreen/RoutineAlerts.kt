package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.utils.TimeUtils
import com.badlogic.gdx.utils.Timer
import com.unciv.GUI
import com.unciv.UncivGame
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.DiplomacyAction
import com.unciv.logic.civilization.NotificationCategory
import com.unciv.logic.civilization.NotificationIcon
import com.unciv.logic.civilization.PopupAlert
import com.unciv.logic.civilization.diplomacy.Demand
import com.unciv.models.translations.tr
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.popups.Popup
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.ColorMarkupLabel
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import yairm210.purity.annotations.Readonly
import java.util.EnumSet

/**
 * Alerts that only inform the player are not worth blocking play for: they are shown as a
 * short-lived toast and are kept in the notification list. Everything that asks for a choice,
 * or is a rare big moment, stays an [AlertPopup].
 */
object RoutineAlerts {

    @Readonly
    private fun isMajorCiv(civID: String, viewingCiv: Civilization) =
        viewingCiv.gameInfo.civilizations.firstOrNull { it.civID == civID }?.isMajorCiv() == true

    /** @return `true` for alerts that need no decision and are shown as a toast instead of an [AlertPopup] */
    @Readonly
    fun isRoutine(alert: PopupAlert, viewingCiv: Civilization): Boolean = when (alert.type) {
        AlertType.FirstContact,
        AlertType.BorderConflict,
        AlertType.TilesStolen,
        AlertType.CitySettledNearOtherCivDespiteOurPromise,
        AlertType.ReligionSpreadDespiteOurPromise,
        AlertType.AttackedUsDespitePromise,
        AlertType.AcceptingDemand,
        AlertType.RejectingDemand,
        AlertType.GoldenAge -> true

        // The end of a great power is a rare moment: its leader says their last words, with the face of the defeated.
        // City-states go with a toast
        AlertType.Defeated -> !isMajorCiv(alert.value, viewingCiv)

        // The research that brings us into a new era keeps its popup, it is the only "new era" moment there is
        AlertType.TechResearched -> !startedNewEra(alert.value, viewingCiv)

        // These have choices with consequences (note SpyingOnUsDespiteOurPromise is presented as a demand)
        AlertType.DemandToStopSettlingCitiesNear,
        AlertType.DemandToStopSpreadingReligion,
        AlertType.DemandToStopSpyingOnUs,
        AlertType.SpyingOnUsDespiteOurPromise,
        AlertType.DemandToNotAttackUs,
        AlertType.DeclarationOfFriendship,
        AlertType.Denounced,
        AlertType.BulliedProtectedMinor,
        AlertType.AttackedProtectedMinor,
        AlertType.AttackedAllyMinor,
        AlertType.CityConquered,
        AlertType.CityTraded,
        AlertType.DiplomaticMarriage,
        AlertType.RecapturedCivilian,
        AlertType.Event,
        // Big moments
        AlertType.WarDeclaration,
        AlertType.WonderBuilt,
        AlertType.StartIntro,
        AlertType.GameHasBeenWon -> false
    }

    @Readonly
    private fun startedNewEra(techName: String, viewingCiv: Civilization): Boolean {
        val tech = viewingCiv.gameInfo.ruleset.technologies[techName] ?: return false
        val notificationText = "You have entered the [${tech.era()}]!"
        return viewingCiv.notifications.any { it.text == notificationText }
    }

    private val toldMoves = HashSet<String>()

    /** A move order that was given up is easy to miss among the notifications, so it gets a toast as well. Once each. */
    fun newlyStoppedMoves(viewingCiv: Civilization): List<String> {
        val game = viewingCiv.gameInfo
        return viewingCiv.notifications
            .filter { it.category == NotificationCategory.Units && " stopped moving: " in it.text }
            .filter { toldMoves.add("${game.gameId}/${game.turns}/${viewingCiv.civID}/${it.text}") }
            .map { it.text }
    }

    /** A civ we have not been introduced to yet but that has declared war on us, as happens with city-states:
     *  its first contact has to be shown before the war, so it becomes a popup of its own. */
    @Readonly
    fun contactBeforeWar(viewingCiv: Civilization): PopupAlert? {
        val gameInfo = viewingCiv.gameInfo
        // War alerts name the civ by ID or by name, depending on the kind of war
        val enemies = viewingCiv.popupAlerts.filter { it.type == AlertType.WarDeclaration }.map { it.value }.toSet()
        if (enemies.isEmpty()) return null
        return viewingCiv.popupAlerts.firstOrNull { alert ->
            alert.type == AlertType.FirstContact && gameInfo.getCivilization(alert.value)
                .let { (it.civID in enemies || it.civName in enemies) && !it.isDefeated() }
        }
    }

    /** Removes all routine alerts from [viewingCiv], shows them in one toast and makes sure each has a notification */
    fun showPending(worldScreen: WorldScreen, viewingCiv: Civilization) {
        val routine = viewingCiv.popupAlerts.filter { isRoutine(it, viewingCiv) }
        val stopped = newlyStoppedMoves(viewingCiv)
        if (routine.isEmpty() && stopped.isEmpty()) return
        val messages = stopped + routine.mapNotNull { consume(it, viewingCiv) }
        for (alert in routine) viewingCiv.popupAlerts.remove(alert)
        worldScreen.shouldUpdate = true // show the new notifications
        if (messages.isEmpty()) return
        AlertToast.show(worldScreen, messages)
        worldScreen.notificationColumn?.alreadyToasted(messages)
    }

    /**
     * Plays the sounds the popup would have played and adds a notification where the game logic doesn't.
     * @return The untranslated toast text, or `null` if the alert is obsolete
     */
    fun consume(alert: PopupAlert, viewingCiv: Civilization): String? {
        val gameInfo = viewingCiv.gameInfo
        val music = UncivGame.Current.musicController
        if (alert.type == AlertType.GoldenAge) {
            music.chooseTrack(viewingCiv.civName, MusicMood.Golden, MusicTrackChooserFlags.setSpecific)
            return "You have entered a Golden Age!"
        }
        if (alert.type == AlertType.TechResearched) {
            music.chooseTrack(alert.value, MusicMood.Researched, MusicTrackChooserFlags.setSpecific)
            return "Research of [${alert.value}] has completed!"
        }

        val otherCiv = gameInfo.getCivilization(alert.value)
        if (alert.type == AlertType.Defeated) {
            music.chooseTrack(otherCiv.civName, MusicMood.Defeat, EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
            music.playVoice("${otherCiv.civName}.defeated")
            return if (otherCiv.isMajorCiv()) "The civilization of [${otherCiv.civName}] has been destroyed!"
                else "The City-State of [${otherCiv.civName}] has been destroyed!"
        }
        if (otherCiv.isDefeated()) return null

        val text = when (alert.type) {
            AlertType.FirstContact -> {
                music.chooseTrack(otherCiv.civName, MusicMood.themeOrPeace, MusicTrackChooserFlags.setSpecific)
                music.playVoice("${otherCiv.civName}.introduction")
                "We have encountered [${otherCiv.civName}]!"
            }
            AlertType.BorderConflict -> "{${otherCiv.civName}}: {Remove your troops in our border immediately!}"
            AlertType.TilesStolen -> "{${otherCiv.civName}}: {Those lands were not yours to take. This has not gone unnoticed.}"
            AlertType.CitySettledNearOtherCivDespiteOurPromise ->
                "{${otherCiv.civName}}: {${Demand.DoNotSettleNearUs.violationNoticedText}}"
            AlertType.ReligionSpreadDespiteOurPromise ->
                "{${otherCiv.civName}}: {${Demand.DoNotSpreadReligion.violationNoticedText}}"
            AlertType.AttackedUsDespitePromise ->
                "{${otherCiv.civName}}: {${Demand.DoNotAttackUs.violationNoticedText}}"
            AlertType.AcceptingDemand -> "{${otherCiv.civName}}: {${otherCiv.nation.acceptingDemand
                .ifEmpty { "We will comply, but our consent is given grudgingly." }}}"
            AlertType.RejectingDemand -> "{${otherCiv.civName}}: {${otherCiv.nation.neutralRejectingDemand
                .ifEmpty { "Your demands are in poor taste. We shall decide this matter on our own." }}}"
            else -> return null
        }

        // Demand replies already come with their own notification from the diplomacy logic
        val hasOwnNotification = alert.type == AlertType.AcceptingDemand || alert.type == AlertType.RejectingDemand
        if (!hasOwnNotification && viewingCiv.notifications.none { it.text == text })
            viewingCiv.addNotification(text, DiplomacyAction(otherCiv), NotificationCategory.Diplomacy,
                otherCiv.civName, NotificationIcon.Diplomacy)
        return text
    }
}

/** A tappable message near the top of the world screen that doesn't block input elsewhere and goes away by itself */
class AlertToast private constructor(private val messages: List<String>) : Table(BaseScreen.skin) {
    companion object {
        private const val secondsPerMessage = 2.5f
        private const val minSeconds = 4f
        private const val maxSeconds = 9f
        private const val fadeSeconds = 0.4f

        fun show(worldScreen: WorldScreen, newMessages: List<String>) {
            val stage = worldScreen.stage
            val previous = stage.actors.filterIsInstance<AlertToast>().firstOrNull()
            val messages = (previous?.messages.orEmpty() + newMessages).distinct()
            previous?.remove()

            val toast = AlertToast(messages)
            val textWidth = stage.width * 0.4f
            for (message in messages) {
                val label = ColorMarkupLabel(message, ThemeStyles.textColorOn("WorldScreen/AlertToast"))
                label.wrap = true
                label.setAlignment(Align.center)
                toast.add(label).width(textWidth).pad(3f).row()
            }
            toast.pack()
            toast.place(worldScreen)
            stage.addActor(toast)
            toast.moveJustBelow(worldScreen.battleTable) // Cards and their buttons stay on top
            worldScreen.shouldUpdate = true // notification texts make room
        }
    }

    /** Where it covers no city banner and as little of the HUD as possible */
    fun place(worldScreen: WorldScreen) {
        placedBelow = worldScreen.getToastTop()
        val position = worldScreen.getToastPosition(width, height)
        setPosition(position.x, position.y)
    }

    private var hiddenForReplay = false
    private var placedBelow = 0f

    /*
     * Timed by the clock, not by an Action: the stage counts at most 1/30 s per drawn frame, so at a few
     * frames per second a toast stayed ten times as long. And nothing needs drawing while it waits.
     */
    private var millisLeft = 0f
    /** When the time last counted, 0 while it does not run */
    private var countingSince = 0L

    private val dueFrame = object : Timer.Task() {
        override fun run() = Gdx.graphics.requestRendering()
    }

    private fun setCounting(counting: Boolean) {
        val now = TimeUtils.millis()
        if (countingSince != 0L) millisLeft -= now - countingSince
        countingSince = if (counting) now else 0L
        if (!counting) dueFrame.cancel()
        else if (!dueFrame.isScheduled && millisLeft > 0f) Timer.schedule(dueFrame, millisLeft / 1000f)
    }

    private fun countDown() {
        setCounting(true)
        if (millisLeft > 0f) return
        val alpha = 1f + millisLeft / (fadeSeconds * 1000f)
        if (alpha <= 0f) return close()
        color.a = alpha
        Gdx.graphics.requestRendering()
    }

    override fun setStage(stage: Stage?) {
        super.setStage(stage)
        if (stage == null) setCounting(false) // replaced or closed
    }

    /** Its time does not run while it is hidden: by a reward moment, or while the 3D map shows a fight */
    override fun act(delta: Float) {
        holdDuringReplay()
        if (!isVisible) return setCounting(false)
        // The banner or the chips may have appeared since, e.g. when a reward moment closed
        // Only then: setting it back to the top on every frame would undo where it was moved aside to
        GUI.getWorldScreenIfActive()?.let { if (it.getToastTop() != placedBelow) place(it) }
        // Nor while a popup covers it, e.g. the next of several trade offers
        if (stage.actors.none { it is Popup && it !is ToastPopup }) {
            super.act(delta)
            countDown()
        } else setCounting(false)
    }

    /** Only shows again what it hid itself, a reward moment hides it by the same flag */
    private fun holdDuringReplay() {
        val worldScreen = GUI.getWorldScreenIfActive() ?: return
        if (worldScreen.isHoldingMessages()) {
            if (isVisible) hiddenForReplay = true
            if (hiddenForReplay) isVisible = false
        } else if (hiddenForReplay && stage.actors.none { it is Popup && it !is ToastPopup }) {
            hiddenForReplay = false
            isVisible = true
        }
    }

    private fun close() {
        remove()
        GUI.getWorldScreenIfActive()?.shouldUpdate = true // what made room for it comes back
        Gdx.graphics.requestRendering() // or that waits for the next touch
    }

    init {
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/AlertToast",
            BaseScreen.skinStrings.roundedEdgeRectangleShape,
            BaseScreen.skinStrings.skinConfig.baseColor
        )
        pad(10f)
        touchable = Touchable.enabled
        onClick { close() }
        millisLeft = (messages.size * secondsPerMessage).coerceIn(minSeconds, maxSeconds) * 1000f
    }
}
