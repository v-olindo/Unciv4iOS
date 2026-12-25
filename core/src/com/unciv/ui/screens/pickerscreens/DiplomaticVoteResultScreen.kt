package com.unciv.ui.screens.pickerscreens

import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.ThemeStyles
import com.unciv.utils.Display
import com.unciv.logic.civilization.CivFlags
import com.unciv.logic.civilization.Civilization
import com.unciv.models.UncivSound
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.enable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.images.ImageGetter

class DiplomaticVoteResultScreen(
    private val votesCast: HashMap<String, String?>,
    private val viewingCiv: Civilization
) : PickerScreen(), RecreateOnResize {
    override fun recreate(): BaseScreen = DiplomaticVoteResultScreen(votesCast, viewingCiv)

    val gameInfo = viewingCiv.gameInfo
    private val constructionNameUN: String?
    private val civOwningUN: String?

    init {
        closeButton.remove()
        topTable.pad(10f)
        topTable.defaults().space(15f)

        val findUN = viewingCiv.victoryManager.getUNBuildingAndOwnerNames()
        constructionNameUN = findUN.first
        civOwningUN = findUN.second

        val (results, winnerText) = viewingCiv.victoryManager.getDiplomaticVictoryVoteBreakdown()

        val orderedCivs = gameInfo.getCivsSorted(civToSortFirst = viewingCiv)
        if (Display.isPhoneSized()) addCards(orderedCivs.toList(), winnerText) { results[it.civID] }
        else {
            for (civ in orderedCivs) addVote(civ, results[civ.civID])
            descriptionLabel.setAlignment(Align.center)
            descriptionLabel.setText(winnerText.tr())
        }

        rightSideButton.onActivation(UncivSound.Click) {
            viewingCiv.addFlag(CivFlags.ShowDiplomaticVotingResults.name, -1)
            game.popScreen()
        }
        rightSideButton.keyShortcuts.add(KeyCharAndCode.BACK)
        rightSideButton.keyShortcuts.add(KeyCharAndCode.SPACE)
        rightSideButton.enable()
        rightSideButton.setText("Continue".tr())
        bottomTable.cells[0].minWidth(rightSideButton.prefWidth + 20f)  // center descriptionLabel
    }

    /** On a phone the six columns don't fit: the outcome on top, then a card for each voter, two across when sideways */
    private fun addCards(civs: List<Civilization>, winnerText: String, votesReceived: (Civilization) -> Int) {
        val style = PanelStyle(true)
        topTable.clear()
        topTable.pad(8f)
        topTable.defaults().space(0f).pad(3f)
        val columns = if (isNarrowerThan4to3()) 1 else 2
        val cardWidth = stage.width / columns - 16f

        val title = Table()
        title.background = style.card()
        title.pad(10f)
        val titleWidth = stage.width - 48f
        title.add(style.wrapped("World leader vote", 26, ThemeStyles.headingColor).apply { setAlignment(Align.center) })
            .width(titleWidth).row()
        title.add(style.wrapped(winnerText, style.body).apply { setAlignment(Align.center) }).width(titleWidth)
        topTable.add(title).colspan(columns).width(stage.width - 16f).row()

        for ((index, civ) in civs.withIndex()) {
            topTable.add(voterCard(style, civ, cardWidth, votesReceived(civ))).width(cardWidth).fillY()
            if (index % columns == columns - 1) topTable.row()
        }
    }

    /** Who this is and how many voted for them on the left, whom they voted for on the right */
    private fun voterCard(style: PanelStyle, civ: Civilization, width: Float, votesReceived: Int): Table {
        val card = Table()
        card.background = style.card()
        card.pad(6f, 10f, 6f, 10f)
        val half = (width - 100f) / 2

        card.add(ImageGetter.getNationPortrait(civ.nation, 36f)).padRight(8f)
        val voter = Table().apply { defaults().left() }
        voter.add(style.fitted(civ.civName, style.body, half)).maxWidth(half).row()
        if (civ.isMajorCiv()) voter.add(style.text("Votes received: [$votesReceived]", style.small, style.muted))
        card.add(voter).width(half).left().expandX()

        val choice = Table().apply { defaults().left() }
        val votedCiv = votesCast[civ.civID]?.let { gameInfo.getCivilization(it) }?.takeUnless { it.isDefeated() }
        if (votedCiv == null) choice.add(style.text("Abstained", style.small, style.muted)).width(half + 36f)
        else {
            val words = if (civ.civID == civOwningUN && constructionNameUN != null) "Voted for".tr() + " (" + "[2] votes".tr() + ")" else "Voted for"
            choice.add(style.text(words, style.small, style.muted)).colspan(2).row()
            choice.add(ImageGetter.getNationPortrait(votedCiv.nation, 26f)).padRight(6f)
            choice.add(style.fitted(votedCiv.civName, style.body, half)).width(half)
        }
        card.add(choice).width(half + 36f)
        return card
    }

    private fun addVote(civ: Civilization, votesReceived: Int) {
        val civName = civ.civName

        if (civ.isMajorCiv()) topTable.add(votesReceived.toLabel()) else topTable.add()

        topTable.add(ImageGetter.getNationPortrait(civ.nation, 30f))
        topTable.add(civName.toLabel(hideIcons = true)).padLeft(20f).padRight(20f)

        if (civ.civID == civOwningUN && constructionNameUN != null) {
            topTable.add(ImageGetter.getConstructionPortrait(constructionNameUN, 30f))
            topTable.add("[2] votes".toLabel())
        } else {
            topTable.add("[1] vote".toLabel()).colspan(2)
        }

        fun abstained() = topTable.add("Abstained".toLabel()).colspan(3).row()
        val votedCivName = votesCast[civ.civID]
            ?: return abstained()

        val votedCiv = gameInfo.getCivilization(votedCivName)
        if (votedCiv.isDefeated()) return abstained()

        topTable.add("Voted for".toLabel()).padLeft(20f)
        topTable.add(ImageGetter.getNationPortrait(votedCiv.nation, 30f))
        topTable.add(votedCiv.civName.toLabel(hideIcons = true))
        topTable.row()
    }
}
