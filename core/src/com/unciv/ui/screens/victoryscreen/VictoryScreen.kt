package com.unciv.ui.screens.victoryscreen

import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.PanelStyle
import com.unciv.utils.Display
import com.unciv.ui.components.extensions.toTextButton
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.VerticalGroup
import com.badlogic.gdx.utils.Align
import com.unciv.ui.screens.newgamescreen.QuickSetupScreen
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.logic.VictoryData
import com.unciv.logic.civilization.Civilization
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.ruleset.Victory
import com.unciv.models.translations.tr
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.widgets.TabbedPager
import com.unciv.ui.components.extensions.areSecretKeysPressed
import com.unciv.ui.components.extensions.enable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.ui.screens.pickerscreens.PickerScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import yairm210.purity.annotations.Readonly
import java.util.EnumSet

class VictoryScreen(
    private val worldScreen: WorldScreen,
    pageNumber: Int = 0
) : PickerScreen(), RecreateOnResize {
    private val music get() = UncivGame.Current.musicController
    private val gameInfo = worldScreen.gameInfo
    private val playerCiv = worldScreen.selectedGameView.civView.getCiv()
    private val tabs = TabbedPager(separatorColor = Color.WHITE, shortcutScreen = this,
        // Icon over name on a phone, so that more of the tabs are in view
        headerFontSize = if (Display.isPhoneSized()) 16 else Constants.defaultFontSize,
        stackedHeader = Display.isPhoneSized())
    private val isStacked get() = isNarrowerThan4to3()

    internal class CivWithStat(val civ: Civilization, val value: Int) {
        constructor(civ: Civilization, category: RankingType) : this(civ, civ.getStatForRanking(category))
    }

    private enum class VictoryTabs(
        val key: Char,
        val caption: String? = null,
        val allowAsSecret: Boolean = false
    ) {
        OurStatus('O', caption = "Our status") {
            override fun getContent(parent: VictoryScreen) = VictoryScreenOurVictory(parent.worldScreen, parent.stage)
            override fun isHidden(playerCiv: Civilization) = playerCiv.isSpectator()
        },
        Global('G', caption = "Global status") {
            override fun getContent(parent: VictoryScreen) = VictoryScreenGlobalVictory(parent.worldScreen, parent.stage)
        },
        Illustration('I') {
            override fun getContent(parent: VictoryScreen) = VictoryScreenIllustrations(parent, parent.worldScreen)
            override fun isHidden(playerCiv: Civilization) = !VictoryScreenIllustrations.enablePage(playerCiv)
        },
        Demographics('D', allowAsSecret = true) {
            override fun getContent(parent: VictoryScreen) = VictoryScreenDemographics(parent.worldScreen)
            override fun isHidden(playerCiv: Civilization) =
                !playerCiv.isSpectator()
                    && !(playerCiv.gameInfo.gameParameters.showCivilizationStats == true && playerCiv.gameInfo.gameParameters.showDemographics)
                    && playerCiv.gameInfo.victoryData == null
        },
        Rankings('R', allowAsSecret = true) {
            override fun getContent(parent: VictoryScreen) = VictoryScreenCivRankings(parent.worldScreen)
            override fun isHidden(playerCiv: Civilization) =
                !playerCiv.isSpectator()
                    && !(playerCiv.gameInfo.gameParameters.showCivilizationStats == true && playerCiv.gameInfo.gameParameters.showRankings)
                    && playerCiv.gameInfo.victoryData == null
        },
        Charts('C') {
            override fun getContent(parent: VictoryScreen) = VictoryScreenCharts(parent.worldScreen, parent.stage)
            override fun isHidden(playerCiv: Civilization) =
                if (playerCiv.isSpectator())
                    playerCiv.gameInfo.civilizations.all { it.statsHistory.size < 2 }
                else
                    (playerCiv.statsHistory.size < 2
                        || !(playerCiv.gameInfo.gameParameters.showCivilizationStats == true && playerCiv.gameInfo.gameParameters.showCharts))
                    && playerCiv.gameInfo.victoryData == null
        },
        Replay('P', allowAsSecret = true) {
            override fun getContent(parent: VictoryScreen) = VictoryScreenReplay(parent.worldScreen, parent.stage)
            override fun isHidden(playerCiv: Civilization) =
                !playerCiv.isSpectator()
                    && playerCiv.gameInfo.victoryData == null
                    && playerCiv.isAlive()
                    // We show the replay after 5 turns. This is to ensure that the replay
                    // slider doesn't look weird.
                    && playerCiv.gameInfo.turns < 5
        };
        abstract fun getContent(parent: VictoryScreen): Table
        open fun isHidden(playerCiv: Civilization) = false
    }

    init {
        worldScreen.autoPlay.stopAutoPlay()
        //**************** Set up the tabs ****************
        splitPane.setFirstWidget(tabs)
        val iconSize = Constants.headingFontSize.toFloat()

        for (tab in VictoryTabs.entries) {
            val tabHidden = tab.isHidden(playerCiv)
            if (tabHidden && !(tab.allowAsSecret && Gdx.input.areSecretKeysPressed()))
                continue
            // Rankings and Demographics share a picture, which without their names makes them one
            val icon = ImageGetter.getImage(if (tab == VictoryTabs.Rankings && Display.isPhoneSized())
                "OtherIcons/AchievementTrophy" else "VictoryScreenIcons/${tab.name}")
            tabs.addPage(
                tab.caption ?: tab.name,
                tab.getContent(this),
                icon, iconSize,
                scrollAlign = Align.topLeft,
                shortcutKey = KeyCharAndCode(tab.key),
                secret = tabHidden
            )
        }
        // Upright the names of seven tabs do not fit side by side, and a strip that scrolls hides some of them
        if (Display.isPhoneSized() && isStacked) tabs.isNamingSelectedOnly = true
        tabs.selectPage(pageNumber)

        //**************** Set up bottom area - buttons and description label ****************
        when {
            gameInfo.victoryData != null ->
                displayWinner(gameInfo.victoryData!!)
            playerCiv.isDefeated() -> {
                displayWonOrLost(Victory().defeatString)
                music.chooseTrack(playerCiv.civName, MusicMood.Defeat, EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
            }
            else -> {
                rightSideButton.isVisible = false
                setDefaultCloseAction()
            }
        }

        //**************** Set up floating info panels ****************
        // When horizontal screen space is scarce so they would overlap, insert
        // them into the scrolling portion of the TabbedPager header instead
        tabs.pack()
        val topRightPanel = VerticalGroup().apply {
            space(5f)
            align(Align.right)
            addActor("{Game Speed}: {${gameInfo.gameParameters.speed}}".toLabel())
            if ("Time" in gameInfo.gameParameters.victoryTypes)
                addActor("{Max Turns}: ${gameInfo.gameParameters.maxTurns.tr()}".toLabel())
            pack()
        }
        val difficultyLabel = "{Difficulty}: {${gameInfo.difficulty}}".toLabel()
        val neededSpace = topRightPanel.width.coerceAtLeast(difficultyLabel.width) * 2 + tabs.getHeaderPrefWidth()
        if (isStacked && Display.isPhoneSized() && (gameInfo.victoryData != null || playerCiv.isDefeated())) {
            // Said on the result's card, the header is for the tabs
        } else if (neededSpace > stage.width && gameInfo.victoryData == null && !playerCiv.isDefeated()) {
            // The bottom bar is free while the game runs - better than scrolled half off the header
            val lines = mutableListOf("{Difficulty}: {${gameInfo.difficulty}}".tr(),
                "{Game Speed}: {${gameInfo.gameParameters.speed}}".tr())
            if ("Time" in gameInfo.gameParameters.victoryTypes)
                lines += "{Max Turns}: ${gameInfo.gameParameters.maxTurns.tr()}".tr()
            descriptionLabel.setText(lines.joinToString("    "))
        } else if (neededSpace > stage.width && Display.isPhoneSized() && stage.width > stage.height) {
            // Sideways one block at the start of the header: at its far end the other two would be cut off
            topRightPanel.addActorAt(0, difficultyLabel)
            topRightPanel.align(Align.left)
            topRightPanel.columnAlign(Align.left)
            topRightPanel.pack()
            tabs.decorateHeader(topRightPanel, leftSide = true, fixed = false)
        } else if (neededSpace > stage.width) {
            // Let additions take part in TabbedPager's header scrolling
            tabs.decorateHeader(difficultyLabel, leftSide = true, fixed = false)
            tabs.decorateHeader(topRightPanel, leftSide = false, fixed = false)
            tabs.headerScroll.fadeScrollBars = false
        } else {
            // Let additions float in the corners
            val panelY = stage.height - tabs.getRowHeight(0) * 0.5f
            stage.addActor(topRightPanel)
            topRightPanel.setPosition(stage.width - 10f, panelY, Align.right)
            stage.addActor(difficultyLabel)
            difficultyLabel.setPosition(10f, panelY, Align.left)
        }
    }

    private fun displayWinner(victoryData: VictoryData) {
        // Undecided how to display victoryTurn
        val victoryType = victoryData.victoryType
        val winningCiv = victoryData.winningCivObject
        val victory = gameInfo.ruleset.victories[victoryType]
            ?: Victory()  // This contains our default victory/defeat texts
        if (winningCiv.civID == playerCiv.civID) {
            displayWonOrLost("You have won a [$victoryType] Victory!", victory.victoryString)
            if (!music.chooseTrack(victory.name, MusicMood.Victory, EnumSet.of(MusicTrackChooserFlags.PrefixMustMatch, MusicTrackChooserFlags.SuffixMustMatch))) {
                music.chooseTrack(playerCiv.civName, listOf(MusicMood.Victory, MusicMood.Theme), EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
            }
        } else {
            displayWonOrLost("[${winningCiv.civName}] has won a [$victoryType] Victory!", victory.defeatString)
            if (!music.chooseTrack(victory.name, MusicMood.Defeat, EnumSet.of(MusicTrackChooserFlags.PrefixMustMatch, MusicTrackChooserFlags.SuffixMustMatch))) {
                music.chooseTrack(playerCiv.civName, MusicMood.Defeat, EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
            }
        }
        worldScreen.autoPlay.stopAutoPlay()
    }

    private fun displayWonOrLost(vararg descriptions: String) {
        // A phone held sideways has little height: the headline is enough there, the victory card has told the rest
        val isLowFooter = Display.isPhoneSized() && !isStacked
        val result = descriptions.joinToString("\n") { it.tr() }
        if (isStacked) {
            // Between the two buttons of a portrait phone there is no room for it
            val style = PanelStyle(true)
            val card = Table()
            card.background = style.card()
            card.pad(12f)
            val headline = result.substringBefore('\n')
            val width = stage.width - 48f
            fun add(text: String, size: Int, color: Color) = card.add(text.toLabel(color, size, Align.center).apply { wrap = true })
                .width(width).row()
            add(headline, 26, ThemeStyles.headingColor)
            add(result.substringAfter('\n'), style.small, Color.WHITE)
            add("{Difficulty}: {${gameInfo.difficulty}}    {Game Speed}: {${gameInfo.gameParameters.speed}}".tr(), style.small, style.muted)
            val top = Table()
            top.add(card).width(stage.width - 16f).pad(8f).row()
            top.add(tabs).grow().minHeight(0f)
            splitPane.setFirstWidget(top)
        } else descriptionLabel.setText(if (isLowFooter) result.substringBefore('\n') else result)

        rightSideButton.setText("Start new game".tr())
        rightSideButton.enable()
        rightSideButton.onClick {
            val newGameSetupInfo = GameSetupInfo(gameInfo)
            newGameSetupInfo.mapParameters.reseed()
            game.pushScreen{ QuickSetupScreen.newGameScreen(newGameSetupInfo) }
        }

        // Leaving a finished game without playing on
        val mainMenu = "Main menu".toTextButton()
        mainMenu.onClick { game.goToMainMenu() }
        if (isLowFooter) {
            // Beside each other, so that the bar stays low
            val row = Table()
            row.add(mainMenu).padRight(10f)
            row.add(rightSideButton)
            rightSideGroup.clearChildren()
            rightSideGroup.addActor(row)
        } else rightSideGroup.addActorAt(0, mainMenu)

        closeButton.setText("One more turn...!".tr())
        closeButton.onClick {
            gameInfo.oneMoreTurnMode = true
            game.popScreen()
        }
    }

    override fun show() {
        super.show()
        tabs.askForPassword(secretHashCode = 2747985)
    }

    override fun dispose() {
        tabs.selectPage(-1)  // Tells Replay page to stop its timer
        super.dispose()
    }

    override fun recreate(): BaseScreen = VictoryScreen(worldScreen, tabs.activePage)

    companion object {
        /**
         *  What Demographics and Rankings show. While the game runs, the figure recorded at the end of the last
         *  turn, so that changes within a turn cannot be used to probe other civilizations; once it is over, today's.
         */
        @Readonly
        fun statToShow(civ: Civilization, category: RankingType): Int {
            val gameInfo = civ.gameInfo
            if (gameInfo.victoryData != null) return civ.getStatForRanking(category)
            val history = civ.statsHistory
            val snapshot = history[gameInfo.turns] ?: history.maxByOrNull { it.key }?.value
            return snapshot?.get(category) ?: civ.getStatForRanking(category)
        }

        @Readonly
        fun canViewCivStats(
            gameInfo: GameInfo,
            viewingCiv: Civilization,
            viewedCiv: Civilization
        ): Boolean = gameInfo.victoryData != null
            || viewingCiv.isSpectator()
            || !gameInfo.gameParameters.hideOtherCivilizationStats
            || viewedCiv == viewingCiv
    }
}
