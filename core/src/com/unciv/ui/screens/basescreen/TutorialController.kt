package com.unciv.ui.screens.basescreen

import com.unciv.ui.screens.worldscreen.FirstTimeTips
import com.unciv.ui.screens.worldscreen.TouchWording
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.Constants
import com.unciv.GUI
import com.unciv.UncivGame
import com.unciv.models.TutorialTrigger
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.civilopediascreen.ICivilopediaText
import yairm210.purity.annotations.Readonly


class TutorialController(private val screen: BaseScreen) {

    companion object {
        /** Cards of other screens, waiting for the map: there they have a place that covers nothing */
        private val deferred = LinkedHashSet<TutorialTrigger>()

        /** The turn in which a tip card was last read: one is enough for a turn */
        private var turnOfLastCard: String? = null

        /** The ones collected since the last call */
        fun takeDeferred() = deferred.toList().also { deferred.clear() }
    }

    private val tutorialQueue = mutableSetOf<TutorialTrigger>()
    private var isTutorialShowing = false
    var allTutorialsShowedCallback: (() -> Unit)? = null
    private val tutorialRender = TutorialRender(screen)
    //TODO needs more testing whether this holds in all cases
    private val tutorials by screen.getCivilopediaRuleset()::tutorials

    fun showTutorial(tutorial: TutorialTrigger) {
        val isCard = GUI.isTouchPlatform && tutorial != TutorialTrigger.NewGame
        if (isCard && screen !is WorldScreen) {
            if (UncivGame.Current.settings.showTutorials) deferred.add(tutorial)
            return
        }
        tutorialQueue.add(tutorial)
        showTutorialIfNeeded()
    }

    private fun removeTutorial(tutorial: TutorialTrigger) {
        isTutorialShowing = false
        tutorialQueue.remove(tutorial)
        with(UncivGame.Current.settings) {
            if (!tutorialsShown.contains(tutorial.name)) {
                tutorialsShown.add(tutorial.name)
                save()
            }
        }
        showTutorialIfNeeded()
    }

    private fun showTutorialIfNeeded() {
        if (!UncivGame.Current.settings.showTutorials) return
        // The welcome goes before any tip: a card that got in first kept it back, and it then
        // opened over the game seconds after the player had started to look around
        val welcome = tutorialQueue.firstOrNull { it == TutorialTrigger.Introduction }
        if (welcome == null && isBeforeWelcome()) return
        val tutorial = welcome ?: tutorialQueue.firstOrNull()
        if (tutorial == null) {
            allTutorialsShowedCallback?.invoke()
        } else if (!isTutorialShowing) {
            // One tip after the other would be in the way all the time. The rest come when they are next called for
            val turn = if (GUI.isTouchPlatform) (screen as? WorldScreen)?.gameInfo?.let { "${it.gameId}/${it.turns}" } else null
            if (turn != null && turn == turnOfLastCard) return
            isTutorialShowing = true
            val steps = getTutorial(tutorial)
            val texts = if (GUI.isTouchPlatform) steps.map { TouchWording.reword(it) } else steps
            tutorialRender.showTutorial(TutorialForRender(tutorial, texts), onSeen = { turnOfLastCard = turn }) {
                removeTutorial(tutorial)
            }
        }
    }

    /** On the map of a young game whose welcome has not been closed yet. It is asked for by the screen itself,
     *  see [WorldScreen] */
    private fun isBeforeWelcome(): Boolean {
        val gameInfo = (screen as? WorldScreen)?.gameInfo ?: return false
        return TutorialTrigger.Introduction.name !in UncivGame.Current.settings.tutorialsShown
            && !FirstTimeTips.isLateGame(gameInfo.gameId, gameInfo.turns)
    }

    @Readonly
    private fun getTutorial(tutorial: TutorialTrigger): List<String> {
        val name = tutorial.value.replace('_', ' ').trimStart()
        return tutorials[name]?.steps ?: emptyList()
    }
}


data class TutorialForRender(val tutorial: TutorialTrigger, val texts: List<String>)

class TutorialRender(private val screen: BaseScreen) {

    /** @param onSeen For a card: once it is there to be read */
    fun showTutorial(tutorial: TutorialForRender, onSeen: () -> Unit, closeAction: () -> Unit) {
        val name = tutorial.tutorial.name
        val texts = tutorial.texts
        // On touch devices only the introduction to setting up a game may block play. The welcome comes after the
        // leader has spoken, and a second popup on top of the first moves would be in the way.
        val isIntro = tutorial.tutorial == TutorialTrigger.NewGame
        if (!GUI.isTouchPlatform || isIntro || texts.isEmpty()) return showDialog(name, texts, closeAction)

        val card = TutorialCard(screen, texts[0], onLearnMore = { showDialog(name, texts, closeAction) }, closeAction,
            // Seen once is enough, also where it goes away without being closed.
            // One that was covered or left behind unseen comes again.
            onSeen = {
                onSeen()
                with(UncivGame.Current.settings) {
                    if (tutorialsShown.add(name)) save()
                }
            })
        card.name = Constants.tutorialPopupNamePrefix + name
        card.show()
    }

    private fun showDialog(tutorialName: String, texts: List<String>, closeAction: () -> Unit) {
        if (texts.isEmpty()) return closeAction()

        val tutorialPopup = Popup(screen)
        tutorialPopup.name = Constants.tutorialPopupNamePrefix + tutorialName

        val externalImage = ImageGetter.findExternalImage(tutorialName)
        if (externalImage != null) {
            tutorialPopup.add(ImageGetter.getExternalImage(externalImage)).row()
        }

        tutorialPopup.addGoodSizedLabel(texts[0]).row()

        tutorialPopup.addCloseButton(additionalKey = KeyCharAndCode.SPACE) {
            tutorialPopup.remove()
            showDialog(tutorialName, texts.subList(1, texts.size), closeAction)
        }
        tutorialPopup.open()
    }
}
