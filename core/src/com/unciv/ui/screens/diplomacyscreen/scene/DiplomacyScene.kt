package com.unciv.ui.screens.diplomacyscreen.scene

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.civilization.diplomacy.RelationshipLevel
import com.unciv.logic.trade.Trade
import com.unciv.models.translations.tr
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toStringSigned
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.ThemeTextures
import com.unciv.ui.theme.dimWithReason
import kotlin.math.roundToInt

/**
 *  Places the parts of the diplomacy screen, see docs/ios-port/Diplomacy.md: a row of known civilizations, the [figure][showScene]
 *  of the one we talk to on paper, and the [desk][setDesk] with facts and actions.
 */
class DiplomacyScene(internal val screen: DiplomacyScreen, selected: Civilization?) {
    internal val style = PanelStyle(screen.isPortrait())
    internal val viewer get() = screen.viewingCiv
    internal val canAct get() = !screen.isNotPlayersTurn()

    private val civList = Table()
    private val civPane = ScrollPane(civList)
    private val civPanel = Table()
    private val paper = Table().blocksMap()
    private val desk = Table().blocksMap().apply { background = style.panel() }
    private var deskArea = Rectangle()
    /** What the desk shows, to come back to it after a change */
    private var back: (() -> Unit)? = null

    var current: Civilization? = null
        private set
    /** What they said last, instead of a greeting */
    private var words: String? = null
    /** Stays while we talk to the same one, so that their face changes before our eyes when the relation does */
    private var figure: LeaderFigure? = null
    private var figureOf: Civilization? = null

    /** Room for the desk's contents */
    val deskWidth get() = deskArea.width - desk.padLeft - desk.padRight

    init {
        civPane.setOverscroll(false, false)
        civPanel.background = style.panel()
        civPanel.add(civPane).grow()
        paper.background = PaperInk.background()
        layout()
        for (actor in listOf(civPanel, paper, desk)) screen.stage.addActor(actor)

        val known = viewer.diplomacyFunctions.getKnownCivsSorted().toList()
        // Never start with an empty desk
        val first = selected ?: known.firstOrNull { it.isMajorCiv() } ?: known.firstOrNull()
        if (first != null) select(first) else {
            civPanel.isVisible = false
            paper.isVisible = false
            setDesk("Diplomacy", Table().apply { add(style.text("You have not met anyone yet.", color = style.muted)).pad(20f) }, null)
        }
    }

    private fun layout() {
        val safe = screen.safeAreaBoundsInWorld()
        val gap = style.gap
        val inside = Rectangle(safe.x + gap, safe.y + gap, safe.width - 2 * gap, safe.height - 2 * gap)
        val listSize = style.touch + 26f
        if (style.isPortrait) {
            civPane.setScrollingDisabled(false, true)
            civPanel.setBounds(inside.x, inside.y + inside.height - listSize, inside.width, listSize)
            val paperHeight = (inside.height * 0.22f).coerceIn(200f, 300f)
            paper.setBounds(inside.x, civPanel.y - gap - paperHeight, inside.width, paperHeight)
            deskArea = Rectangle(inside.x, inside.y, inside.width, paper.y - gap - inside.y)
        } else {
            civPane.setScrollingDisabled(true, false)
            civPanel.setBounds(inside.x, inside.y, listSize, inside.height)
            val paperWidth = (inside.width * 0.33f).coerceIn(250f, 420f)
            paper.setBounds(civPanel.x + listSize + gap, inside.y, paperWidth, inside.height)
            val left = paper.x + paperWidth + gap
            deskArea = Rectangle(left, inside.y, inside.x + inside.width - left, inside.height)
        }
        desk.setBounds(deskArea.x, deskArea.y, deskArea.width, deskArea.height)
    }

