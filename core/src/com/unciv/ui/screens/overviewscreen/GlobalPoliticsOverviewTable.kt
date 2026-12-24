package com.unciv.ui.screens.overviewscreen

import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.utils.Align
import com.unciv.utils.Display
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.civilization.diplomacy.RelationshipLevel
import com.unciv.models.ruleset.Policy.PolicyBranchType
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.addSeparatorVertical
import com.unciv.ui.components.extensions.equalizeColumns
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.components.widgets.ColorMarkupLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.view.CivView
import yairm210.purity.annotations.Readonly
import kotlin.math.roundToInt

class GlobalPoliticsOverviewTable(
    viewingPlayer: CivView,
    overviewScreen: EmpireOverviewScreen,
    persistedData: EmpireOverviewTabPersistableData? = null
) : EmpireOverviewTab(viewingPlayer, overviewScreen) {

    class DiplomacyTabPersistableData(
        var showDiagram: Boolean = false,
        var includeCityStates: Boolean = false
    ) : EmpireOverviewTabPersistableData() {
        override fun isEmpty() = !showDiagram && !includeCityStates
    }
    override val persistableData = (persistedData as? DiplomacyTabPersistableData) ?: DiplomacyTabPersistableData()

    // Widgets that are kept between updates
    private val fixedContent = Table()
    private val civTable = Table().apply {
        defaults().pad(5f)
        background = PanelStyle(true).card()
    }

    // Reusable sequences for the Civilizations to display
    private var undefeatedCivs = listOf<Civilization>()
    private var defeatedCivs = listOf<Civilization>()
    private val uprightColumns = listOf("Score", "Relations")
    private val mostIcons = 4
    private val mostLines = 4

    private var relevantCivsCount = "?"  // includes unknown civs if player allowed to know
    private var showDiplomacyGroup = false
    private var portraitMode = false


    init {
        top()
        if (persistableData.showDiagram) updateDiagram()
        else updatePoliticsTable()
    }

    override fun getFixedContent() = fixedContent

    //region Politics Table View

    private fun updatePoliticsTable() {
        persistableData.showDiagram = false
        if (Display.isPhoneSized()) return createPhoneTable()
        // Five columns need more than a portrait phone or an iPad has
        if (overviewScreen.stage.width < 900f) createStackedPoliticsTable()
        else {
            createGlobalPoliticsHeader()
            createGlobalPoliticsTable()
            equalizeColumns(fixedContent, this)
        }
    }

    private fun createPhoneTable() {
        fixedContent.clear()
        clear()
        add("Show diagram".toTextButton().onClick(::updateDiagram)).pad(6f).row()
        val us = viewingPlayer.getCiv()
        val civs = ((if (viewingPlayer.isSpectator()) emptySequence() else sequenceOf(us))
            + us.diplomacyFunctions.getKnownCivsSorted(includeCityStates = false)).toList()
        val wonders = WonderInfo().collectInfo(us).filter { it.civ != null }.groupBy { it.civ }
        // Built once, the cells and the order of rows both ask for them
        val policies = civs.associateWith { getPoliciesTable(it) }
        val relations = civs.associateWith { getRelationsSummary(it) }

        val name = PhoneColumn<Civilization>("Civilization", { it.civName.tr(hideIcons = true) }, Align.left) { civ ->
            Table().apply {
                add(ImageGetter.getNationPortrait(civ.nation, 40f)).padRight(8f)
                add(Table().apply {
                    add(civ.civName.toLabel(hideIcons = true)).left().row()
                    add(civ.nation.leaderName.toLabel(fontSize = 16, hideIcons = true)).left()
                })
            }
        }
        val columns = listOf(name,
            PhoneColumn("Era", { it.getEraNumber() }) { it.tech.era.name.toLabel() },
            PhoneColumn("Score", { it.calculateTotalScore().toInt() }) { it.calculateTotalScore().toInt().toLabel() },
            PhoneColumn("Social policies", { civ -> civ.policies.getAdoptedPolicies().size }) { policies[it] },
            PhoneColumn("Wonders", { wonders[it]?.size ?: 0 }) { civ ->
                Table().apply {
                    val built = wonders[civ].orEmpty()
                    for (wonder in built.take(mostLines)) add(wonder.name.toLabel()).left().row()
                    if (built.size > mostLines) add("[${built.size - mostLines}] more".toLabel()).left()
                }
            },
            PhoneColumn("Relations", { civ -> us.getKnownCivs().count { civ.isAtWarWith(it) } }) { relations[it] })
        // Upright, what does not fit is left out rather than cut off at the edge: it has its own tabs
        val shownColumns = if (overviewScreen.isPortrait()) columns.filter { it === name || it.headerTip in uprightColumns }
            else columns
        add(PhoneSortableTable(shownColumns, civs, Unit, PhoneColumn.SortState(name), viewingPlayer, 40f,
            overviewScreen.stage.width - 8f, overviewScreen.centerAreaHeight - 100f,
            pinned = us.takeIf { !viewingPlayer.isSpectator() }
        ) { civ ->
            if (civ != us && !civ.isDefeated() && !viewingPlayer.isSpectator())
                UncivGame.Current.pushScreen { DiplomacyScreen(viewingPlayer, viewingPlayer.gameView.getForeignCivView(civ)) }
        })
    }

    /** For narrow screens: one block per civilization */
    private fun createStackedPoliticsTable() {
        fixedContent.clear()
        fixedContent.add("Show diagram".toTextButton().onClick(::updateDiagram)).pad(6f)
        clear()
        val width = overviewScreen.stage.width - 24f
        val civsToShow = if (viewingPlayer.isSpectator()) emptySequence() else sequenceOf(viewingPlayer.getCiv())
        for (civ in civsToShow + viewingPlayer.getCiv().diplomacyFunctions.getKnownCivsSorted(includeCityStates = false)) {
            if (cells.size > 0) addSeparator(Color.GRAY)
            val block = Table()
            val top = Table()
            top.add(ImageGetter.getNationPortrait(civ.nation, 60f)).padRight(12f)
            top.add(getCivInfoTable(civ)).expandX()
            top.add(getPoliciesTable(civ)).right()
            block.add(top).growX().row()
            for (part in listOf(getWondersOfCivTable(civ), getPoliticsOfCivTable(civ)))
                if (part.hasChildren()) block.add(part).padTop(6f).row()
            add(block).width(width).pad(10f).row()
        }
    }

    /** Clears fixedContent and adds the header cells.
     *  Needs to stay matched to [createGlobalPoliticsTable].
     *
     *  9 Columns: 5 info, 4 separators. The first column gets an empty header, the content below is the civ image
     */
    private fun createGlobalPoliticsHeader() = fixedContent.run {
        val diagramButton = "Show diagram".toTextButton().onClick(::updateDiagram)

        clear()
        add()
        addSeparatorVertical(Color.GRAY)
        add("Civilization Info".toLabel())
        addSeparatorVertical(Color.GRAY)
        add("Social policies".toLabel())
        addSeparatorVertical(Color.GRAY)
        add("Wonders".toLabel())
        addSeparatorVertical(Color.GRAY)
        add(Table().apply {
            add("Relations".toLabel()).padTop(10f).row()
            add(diagramButton).pad(10f)
        })
        addSeparator(Color.GRAY)
    }

    /** Clears [EmpireOverviewTab]'s main Table and adds data columns/rows.
     *  Needs to stay matched to [createGlobalPoliticsHeader].
     */
    private fun createGlobalPoliticsTable() {
        clear()
        val isPhone = Display.isPhoneSized()
        val cellPad = if (isPhone) 8f else 20f
        val portraitSize = if (isPhone) 60f else 100f

        val civsToShow = if (viewingPlayer.isSpectator()) emptySequence() else sequenceOf(viewingPlayer.getCiv())
        for (civ in civsToShow + viewingPlayer.getCiv().diplomacyFunctions.getKnownCivsSorted(includeCityStates = false)) {
            // We already have a separator under the fixed header, we only need them here between rows.
            // This is also the replacement for calling row() explicitly
            if (cells.size > 0) addSeparator(Color.GRAY)

            // civ image
            add(ImageGetter.getNationPortrait(civ.nation, portraitSize)).pad(cellPad)

            addSeparatorVertical(Color.GRAY)

            // info about civ
            add(getCivInfoTable(civ)).pad(cellPad)

            addSeparatorVertical(Color.GRAY)

            // policies
            add(getPoliciesTable(civ)).pad(cellPad)

            addSeparatorVertical(Color.GRAY)

            // wonders
            add(getWondersOfCivTable(civ)).pad(cellPad)

            addSeparatorVertical(Color.GRAY)

            //politics
            add(getPoliticsOfCivTable(civ)).pad(cellPad)
        }
    }

    private fun getCivInfoTable(civ: Civilization): Table {
        val civInfoTable = Table(skin)
        val leaderName = civ.nation.leaderName
        civInfoTable.add(leaderName.toLabel(fontSize = if (Display.isPhoneSized()) 22 else 30)).row()
        civInfoTable.add(civ.civName.toLabel(hideIcons = true)).row()
        civInfoTable.add(civ.tech.era.name.toLabel()).row()
        return civInfoTable
    }

    private fun getPoliciesTable(civ: Civilization): Table {
        val policiesTable = Table(skin)
        for (branch in civ.policies.branches)
            if (civ.policies.isAdopted(branch.name)) {
                val count = 1 + branch.policies.count {
                    it.policyBranchType != PolicyBranchType.BranchComplete &&
                    civ.policies.isAdopted(it.name)
                }
                policiesTable.add("[${branch.name}]: $count".toLabel()).row()
            }
        return policiesTable
    }

    private fun getWondersOfCivTable(civ: Civilization): Table {
        val wonderTable = Table(skin)
        val wonderInfo = WonderInfo()
        val allWorldWonders = wonderInfo.collectInfo(viewingPlayer.getCiv())

        for (wonder in allWorldWonders) {
            if (wonder.civ == civ) {
                val wonderName = wonder.name.toLabel()
                if (wonder.location != null && wonder.location.isVisible(viewingPlayer.getCiv())) {
                    wonderName.onClick {
                        val worldScreen = UncivGame.Current.resetToWorldScreen()
                        worldScreen.mapHolder.setCenterPosition(wonder.location.position)
                    }
                }
                wonderTable.add(wonderName).left().row()
            }
        }

        return wonderTable
    }

    @Readonly
    private fun getCivName(otherciv: Civilization): String {
        if (viewingPlayer.getCiv().knows(otherciv) || otherciv == viewingPlayer.getCiv()) {
            return otherciv.civName
        }
        return "an unknown civilization"
    }

    /** One line per kind of relation, however many there are: a row of the table stays a row */
    private fun getRelationsSummary(civ: Civilization): Table {
        val table = Table()
        if (!viewingPlayer.getCiv().knows(civ) && civ != viewingPlayer.getCiv()) return table
        if (civ.isDefeated()) return table.apply { add("{Defeated} ${Fonts.death}".toLabel()) }

        fun line(title: String, color: Color, others: List<Civilization>) {
            if (others.isEmpty()) return
            table.add("{$title} ${others.size.tr()}".toLabel(color, 16)).left().padRight(8f)
            val icons = Table()
            for (other in others.take(mostIcons)) icons.add(ImageGetter.getNationPortrait(other.nation, 22f)).padRight(2f)
            if (others.size > mostIcons) icons.add("+${(others.size - mostIcons).tr()}".toLabel(fontSize = 16))
            table.add(icons).left().row()
        }
        val known = civ.getKnownCivs().toList()
        fun having(flag: DiplomacyFlags) = known.filter { civ.getDiplomacyManager(it)?.hasFlag(flag) == true }
        line("At war", Color.RED, known.filter { civ.isAtWarWith(it) })
        line("Defensive pact", Color.CYAN, having(DiplomacyFlags.DefensivePact))
        line("Friends", Color.GREEN, having(DiplomacyFlags.DeclarationOfFriendship) - having(DiplomacyFlags.DefensivePact).toSet())
        line("Denounced", Color.RED, having(DiplomacyFlags.Denunciation))
        line("Allied", Color.CYAN,
            gameInfo.getAliveCityStates().filter { it.getDiplomacyManager(civ)?.isRelationshipLevelEQ(RelationshipLevel.Ally) == true })
        return table
    }

    private fun getPoliticsOfCivTable(civ: Civilization): Table {
        val politicsTable = Table(skin)

        if (!viewingPlayer.getCiv().knows(civ) && civ != viewingPlayer.getCiv())
            return politicsTable

        if (civ.isDefeated()) {
            politicsTable.add("{Defeated} ${Fonts.death}".toLabel())
            return politicsTable
        }

        // wars
        for (otherCiv in civ.getKnownCivs()) {
            if (civ.isAtWarWith(otherCiv)) {
                val warText = ColorMarkupLabel("At war with [${getCivName(otherCiv)}]", Color.RED)
                politicsTable.add(warText).row()
            }
        }
        politicsTable.row()

        // defensive pacts and declaration of friendships
        for (otherCiv in civ.getKnownCivs()) {
            if (civ.getDiplomacyManager(otherCiv)?.hasFlag(DiplomacyFlags.DefensivePact) == true) {
                val friendText = ColorMarkupLabel("Defensive pact with [${getCivName(otherCiv)}]", Color.CYAN)
                val turnsLeftText = " (${civ.getDiplomacyManager(otherCiv)?.getFlag(DiplomacyFlags.DefensivePact)} ${Fonts.turn})".toLabel()
                politicsTable.add(friendText)
                politicsTable.add(turnsLeftText).row()
            } else if (civ.getDiplomacyManager(otherCiv)?.hasFlag(DiplomacyFlags.DeclarationOfFriendship) == true) {
                val friendText = ColorMarkupLabel("Friends with [${getCivName(otherCiv)}]", Color.GREEN)
                val turnsLeftText = " (${civ.getDiplomacyManager(otherCiv)?.getFlag(DiplomacyFlags.DeclarationOfFriendship)} ${Fonts.turn})".toLabel()
                politicsTable.add(friendText)
                politicsTable.add(turnsLeftText).row()
            }
        }
        politicsTable.row()

        // denounced civs
        for (otherCiv in civ.getKnownCivs()) {
            if (civ.getDiplomacyManager(otherCiv)?.hasFlag(DiplomacyFlags.Denunciation) == true) {
                val denouncedText = ColorMarkupLabel("Denounced [${getCivName(otherCiv)}]", Color.RED)
                val turnsLeftText = "(${civ.getDiplomacyManager(otherCiv)?.getFlag(DiplomacyFlags.Denunciation)} ${Fonts.turn})".toLabel()
                politicsTable.add(denouncedText)
                politicsTable.add(turnsLeftText).row()
            }
        }
        politicsTable.row()

        //allied CS
        for (cityState in gameInfo.getAliveCityStates()) {
            if (cityState.getDiplomacyManager(civ)?.isRelationshipLevelEQ(RelationshipLevel.Ally) == true) {
                val alliedText = ColorMarkupLabel("Allied with [${getCivName(cityState)}]", Color.CYAN)
                politicsTable.add(alliedText).row()
            }
        }

        return politicsTable
    }

    //endregion
    //region Diagram View ("Ball of Yarn")

    private val diagramPad = 8f

    // Refresh content and determine landscape/portrait layout
    private fun updateDiagram() {
        persistableData.showDiagram = true
        val politicsButton = "Show global politics".toTextButton().onClick {
            updatePoliticsTable()
            overviewScreen.resizePage(this)  // Or else the header stays curernt size, which with any non-empty diagram is most of the client area
        }

        val toggleCityStatesButton: TextButton = Constants.cityStates.toTextButton().apply {
            onClick {
                persistableData.includeCityStates = !persistableData.includeCityStates
                updateDiagram()
            }
        }

        val civTableScroll = AutoScrollPane(civTable).apply {
            setOverscroll(false, false)
        }
        val floatingTable = Table().apply {
            add(toggleCityStatesButton).pad(10f).row()
            add(politicsButton).row()
            add(civTableScroll).pad(10f)
        }

        val hideCivsCount = viewingPlayer.getCiv().shouldHideCivCount() ||
            persistableData.includeCityStates && viewingPlayer.getCiv().hideCityStateCount()
        relevantCivsCount = if (hideCivsCount) "?"
            else gameInfo.civilizations.count {
                !it.isSpectator() && !it.isBarbarian && (persistableData.includeCityStates || !it.isCityState)
            }.tr()
        undefeatedCivs = (if (viewingPlayer.isSpectator()) emptyList() else listOf(viewingPlayer.getCiv())) +
                viewingPlayer.getCiv().diplomacyFunctions.getKnownCivsSorted(persistableData.includeCityStates)
        defeatedCivs = viewingPlayer.getCiv().diplomacyFunctions.getKnownCivsSorted(persistableData.includeCityStates, true)
            .filter { it.isDefeated() }.toList()

        clear()
        fixedContent.clear()

        showDiplomacyGroup = undefeatedCivs.any { it != viewingPlayer.getCiv() }
        updateCivTable(2)
        portraitMode = !showDiplomacyGroup ||
                civTable.minWidth > overviewScreen.stage.width / 2 ||
                overviewScreen.isPortrait()
        val table = if (portraitMode) this else fixedContent

        if (showDiplomacyGroup) {
            val diplomacySize = (overviewScreen.stage.width - (if (portraitMode) 0f else civTable.minWidth))
                .coerceAtMost(overviewScreen.centerAreaHeight)
            if (Display.isPhoneSized()) {
                // On a card like everything else in the overview
                val card = Table()
                card.background = PanelStyle(true).card()
                // The card's own edges and a margin beside it come off the width
                val inner = diplomacySize - card.padLeft - card.padRight - 4 * diagramPad
                card.add(GlobalPoliticsDiagramGroup(undefeatedCivs, inner)).pad(diagramPad)
                table.add(card).top()
            } else table.add(GlobalPoliticsDiagramGroup(undefeatedCivs, diplomacySize)).top()
        }

        if (portraitMode) {
            if (showDiplomacyGroup) table.row()
            val columns = 2 * (overviewScreen.stage.width / civTable.minWidth).roundToInt()
            if (columns > 2) {
                updateCivTable(columns)
                if (civTable.minWidth > overviewScreen.stage.width)
                    updateCivTable(columns - 2)
            }
        }

        table.add(floatingTable)
        toggleCityStatesButton.style = if (persistableData.includeCityStates) {
            BaseScreen.skin.get("negative", TextButton.TextButtonStyle::class.java)
        } else {
            BaseScreen.skin.get("positive", TextButton.TextButtonStyle::class.java)
        }
        civTableScroll.setScrollingDisabled(portraitMode, portraitMode)
    }

    /** Same as [Civilization.shouldHideCivCount] but for City-States instead of Major Civs */
    @Readonly
    private fun Civilization.hideCityStateCount(): Boolean {
        if (!gameInfo.gameParameters.randomNumberOfCityStates) return false
        val knownCivs = 1 + getKnownCivs().count { it.isCityState }
        if (knownCivs >= gameInfo.gameParameters.maxNumberOfCityStates) return false
        if (hasUnique(UniqueType.OneTimeRevealEntireMap)) return false
        return true
    }

    private fun updateCivTable(columns: Int) = civTable.apply {
        clear()
        addTitleInfo(columns)
        addCivsCategory(columns, "alive", undefeatedCivs.filter { it != viewingPlayer.getCiv() })
        addCivsCategory(columns, "defeated", defeatedCivs)
        layout()
    }

    private fun getCivMiniTable(civInfo: Civilization): Table {
        val table = Table()
        table.add(ImageGetter.getNationPortrait(civInfo.nation, 25f)).pad(5f)
        table.add(civInfo.civName.toLabel(hideIcons = true)).left().padRight(10f)
        table.touchable = Touchable.enabled
        table.onClick {
            if (civInfo.isDefeated() || viewingPlayer.isSpectator() || civInfo == viewingPlayer.getCiv()) return@onClick
            UncivGame.Current.pushScreen{
                DiplomacyScreen(viewingPlayer, viewingPlayer.gameView.getForeignCivView(civInfo))
            }
        }
        return table
    }

    private fun Table.addTitleInfo(columns: Int) {
        add("[$relevantCivsCount] Civilizations in the game".toLabel()).colspan(columns).row()
        if (!viewingPlayer.isSpectator()) {
            add("Our Civilization:".toLabel()).colspan(columns).left().padLeft(10f).padTop(10f).row()
            add(getCivMiniTable(viewingPlayer.getCiv())).left()
            val scoreText = if (viewingPlayer.getCiv().isDefeated()) Fonts.death.toString()
                else viewingPlayer.getCiv().calculateTotalScore().toInt().tr()
            add(scoreText.toLabel()).left().row()
        }
        val turnsTillNextDiplomaticVote = viewingPlayer.getCiv().getTurnsTillNextDiplomaticVote() ?: return
        add("Turns until the next\ndiplomacy victory vote: [$turnsTillNextDiplomaticVote]".toLabel()).colspan(columns).row()
    }

    private fun Table.addCivsCategory(columns: Int, aliveOrDefeated: String, civs: List<Civilization>) {
        addSeparator()
        val count = civs.count()
        add("Known and $aliveOrDefeated ([$count])".toLabel())
            .pad(5f).colspan(columns).row()
        if (count == 0) return
        addSeparator()

        var currentColumn = 0
        var lastCivWasMajor = false
        fun advanceCols(delta: Int) {
            currentColumn += delta
            if (currentColumn >= columns) {
                row()
                currentColumn = 0
            }
            lastCivWasMajor = delta == 2
        }

        for (civ in civs) {
            if (lastCivWasMajor && civ.isCityState)
                advanceCols(columns)
            add(getCivMiniTable(civ)).left()
            if (civ.isCityState) {
                advanceCols(1)
            } else {
                add(civ.calculateTotalScore().toInt().toLabel()).left()
                advanceCols(2)
            }
        }
    }

    //endregion
}
