package com.unciv.ui.screens.pickerscreens.policytree

import kotlin.math.roundToInt
import com.unciv.utils.Display
import com.unciv.ui.components.widgets.SidewaysHint
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.models.TutorialTrigger
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.Policy
import com.unciv.models.ruleset.Policy.PolicyBranchType
import com.unciv.models.ruleset.PolicyBranch
import com.unciv.models.translations.tr
import com.unciv.ui.components.InputDisabling
import com.unciv.ui.components.extensions.isEnabled
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.ui.screens.pickerscreens.PolicyPickerScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.utils.Concurrency
import kotlin.math.max
import kotlin.math.min

/** Social policies: a card per branch and a docked detail panel. See docs/ios-port/Tech-tree.md. */
class PolicyTreeScreen private constructor(
    private val civ: Civilization,
    private val canChangeState: Boolean,
    select: String?,
    private val restoreScroll: Pair<Float, Float>? = null
) : BaseScreen(), RecreateOnResize {

    companion object {
        /** The policy picker the player chose in the options */
        fun create(civ: Civilization, canChangeState: Boolean, select: String? = null): BaseScreen =
            if (UncivGame.Current.settings.classicPickerScreens) PolicyPickerScreen(civ, canChangeState, select)
            else PolicyTreeScreen(civ, canChangeState, select)

        private const val maxPanelWidth = 372f
        private const val maxPhonePanelWidth = 280f
        private const val barHeight = 72f
        private const val cardWidth = 336f
        private const val cardGap = 8f
    }

    private val model = PolicyTreeModel(civ, canChangeState)
    private val style = PolicyStyle()
    private val isBesideTree = !isPortrait()
    // Narrower on a phone, so that the cards are wide enough for the longest names at a readable size
    private val panelWidth = min(if (Display.isPhoneSized()) maxPhonePanelWidth else maxPanelWidth, stage.width * 0.42f)
    /** On phones whole columns fill what the panel and the arrows leave, so none is cut off */
    private val columnsInView: Int
    private val columnWidth: Float
    private val root = Table()
    private val panel = Table()
    private val cards = ArrayList<PolicyBranchCard>()
    private val scroll: AutoScrollPane
    private lateinit var selected: Policy

    init {
        val treeWidth = stage.width - (if (isBesideTree) panelWidth else 0f) - 2 * SidewaysHint.arrowWidth
        columnsInView = max(1, (treeWidth / (cardWidth + cardGap)).roundToInt())
        columnWidth = if (Display.isPhoneSized()) treeWidth / columnsInView - cardGap else cardWidth
        root.setFillParent(true)
        stage.addActor(root)

        val treeHeight = (if (isBesideTree) stage.height else stage.height * 0.6f) - barHeight
        scroll = AutoScrollPane(createCards(treeHeight))
        scroll.setOverscroll(false, false)

        val tree = Table()
        tree.add(toolbar()).growX().height(barHeight).row()
        if (Display.isPhoneSized())
            tree.add(SidewaysHint(scroll, columnsInView * (columnWidth + cardGap))).grow().minHeight(0f)
        else tree.add(scroll).grow().minHeight(0f)
        root.add(tree).grow().minHeight(0f)
        panel.background = skinStrings.getUiBackground("PolicyScreen/DetailPanel", skinStrings.roundedEdgeRectangleShape, Color(0.05f, 0.12f, 0.14f, 1f))
        panel.touchable = Touchable.enabled
        if (isBesideTree) root.add(panel).width(panelWidth).growY()
        else {
            root.row()
            root.add(panel).growX().height(stage.height * 0.4f)
        }

        val policies = model.ruleset.policies
        val first = policies[select]
            ?: model.branches.flatMap { listOf(it) + model.membersOf(it) }.firstOrNull { model.canAdopt(it) && !(it is PolicyBranch) }
            ?: model.branches.firstOrNull { model.canAdopt(it) }
            ?: model.branches.firstOrNull()
        if (first != null) select(first)
        root.validate()
        if (restoreScroll != null) {
            scroll.scrollX = restoreScroll.first
            scroll.scrollY = restoreScroll.second
        } else if (first != null) showCardOf(first)
        scroll.updateVisualScroll()

        globalShortcuts.add(KeyboardBinding.Civilopedia) { if (::selected.isInitialized) openCivilopedia(selected.makeLink()) }
        displayTutorial(TutorialTrigger.CultureAndPolicies)
    }

    override fun getCivilopediaRuleset() = model.ruleset

    override fun recreate(): BaseScreen =
        PolicyTreeScreen(civ, canChangeState, if (::selected.isInitialized) selected.name else null, scroll.scrollX to scroll.scrollY)

    //region Building

    private fun createCards(available: Float): Table {
        val table = Table()
        table.defaults().pad(cardGap / 2)
        val branches = model.branches.filter { it.policies.isNotEmpty() }
        val policyRows = branches.maxOfOrNull { PolicyBranchLayout.rowsOf(PolicyBranchCard.entriesOf(model, it)) } ?: 0
        val cardRows = max(1, (available / (PolicyBranchCard.heightFor(policyRows) + cardGap)).toInt())
        val perRow = (branches.size + cardRows - 1) / cardRows
        for ((index, branch) in branches.withIndex()) {
            val width = PolicyBranchCard.widthFor(model, branch, columnWidth)
            val card = PolicyBranchCard(model, style, branch, width, policyRows, ::select)
            cards += card
            table.add(card)
            if ((index + 1) % max(1, perRow) == 0) table.row()
        }
        return table
    }

    private fun toolbar(): Table {
        val bar = Table()
        val close = Constants.close.toTextButton()
        close.onActivation { game.popScreen() }
        close.keyShortcuts.add(KeyCharAndCode.BACK)
        bar.add(close).height(barHeight - 4f).pad(2f)

        val status = Table()
        val left: String
        var right = ""
        when {
            model.isEverythingAdopted -> left = "All policies adopted".tr()
            model.freePolicies > 0 -> left = "Free policies: [${model.freePolicies}]".tr()
            else -> {
                left = "Next policy".tr()
                right = "${model.storedCulture.tr()}/${model.neededCulture.tr()}${Fonts.culture}"
                if (model.storedCulture < model.neededCulture) model.turnsToNext()?.let { right += "  $it${Fonts.turn}" }
            }
        }
        val isReady = model.freePolicies > 0 || model.storedCulture >= model.neededCulture
        status.add(plain(left, if (isReady) style.brass else Color.WHITE, 20)).left().expandX()
        status.add(plain(right, size = 20)).right().row()
        if (!model.isEverythingAdopted) {
            val width = stage.width - (if (isBesideTree) panelWidth else 0f) - close.prefWidth - 44f
            val share = if (isReady) 1f else model.storedCulture / max(1, model.neededCulture).toFloat()
            status.add(ImageGetter.ProgressBar(width, 6f, false)
                .setBackground(skinStrings.getNamedColor("ink-950", Color.BLACK))
                .setProgress(skinStrings.getNamedColor("brass-400", Color.GOLD), share)).colspan(2).padTop(4f)
        }
        bar.add(status).growX().pad(0f, 16f, 0f, 16f)
        return bar
    }

    private fun plain(text: String, color: Color = Color.WHITE, size: Int = 18): Label =
        Label(text, "".toLabel(color, size).style).apply { setFontScale("".toLabel(fontSize = size).fontScaleX) }

    //endregion
    //region Details

    private fun select(policy: Policy) {
        selected = policy
        for (card in cards) card.setSelected(policy.name)
        updatePanel()
    }

    private fun showCardOf(policy: Policy) {
        val card = cards.firstOrNull { it.branch === policy.branch } ?: return
        scroll.scrollTo(card.x, card.y, card.width, card.height, true, false)
        if (Display.isPhoneSized()) {
            // Start at the edge of a column
            val columnStep = columnWidth + cardGap
            scroll.scrollX = ((card.x - cardGap / 2) / columnStep).roundToInt() * columnStep
        }
        // Cards of mods may be larger than the screen: start at their upper left
        scroll.scrollX = min(scroll.scrollX, min(card.x - cardGap / 2, scroll.maxX))
        scroll.scrollY = min(scroll.scrollY, scroll.actor.height - card.y - card.height)
    }

    private fun updatePanel() {
        val policy = selected
        val width = (if (isBesideTree) panelWidth else stage.width) - panel.padLeft - panel.padRight - 16f
        panel.clearChildren()
        panel.add(header(policy, width)).growX().pad(4f, 8f, 4f, 8f).row()
        panel.add(ImageGetter.getWhiteDot().apply { color = ThemeStyles.lineColor(Color.WHITE) }).height(1f).growX().pad(2f, 8f, 2f, 8f).row()

        val content = Table().top().left()
        val textWidth = width - 12f
        val branch = policy.branch
        val completion = model.completionOf(branch)
        if (policy is PolicyBranch) addSection(content, "On adoption", model.effects(policy), textWidth)
        else addSection(content, null, model.effects(policy), textWidth)
        if (completion != null && completion !== policy) {
            val progress = " (${model.adoptedMembers(branch).tr()}/${model.membersOf(branch).size.tr()})"
            addSection(content, (if (policy is PolicyBranch) "On completion".tr() else "When [${branch.name}] is complete".tr(hideIcons = true)) + progress,
                model.effects(completion), textWidth, isTranslated = true)
        }
        val details = AutoScrollPane(content)
        details.setOverscroll(false, false)
        details.setScrollingDisabled(true, false)
        details.setFadeScrollBars(false)
        panel.add(details).grow().pad(0f, 8f, 0f, 8f).row()
        panel.add(footer(policy, width)).growX().pad(6f, 8f, 6f, 8f)
    }

    private fun header(policy: Policy, width: Float): Table {
        val table = Table()
        val state = model.stateOf(policy)
        table.add(PolicyStyle.icon(policy).apply { color = style.brass }).size(48f).pad(6f, 6f, 6f, 14f)
        val titles = Table()
        val titleWidth = width - 68f - 80f
        titles.defaults().left().width(titleWidth)
        val isCompletion = policy.policyBranchType == PolicyBranchType.BranchComplete
        val name = (if (isCompletion) policy.branch.name else policy.name).tr(hideIcons = true)
        titles.add(plain(name, ThemeStyles.headingColor, 26).apply {
            PolicyStyle.fitWords(this, titleWidth)
            wrap = true
        }).row()
        val stateText = when {
            isCompletion -> if (model.isAdopted(policy)) "Completed" else "On completion"
            else -> state.title
        }.tr()
        val subtitle = if (policy is PolicyBranch || isCompletion) stateText else policy.branch.name.tr(hideIcons = true) + " · " + stateText
        titles.add(plain(subtitle, style.muted, 16).apply { wrap = true })
        table.add(titles).growX()
        val pedia = "?".toTextButton()
        pedia.onClick { openCivilopedia(policy.makeLink()) }
        table.add(pedia).size(72f).padLeft(8f)
        return table
    }

    private fun addSection(table: Table, title: String?, lines: List<String>, width: Float, isTranslated: Boolean = false) {
        if (lines.isEmpty()) return
        if (title != null)
            table.add(plain(if (isTranslated) title else title.tr(), style.brass).apply { wrap = true })
                .width(width).left().padTop(12f).padBottom(2f).row()
        for (line in lines) {
            val row = Table()
            row.add(plain("•", style.brass)).top().width(18f)
            row.add(plain(line).apply { wrap = true }).width(width - 18f)
            table.add(row).left().padTop(6f).row()
        }
    }

    private fun footer(policy: Policy, width: Float): Table {
        val table = Table()
        if (model.isAdopted(policy)) return table
        for (reason in model.reasons(policy).take(3))
            table.add(plain(reason, style.muted, 16).apply { wrap = true; setAlignment(Align.center) }).width(width).padBottom(4f).row()
        if (policy.policyBranchType == PolicyBranchType.BranchComplete) return table
        val adopt = "Adopt".toTextButton()
        ThemeStyles.setPrimary(adopt, Color.GREEN)
        adopt.onClick { confirmAdoption(policy) }
        adopt.isEnabled = model.canAdopt(policy)
        table.add(adopt).growX().minHeight(72f)
        return table
    }

    //endregion

    private fun confirmAdoption(policy: Policy) {
        if (!model.canAdopt(policy)) return
        ConfirmPopup(this, "Are you sure you want to adopt [${policy.name}]?", "Adopt", true) { adopt(policy) }.open(force = true)
    }

    private fun adopt(policy: Policy) {
        // Fast repeated taps must not adopt twice - #4977
        if (!model.canAdopt(policy)) return
        Concurrency.run {
            InputDisabling.withInputDisabled { model.adopt(policy) }
            Concurrency.runOnGLThread {
                com.unciv.ui.audio.SoundPlayer.play(UncivSound.Policy)
                // Adopting may have opened another screen, like the great person picker
                if (game.screen !== this@PolicyTreeScreen) game.popScreen()
                else game.replaceCurrentScreen { recreate() }
            }
        }
    }
}