    //region Who
    fun updateCivList() {
        civList.clear()
        val iconSize = style.touch - 14f
        var selectedCell: Actor? = null
        for (civ in viewer.diplomacyFunctions.getKnownCivsSorted()) {
            val button = Table()
            button.touchable = Touchable.enabled
            if (civ == current) {
                button.background = style.rowSelected()
                selectedCell = button
            }
            val portrait = getPortrait(civ, iconSize)
            getStatusMark(civ)?.let {
                portrait.addActor(it)
                it.setPosition(portrait.width, 0f, Align.bottomRight)
            }
            if (civ.isCityState && civ.questManager.haveQuestsFor(viewer)) {
                val quest = getQuestMark(style.touch * 0.31f)
                portrait.addActor(quest)
                quest.setPosition(portrait.width, portrait.height, Align.topRight)
            }
            button.add(portrait)
            button.onClick { select(civ) }
            val cell = civList.add(button).size(style.touch, style.touch + 4f)
            if (!style.isPortrait) cell.growX().row()
        }
        civList.pack()
        civPanel.validate()  // the pane needs its size first
        civPane.validate()
        if (selectedCell != null) {
            civPane.scrollTo(selectedCell.x, selectedCell.y, selectedCell.width, selectedCell.height, true, true)
            civPane.updateVisualScroll()
        }
    }

    /** Leaders show their face. City-states show what they are good at: their nation icons are all the same. */
    private fun getPortrait(civ: Civilization, iconSize: Float): Group {
        if (LeaderFigure.hasFace(civ.nation))
            return Group().apply { setSize(iconSize, iconSize); addActor(LeaderFigure(civ.nation, iconSize)) }
        val size = iconSize - 6f
        val icon = "CityStateIcons/${civ.nation.cityStateType}"
        if (!civ.isCityState || !ImageGetter.imageExists(icon)) return ImageGetter.getNationPortrait(civ.nation, size)
        return ImageGetter.getImage(icon).apply { color = civ.nation.getInnerColor() }
            .surroundWithCircle(size * 0.92f, color = civ.nation.getOuterColor())
            .surroundWithCircle(size, false, color = civ.nation.getInnerColor())
    }

    internal fun getQuestMark(size: Float) =
        ImageGetter.getImage("OtherIcons/Quest").surroundWithCircle(size, color = Color.GOLDENROD)

    /** A symbol as well as a color, so that it doesn't take color vision to see who is at war with us */
    private fun getStatusMark(civ: Civilization): Actor? {
        val diplomacy = civ.getDiplomacyManager(viewer)!!
        val level = getLevel(civ)
        val (image, color) = when {
            civ.isAtWarWith(viewer) -> "OtherIcons/War" to Color(0.75f, 0.2f, 0.17f, 1f)
            diplomacy.diplomaticStatus == DiplomaticStatus.DefensivePact -> "OtherIcons/Shield" to Color(0.55f, 0.35f, 0.75f, 1f)
            level == RelationshipLevel.Ally -> "OtherIcons/Star" to Color(0.2f, 0.6f, 0.65f, 1f)
            level > RelationshipLevel.Neutral -> "OtherIcons/New" to Color(0.15f, 0.5f, 0.4f, 1f)
            level <= RelationshipLevel.Enemy -> "OtherIcons/Reduce" to Color(0.8f, 0.42f, 0.15f, 1f)
            else -> return null
        }
        return ImageGetter.getImage(image).apply { this.color = Color.WHITE }.surroundWithCircle(style.touch * 0.33f, color = color)
    }

    /** Between two humans there are only the facts */
    internal fun getLevel(civ: Civilization): RelationshipLevel {
        val diplomacy = civ.getDiplomacyManager(viewer)!!
        if (!civ.isHuman() || !viewer.isHuman()) return diplomacy.relationshipLevel()
        return RelationshipLevel.entries.firstOrNull { it.name == screen.getHumanRelationshipText(diplomacy) }
            ?: RelationshipLevel.Ally
    }

    fun select(civ: Civilization) {
        current = civ
        words = null
        UncivGame.Current.musicController.chooseTrack(civ.civName,
            MusicMood.peaceOrWar(viewer.isAtWarWith(civ)), MusicTrackChooserFlags.setSelectNation)
        updateCivList()
        val greeting = getGreeting(civ)
        if (greeting != null) UncivGame.Current.musicController.playVoice("${civ.civName}.${greeting.second}")
        showMain()
    }

