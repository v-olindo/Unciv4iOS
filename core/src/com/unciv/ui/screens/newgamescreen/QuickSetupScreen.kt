package com.unciv.ui.screens.newgamescreen

import com.unciv.ui.components.widgets.SidewaysHint
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.HorizontalGroup
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.GameStarter
import com.unciv.logic.UncivShowableException
import com.unciv.logic.civilization.PlayerType
import com.unciv.logic.map.MapGeneratedMainType
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.MapType
import com.unciv.logic.map.SuggestedCounts
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.metadata.Player
import com.unciv.models.ruleset.Ruleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.enable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.ui.screens.pickerscreens.PickerScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.utils.Concurrency
import com.unciv.utils.Display
import com.unciv.utils.Log
import com.unciv.utils.launchOnGLThread
import com.unciv.ui.components.widgets.AutoScrollPane as ScrollPane

/**
 *  New game for phones, in two steps: pick a civilization from cards, then a few big choices.
 *
 *  It edits the same [GameSetupInfo] as [NewGameScreen], which "Advanced" opens with everything chosen so far.
 *  Settings not shown here (mods, victory types, other players, ...) stay as last used.
 */
class QuickSetupScreen private constructor(
    private val setup: GameSetupInfo,
    private val step: Step,
) : PickerScreen(disableScroll = true), RecreateOnResize {

    private enum class Step { Civilization, Options }

    companion object {
        /** The screen to open for a new game: this one on phones, the full [NewGameScreen] elsewhere */
        fun newGameScreen(setup: GameSetupInfo? = null): BaseScreen =
            if (!Display.isPhoneSized()) NewGameScreen(setup)
            else QuickSetupScreen(prepare(setup ?: GameSetupInfo.fromSettings()), Step.Civilization)

        /** Brings [setup] into what this screen can show: a single player game on a generated map */
        private fun prepare(setup: GameSetupInfo): GameSetupInfo {
            val parameters = setup.gameParameters
            // Mods of the last game may have been removed or broken since
            val isBroken = parameters.baseRuleset !in RulesetCache ||
                parameters.mods.any { it !in RulesetCache } ||
                RulesetCache.getComplexRuleset(parameters).getErrorList().isError()
            if (isBroken) {
                parameters.mods.clear()
                parameters.baseRuleset = GameSetupInfo().gameParameters.baseRuleset
            }
            parameters.isOnlineMultiplayer = false
            parameters.randomNumberOfPlayers = false  // the screen shows an exact number of opponents
            if (setup.mapParameters.type !in MapType.allValues) {
                setup.mapParameters.name = ""
                setup.mapParameters.type = MapType.pangaea
            }
            if (parameters.players.none { it.playerType == PlayerType.Human })
                parameters.players.add(0, Player(playerType = PlayerType.Human))
            return setup
        }

        private const val cardWidth = 270f
        private const val cardSpacing = 12f
        private const val buttonHeight = 72f
    }

    private val ruleset: Ruleset = RulesetCache.getComplexRuleset(setup.gameParameters)
    private val parameters = setup.gameParameters
    private val human get() = parameters.players.first { it.playerType == PlayerType.Human }
    private val cards = ArrayList<NationCard>()
    private var isShortOfHeight = false

    init {
        ImageGetter.setNewRuleset(ruleset)  // icons of mod units
        parameters.victoryTypes.removeAll { it !in ruleset.victories.keys }
        if (parameters.victoryTypes.isEmpty())
            parameters.victoryTypes.addAll(ruleset.selectableVictories().map { it.name })
        if (parameters.difficulty !in ruleset.difficulties)
            parameters.difficulty = ruleset.difficulties.keys.first()
        if (parameters.speed !in ruleset.speeds) parameters.speed = ruleset.speeds.keys.first()
        if (human.chosenCiv != Constants.random && ruleset.nations[human.chosenCiv]?.isMajorCiv != true)
            human.chosenCiv = Constants.random

        closeButton.setText((if (step == Step.Civilization) Constants.close else "Back").tr())
        closeButton.keyShortcuts.add(KeyCharAndCode.BACK)
        closeButton.onActivation {
            if (step == Step.Civilization) game.popScreen()
            else show(Step.Civilization)
        }
        rightSideButton.enable()
        ThemeStyles.setPrimary(rightSideButton, Color.GREEN)

        val title = if (step == Step.Civilization) "Choose your civilization" else "Set up your game"
        // Sideways on a phone the cards need the height, and the bar below says what is chosen
        isShortOfHeight = step == Step.Civilization && Display.isPhoneSized() && !isNarrowerThan4to3()
        if (!isShortOfHeight) topTable.add(title.toLabel(fontSize = Constants.headingFontSize)).pad(8f).row()
        if (step == Step.Civilization) initCivilizations() else initOptions()
    }

    private fun show(step: Step) = game.replaceCurrentScreen { QuickSetupScreen(setup, step) }

    override fun recreate() = QuickSetupScreen(setup, step)

    private var isInAdvanced = false

    /** Coming back from "Advanced": show what was changed there */
    override fun resume() {
        super.resume()
        if (!isInAdvanced) return
        isInAdvanced = false
        // Spectating can leave no human player, which this screen needs
        if (parameters.players.none { it.playerType == PlayerType.Human })
            parameters.players.add(0, Player(playerType = PlayerType.Human))
        show(step)
    }

    //region Step 1

    private fun initCivilizations() {
        val portrait = isNarrowerThan4to3()
        val columns = if (portrait) 2 else Int.MAX_VALUE
        val width = if (portrait) (stage.width - 3 * cardSpacing) / 2 else cardWidth
        val nations = ruleset.nations.values
            .filter { it.isMajorCiv && !it.hasUnique(UniqueType.WillNotBeChosenForNewGames) }
            .sortedWith(compareBy(UncivGame.Current.settings.getCollatorFromLocale()) { it.name.tr(hideIcons = true) })

        val list = Table()
        list.defaults().pad(cardSpacing / 2).top().growY()
        var selected: NationCard? = null
        for ((index, nation) in (listOf(null) + nations).withIndex()) {
            val card = NationCard(nation, ruleset, width, isShortOfHeight)
            val name = nation?.name ?: Constants.random
            card.isSelected = name == human.chosenCiv
            if (card.isSelected) selected = card
            card.onClick { select(card) }
            cards += card
            list.add(card).width(width)
            if ((index + 1) % columns == 0) list.row()
        }

        val scroll = ScrollPane(list)
        scroll.setOverscroll(false, false)
        topTable.add(scroll).grow().row()

        rightSideButton.setText("Next".tr())
        rightSideButton.onActivation { show(Step.Options) }
        describeSelection()

        // Start at the civilization chosen last
        topTable.validate()
        scroll.validate()
        selected?.let {
            scroll.scrollTo(it.x, it.y, it.width, it.height, true, false)
            scroll.scrollY = 0f  // only sideways, cards start at their top
            scroll.updateVisualScroll()
        }
    }

    private fun select(card: NationCard) {
        val name = card.nation?.name ?: Constants.random
        // Nobody else can play this civilization now
        for (player in parameters.players)
            if (player !== human && player.chosenCiv == name) player.chosenCiv = Constants.random
        human.chosenCiv = name
        for (other in cards) other.isSelected = other === card
        describeSelection()
    }

    private fun describeSelection() {
        val name = human.chosenCiv
        descriptionLabel.setText(ruleset.nations[name]?.getLeaderDisplayName()?.tr(hideIcons = true) ?: name.tr())
    }

    //endregion
    //region Step 2

    private fun initOptions() {
        val rows = Table()
        rows.defaults().pad(4f)
        val mapParameters = setup.mapParameters

        addChoice(rows, "Map Type", MapType.allValues, { mapParameters.type }) {
            mapParameters.name = ""
            mapParameters.type = it
        }
        var showCounts = {}
        /** As many civilizations and city-states as size and density ask for */
        fun fill() {
            val size = MapSize.Predefined.entries.firstOrNull { it.name == mapParameters.mapSize.name } ?: return
            SuggestedCounts.apply(parameters, size, ruleset, game.settings.crowdedWorld)
            showCounts()
        }
        val density = Choice(SuggestedCounts.densities, {
            if (game.settings.crowdedWorld) SuggestedCounts.crowdedDensity else SuggestedCounts.standardDensity
        }) {
            val isCrowded = it == SuggestedCounts.crowdedDensity
            if (isCrowded != game.settings.crowdedWorld) {
                game.settings.crowdedWorld = isCrowded
                game.settings.save()
                fill()
            }
        }
        // Held sideways there is room beside the sizes, and none for another row
        val isUpright = isNarrowerThan4to3()
        addChoice(rows, "World Size", MapSize.Predefined.entries.map { it.name }, { mapParameters.mapSize.name },
            beside = density.takeIf { !isUpright }) {
            val isNewSize = it != mapParameters.mapSize.name
            mapParameters.mapSize = MapSize(MapSize.Predefined.safeValueOf(it))
            if (isNewSize) fill()
        }
        if (isUpright) addChoice(rows, "World density", density.values, density.chosen, choose = density.choose)
        addChoice(rows, "Difficulty", ruleset.difficulties.keys.toList(), { parameters.difficulty }) {
            parameters.difficulty = it
        }
        addChoice(rows, "Game Speed", ruleset.speeds.keys.toList(), { parameters.speed }) {
            parameters.speed = it
        }
        showCounts = addOpponents(rows)

        val scroll = ScrollPane(rows)
        scroll.setOverscroll(false, false)
        scroll.setScrollingDisabled(true, false)
        topTable.add(scroll).grow().row()

        val advanced = "Advanced".toTextButton()
        advanced.onClick {
            isInAdvanced = true
            game.pushScreen { NewGameScreen(setup) }
        }
        // Side by side: stacked, they would cost the choices a whole row
        val start = "Start game!".toTextButton()
        ThemeStyles.setPrimary(start, Color.GREEN)
        start.onActivation { startGame() }
        // It appears where "Next" was: the second tap of a double tap must not start the game
        start.touchable = Touchable.disabled
        start.addAction(Actions.delay(0.6f, Actions.touchable(Touchable.enabled)))
        val buttons = HorizontalGroup().space(10f)
        buttons.addActor(advanced)
        buttons.addActor(start)
        rightSideButton.remove()
        rightSideGroup.addActor(buttons)
        describeSelection()
    }

    private class Choice(val values: List<String>, val chosen: () -> String, val choose: (String) -> Unit)

    /** A titled row of buttons, one of them chosen. Long rows scroll sideways.
     *  @param beside A second, related choice on the same row */
    private fun addChoice(table: Table, title: String, values: List<String>, chosen: () -> String,
                          beside: Choice? = null, choose: (String) -> Unit) {
        val buttons = Table()
        buttons.left().defaults().pad(3f).minSize(buttonHeight)
        val all = addButtons(buttons, Choice(values, chosen, choose))
        if (beside != null) {
            buttons.add().minWidth(30f)
            addButtons(buttons, beside)
        }

        val scroll = ScrollPane(buttons)
        scroll.setOverscroll(false, false)
        scroll.setScrollingDisabled(false, true)
        addRow(table, title, SidewaysHint(scroll))
        // Bring the chosen value into view
        scroll.validate()
        all[chosen()]?.let { scroll.scrollTo(it.x, it.y, it.width, it.height, true, false) }
        scroll.updateVisualScroll()
    }

    private fun addButtons(buttons: Table, choice: Choice): Map<String, TextButton> {
        val all = LinkedHashMap<String, TextButton>()
        fun update() {
            for ((value, button) in all) setChosen(button, value == choice.chosen())
        }
        for (value in choice.values) {
            val button = value.toTextButton(hideIcons = true)
            button.onClick {
                choice.choose(value)
                update()
            }
            all[value] = button
            buttons.add(button)
        }
        update()
        return all
    }

    private fun addRow(table: Table, title: String, content: com.badlogic.gdx.scenes.scene2d.Actor) {
        val label = title.toLabel(fontSize = 22)
        if (isNarrowerThan4to3()) {
            table.add(label).left().row()
            table.add(content).width(stage.width - 24f).left().row()
        } else {
            label.wrap = true
            label.setAlignment(Align.right)
            table.add(label).width(180f).right()
            table.add(content).width(stage.width - 220f).left().row()
        }
    }

    /** @return Call when the players or city-states were changed from elsewhere */
    private fun addOpponents(table: Table): () -> Unit {
        val maximum = ruleset.nations.values.count {
            it.isMajorCiv && !it.hasUnique(UniqueType.WillNotBeChosenForNewGames)
        } - 1
        val count = (parameters.players.size - 1).tr().toLabel(fontSize = 30, alignment = Align.center)
        val cityStates = "[${parameters.numberOfCityStates}] city-states".toLabel()
        fun change(by: Int) {
            val wanted = (parameters.players.size - 1 + by).coerceIn(1, maximum)
            while (parameters.players.size - 1 > wanted)
                parameters.players.removeAt(parameters.players.indexOfLast { it !== human })
            while (parameters.players.size - 1 < wanted) parameters.players.add(Player())
            parameters.randomNumberOfPlayers = false
            count.setText((parameters.players.size - 1).tr())
        }
        val row = Table()
        row.defaults().minSize(buttonHeight).pad(3f)
        for ((text, by) in listOf("–" to -1, "+" to 1)) {
            if (by == 1) row.add(count).width(80f)
            val button = text.toTextButton()
            button.onClick { change(by) }
            row.add(button)
        }
        row.add(cityStates).padLeft(16f)
        val wrapper = Table()
        wrapper.add(row).expandX().left()
        addRow(table, "Opponents", wrapper)
        return {
            count.setText((parameters.players.size - 1).tr())
            cityStates.setText("[${parameters.numberOfCityStates}] city-states".tr())
        }
    }

    private fun setChosen(button: TextButton, isChosen: Boolean) {
        val path = if (isChosen) "General/Button/Selected" else "General/Button/Unselected"
        if (!BaseScreen.skinStrings.hasOwnImage(path)) {
            button.color = if (isChosen) Color.GREEN else Color.WHITE
            return
        }
        val style = TextButton.TextButtonStyle(button.style)
        style.up = BaseScreen.skinStrings.getUiBackground(path)
        style.down = style.up
        style.over = style.up
        button.style = style
    }

    //endregion
    //region Start

    private fun startGame() {
        Gdx.input.inputProcessor = null  // no second tap while the map is made
        setup.gameParameters.victoryTypes.retainAll(ruleset.victories.keys)
        val popup = Popup(this)
        popup.addGoodSizedLabel(Constants.working).row()
        popup.open()
        ImageGetter.setNewRuleset(ruleset)
        setup.mapParameters.reseed()
        if (setup.mapParameters.type == MapGeneratedMainType.randomGenerated) setup.mapParameters.type = MapType.pangaea

        fun fail(message: String) {
            popup.reuseWith(message, true)
            Gdx.input.inputProcessor = stage
        }
        Concurrency.runOnNonDaemonThreadPool("NewGame") {
            try {
                val newGame = GameStarter.startNewGame(setup)
                game.loadGame(newGame)
            } catch (exception: UncivShowableException) {
                launchOnGLThread { fail(exception.message) }
            } catch (exception: Exception) {
                Log.error("Could not start the game", exception)
                launchOnGLThread { fail("It looks like we can't make a map with the parameters you requested!") }
            }
        }
    }
    //endregion
}