    /** Text and the name of its recording */
    private fun getGreeting(civ: Civilization): Pair<String, String>? = when {
        civ.isCityState -> null
        civ.getDiplomacyManager(viewer)!!.isRelationshipLevelLE(RelationshipLevel.Enemy) -> civ.nation.hateHello to "hateHello"
        else -> civ.nation.neutralHello to "neutralHello"
    }
    //endregion

    //region Scene
    /** They answer something we did */
    fun say(text: String) {
        words = text
        updateCivList()
        showMain()
    }

    private fun showScene() {
        val civ = current ?: return
        paper.clearChildren()
        val spoken = words ?: getGreeting(civ)?.first ?: ""
        val compass = ThemeTextures.get("Theme/Compass.png")
        if (style.isPortrait) {
            val figureSize = paper.height - 34f
            paper.add(getFigure(civ, figureSize)).size(figureSize).padRight(14f)
            val texts = Table()
            val width = paper.width - figureSize - 60f
            addTexts(texts, civ, spoken, width, Align.left)
            paper.add(texts).width(width)
        } else {
            val width = paper.width - 40f
            val figureSize = (paper.height * 0.58f).coerceAtMost(width)
            paper.add(getFigure(civ, figureSize)).size(figureSize).padBottom(8f).row()
            val texts = Table()
            addTexts(texts, civ, spoken, width, Align.center)
            paper.add(texts).width(width).row()
        }
        if (compass != null) {
            val rose = Image(compass)
            rose.color = PaperInk.text.cpy().apply { a = 0.10f }
            rose.touchable = Touchable.disabled
            val size = minOf(paper.width, paper.height) * 1.0f - 16f
            rose.setSize(size, size)
            rose.setPosition(if (style.isPortrait) paper.width - size - 8f else (paper.width - size) / 2,
                if (style.isPortrait) (paper.height - size) / 2 else paper.height - size - 8f)
            paper.addActorAt(0, rose)
        }
        paper.validate()
    }

    private fun getFigure(civ: Civilization, size: Float): LeaderFigure {
        val kept = figure?.takeIf { figureOf == civ && it.prefWidth == size }
        val result = kept ?: LeaderFigure(civ.nation, size).apply {
            touchable = Touchable.enabled
            onClick { screen.openCivilopedia(civ.nation.makeLink()) }
        }
        result.mood = LeaderMoods.of(civ, viewer)
        figure = result
        figureOf = civ
        return result
    }

    private fun addTexts(table: Table, civ: Civilization, spoken: String, width: Float, align: Int) {
        table.defaults().width(width)
        fun paperText(text: String, size: Int, color: Color = PaperInk.text) =
            style.wrapped(text, size, color, hideIcons = true).apply { setAlignment(align) }
        table.add(paperText(civ.getLeaderDisplayName(), 26)).row()
        if (civ.isCityState)
            table.add(paperText("{${civ.cityStateType.name}}, {${civ.cityStatePersonality}}", style.small, PaperInk.muted)).row()
        if (spoken.isNotEmpty())
            table.add(paperText("\u201C" + spoken.tr() + "\u201D", style.small)).padTop(4f).padBottom(4f).row()

        val diplomacy = civ.getDiplomacyManager(viewer)!!
        val level = getLevel(civ)
        val isHuman = civ.isHuman() && viewer.isHuman()
        val status = Table()
        val statusColor = when {
            civ.isAtWarWith(viewer) || level <= RelationshipLevel.Enemy || level == RelationshipLevel.Competitor -> PaperInk.bad
            level > RelationshipLevel.Neutral -> PaperInk.good
            else -> PaperInk.text
        }
        status.add(style.text(if (civ.isAtWarWith(viewer)) "War" else level.name, 24, statusColor, hideIcons = true))
        if (!isHuman) {
            val number = if (civ.isCityState) diplomacy.getInfluence() else diplomacy.opinionOfOtherCiv()
            status.add(style.text(number.roundToInt().toStringSigned(), 24, statusColor)).padLeft(12f)
        }
        val statusCell = table.add(status).padTop(6f)
        if (align == Align.left) statusCell.left() else statusCell.center()
        table.row()
        if (align == Align.left) status.left()
        if (!isHuman) {
            val scale = if (civ.isCityState) RelationScale.forInfluence(civ, viewer) else RelationScale.forOpinion(diplomacy.opinionOfOtherCiv())
            table.add(RelationScaleBar(scale, width, style)).row()
        }
    }
    //endregion

    //region Desk
    /** Facts and actions for whom we talk to. Also call this after something changed. */
    fun showMain() {
        val civ = current ?: return
        if (civ.isDefeated()) {
            screen.game.popScreen()
            return
        }
        showScene()
        if (civ.isCityState) CityStateDesk(this, civ).showMain() else MajorCivDesk(this, civ).showMain()
    }

    fun showTrade(civ: Civilization, trade: Trade? = null, offerPeace: Boolean = false) {
        if (current != civ) select(civ)
        TradeDesk(this, civ, trade, offerPeace).show()
    }

    /**
     *  @param title Untranslated
     *  @param footer Always visible below the scrolling [body]
     *  @param isScrolling `false` if the body takes care of that itself
     *  @param onBack For anything but the first page
     */
    fun setDesk(title: String, body: Table, footer: Actor?, isScrolling: Boolean = true, onBack: (() -> Unit)? = null) {
        desk.clearChildren()
        back = onBack
        val head = Table()
        if (onBack != null) {
            val button = style.iconButton(style.arrow(Align.left, style.touch * 0.36f), style.touch * 0.36f)
            button.onClick { onBack() }
            head.add(button).size(style.touch - 6f).pad(3f, 3f, 3f, 12f)
        }
        head.add(style.text(title, 26, ThemeStyles.headingColor, hideIcons = true)).expandX().left().padLeft(if (onBack == null) 10f else 0f)
        val close = style.iconButton("OtherIcons/Close")
        close.onActivation { screen.game.popScreen() }
        close.keyShortcuts.add(KeyCharAndCode.BACK) { back?.invoke() ?: screen.game.popScreen() }
        head.add(close).size(style.touch - 6f).pad(3f)
        desk.add(head).width(deskWidth).row()
        if (isScrolling) desk.add(style.scroll(body)).width(deskWidth).grow().row()
        else desk.add(body).width(deskWidth).grow().row()
        if (footer != null) desk.add(footer).width(deskWidth).padTop(6f)
        desk.validate()
    }

    /** One place for everything that can be done, in a fixed order. What can't be done now stays there and says why. */
    fun getActionGrid(actions: List<DeskAction>): Table {
        val table = Table()
        // On an iPad in landscape there is only room for two
        val columns = if (style.isPortrait || deskWidth < 3 * minActionWidth) 2 else 3
        val width = deskWidth / columns - 6f
        for ((index, action) in actions.withIndex()) {
            table.add(action.toButton(width)).width(width).height(style.touch - 4f).pad(3f)
            if ((index + 1) % columns == 0) table.row()
        }
        return table.left()
    }

    private fun DeskAction.toButton(width: Float) = style.actionButton(width, label, icon, note, isDangerous, isPrimary && isPossible).also { button ->
        if (isPossible && canAct) button.onClick { action() }
        else button.dimWithReason(if (!canAct) notYourTurn else reason.ifEmpty { "This is not possible now." })
    }
    //endregion
}

/** Less than this cuts off labels such as "Offer friendship" */
private const val minActionWidth = 180f

/** Untranslated */
internal const val notYourTurn = "You can only do this on your turn."

/**
 *  @param note What it costs or why it is not possible. Untranslated.
 *  @param icon Image name
 *  @param reason Shown on tap if it is not possible. For when the [note] has to be shorter.
 */
class DeskAction(
    val label: String,
    val icon: String,
    val note: String = "",
    val isPossible: Boolean = true,
    val isDangerous: Boolean = false,
    val isPrimary: Boolean = false,
    val reason: String = note,
    val action: () -> Unit
)
