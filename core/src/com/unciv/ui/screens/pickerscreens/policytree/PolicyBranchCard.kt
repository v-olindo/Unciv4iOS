package com.unciv.ui.screens.pickerscreens.policytree

import com.unciv.ui.components.fonts.Fonts
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.Policy
import com.unciv.models.ruleset.PolicyBranch
import com.unciv.models.translations.tr
import com.unciv.ui.components.NonTransformGroup
import com.unciv.ui.components.extensions.colorFromRGB
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.RoutedLine

/** Images and colors for the states of policies */
internal class PolicyStyle {
    private val strings = BaseScreen.skinStrings
    val brass: Color = strings.getNamedColor("brass-200", Color.GOLD)
    val muted: Color = strings.getNamedColor("text-muted", Color.LIGHT_GRAY)
    val adoptedLine: Color = strings.getNamedColor("brass-400", Color.GOLD)
    val openLine: Color = strings.getNamedColor("teal-300", Color.WHITE)
    val lockedLine: Color = muted.cpy().lerp(strings.getNamedColor("ink-900", Color.BLACK), 0.55f)

    // UiElementDocsWriter reads the source, so these paths are written out
    private val adopted = strings.getUiBackground("PolicyScreen/Node/Adopted", strings.roundedEdgeRectangleSmallShape, colorFromRGB(133, 104, 20))
    private val adoptable = strings.getUiBackground("PolicyScreen/Node/Adoptable", strings.roundedEdgeRectangleSmallShape, colorFromRGB(37, 107, 102))
    private val locked = strings.getUiBackground("PolicyScreen/Node/Locked", strings.roundedEdgeRectangleSmallShape, colorFromRGB(20, 20, 20))
    val selected: Drawable = strings.getUiBackground("PolicyScreen/Node/Selected", strings.roundedEdgeRectangleMidBorderShape, Color.GOLD)
    val card: Drawable = strings.getUiBackground("PolicyScreen/BranchCard", strings.roundedEdgeRectangleShape, colorFromRGB(5, 45, 65))

    fun background(state: PolicyTreeModel.State): Drawable = when (state) {
        PolicyTreeModel.State.Adopted -> adopted
        PolicyTreeModel.State.Adoptable -> adoptable
        else -> locked
    }

    fun textColor(state: PolicyTreeModel.State) = if (state == PolicyTreeModel.State.Locked) muted else Color.WHITE
    fun iconColor(state: PolicyTreeModel.State): Color = when (state) {
        PolicyTreeModel.State.Adopted -> brass
        PolicyTreeModel.State.Locked -> muted.cpy().apply { a = 0.55f }
        else -> Color.WHITE.cpy()
    }

    companion object {
        fun icon(policy: Policy): Image {
            val path = if (policy is PolicyBranch) "PolicyBranchIcons/" + policy.name else "PolicyIcons/" + policy.name
            return ImageGetter.getImage(if (ImageGetter.imageExists(path)) path else "OtherIcons/Star")
        }

        /** Shrinks the text until its longest word fits, as labels break words otherwise. Not below two thirds, that would be unreadable. */
        fun fitWords(label: Label, width: Float) {
            val space = width * 0.96f  // wrapping measures a little differently
            val longest = label.text.toString().split(' ', '\n').maxOf { word ->
                // Unless set, a label uses whatever scale the font happens to have
                Label(word, label.style).apply { setFontScale(1f) }.prefWidth
            }
            // On a phone never below the smallest size that is read there, see Fonts.legible
            val least = maxOf(label.fontScaleX * 0.67f, Fonts.legible(13) / Fonts.ORIGINAL_FONT_SIZE)
            if (longest * label.fontScaleX > space) label.setFontScale(maxOf(space / longest, minOf(least, label.fontScaleX)))
        }

        /** Wraps the text, and cuts it off after a word where it would get higher than [height].
         *  Labels can do either, but not both. */
        fun wrapWithin(label: Label, width: Float, height: Float) {
            label.wrap = true
            label.width = width
            val words = label.text.toString().split(' ')
            fun fits(count: Int): Boolean {
                label.setText(words.take(count).joinToString(" ") + if (count < words.size) "..." else "")
                label.validate()
                return label.prefHeight <= height
            }
            if (fits(words.size)) return
            var good = 1
            var bad = words.size
            while (bad - good > 1) {
                val middle = (good + bad) / 2
                if (fits(middle)) good = middle else bad = middle
            }
            fits(good)
        }
    }
}

/** One policy branch as a tree: the opening policy as header, its policies below, and the reward for completing it */
internal class PolicyBranchCard(
    private val model: PolicyTreeModel,
    private val style: PolicyStyle,
    val branch: PolicyBranch,
    cardWidth: Float,
    rowCount: Int,
    private val onSelect: (Policy) -> Unit
) : NonTransformGroup() {

    companion object {
        private const val padding = 9f
        private const val nameTop = 4f
        /** The longest names are a few letters wider than their column; neighbors are a column apart */
        private const val nameOverhang = 6f
        private const val headerHeight = 72f
        private const val completionHeight = 72f

        fun heightFor(rowCount: Int) = 2 * padding + headerHeight + completionHeight + 8f +
            rowCount * (PolicyBranchLayout.nodeHeight + PolicyBranchLayout.rowGap)

        fun widthFor(model: PolicyTreeModel, branch: PolicyBranch, least: Float) =
            maxOf(least, PolicyBranchLayout.widthFor(entriesOf(model, branch)) + 2 * padding)

        fun entriesOf(model: PolicyTreeModel, branch: PolicyBranch) = model.membersOf(branch).map {
            PolicyBranchLayout.Entry(it.name, it.row, it.column, it.requires.orEmpty())
        }
    }

    private val inner = cardWidth - 2 * padding
    private val layout = PolicyBranchLayout(entriesOf(model, branch), inner, rowCount)
    private val outlines = HashMap<String, Actor>()
    /** One-line names leave a gap where lines would seem to start from nowhere */
    private val spaceBelowName = HashMap<String, Float>()

    init {
        setSize(cardWidth, heightFor(rowCount))
        addActor(Image(style.card).also { it.setSize(width, height); it.touchable = Touchable.disabled })

        val treeY = padding + completionHeight + 8f
        addHeader(treeY + layout.height)
        for (policy in model.membersOf(branch)) addNode(policy, treeY)
        addActor(Lines().also { it.setPosition(padding, treeY); it.touchable = Touchable.disabled })
        model.completionOf(branch)?.let(::addCompletion)
    }

    fun setSelected(policy: String?) {
        for ((name, outline) in outlines) outline.isVisible = name == policy
    }

    private fun addSelectable(actor: Group, policy: Policy, outlineX: Float, outlineY: Float, outlineWidth: Float, outlineHeight: Float) {
        actor.touchable = Touchable.enabled
        actor.onClick { onSelect(policy) }
        addActor(actor)
        val outline = Image(style.selected)
        outline.setBounds(outlineX - 4f, outlineY - 4f, outlineWidth + 8f, outlineHeight + 8f)
        outline.touchable = Touchable.disabled
        outline.isVisible = false
        outlines[policy.name] = outline
        addActor(outline)
    }

    private fun addHeader(y: Float) {
        val state = model.stateOf(branch)
        val header = Table()
        header.background = style.background(state)
        header.pad(0f, 12f, 0f, 12f)
        header.add(PolicyStyle.icon(branch).apply { color = style.iconColor(state) }).size(42f).padRight(12f)

        val textWidth = inner - 24f - 54f
        val texts = Table()
        texts.defaults().left().width(textWidth)
        val name = branch.name.toLabel(if (state == PolicyTreeModel.State.Locked) style.muted else Color.WHITE, 24, hideIcons = true)
        PolicyStyle.fitWords(name, textWidth)
        texts.add(name).row()
        val total = model.membersOf(branch).size
        val status = when {
            state == PolicyTreeModel.State.Adopted -> "{Adopted} ${model.adoptedMembers(branch).tr()}/${total.tr()}"
            !model.isEraReached(branch) -> branch.era
            state == PolicyTreeModel.State.Locked -> "Not available"
            else -> state.title
        }
        texts.add(status.toLabel(if (state == PolicyTreeModel.State.Adopted) style.brass else style.muted, 16, hideIcons = true)
            .apply { setEllipsis(true) })
        header.add(texts).growX()
        header.setBounds(padding, y, inner, headerHeight)
        addSelectable(header, branch, padding, y, inner, headerHeight)
    }

    private fun addNode(policy: Policy, treeY: Float) {
        val spot = layout.nodes[policy.name]!!
        val state = model.stateOf(policy)
        val nodeWidth = layout.nodeWidth - 4f
        val size = PolicyBranchLayout.iconSize
        val node = NonTransformGroup()
        // The whole area with the name can be touched
        node.setBounds(padding + spot.x - nodeWidth / 2, treeY + spot.bottom, nodeWidth, PolicyBranchLayout.nodeHeight)

        val plate = Image(style.background(state))
        plate.setBounds((nodeWidth - size) / 2, PolicyBranchLayout.nameHeight, size, size)
        node.addActor(plate)
        val icon = PolicyStyle.icon(policy)
        icon.color = style.iconColor(state)
        icon.setBounds(plate.x + 12f, plate.y + 12f, size - 24f, size - 24f)
        node.addActor(icon)
        if (state == PolicyTreeModel.State.Adopted) {
            // Not by color alone
            val tick = ImageGetter.getImage("OtherIcons/Checkmark")
            tick.color = style.brass
            tick.setBounds(plate.x + size - 19f, plate.y + 3f, 16f, 16f)
            node.addActor(tick)
        }
        val name = policy.name.toLabel(style.textColor(state), 16, Align.top or Align.center, hideIcons = true)
        // Only a single word too long for its column reaches past it; names of several words wrap
        val longestWord = policy.name.tr(hideIcons = true).split(' ').maxOf { word ->
            Label(word, name.style).apply { setFontScale(name.fontScaleX) }.prefWidth
        }
        val overhang = if (longestWord > nodeWidth * 0.96f) nameOverhang else 0f
        PolicyStyle.fitWords(name, nodeWidth + 2 * overhang)
        name.wrap = true
        name.setAlignment(Align.top, Align.center)
        name.setBounds(-overhang, 0f, nodeWidth + 2 * overhang, PolicyBranchLayout.nameHeight - nameTop)
        name.validate()
        spaceBelowName[policy.name] = (PolicyBranchLayout.nameHeight - nameTop - 3f - name.prefHeight).coerceAtLeast(0f)
        node.addActor(name)
        addSelectable(node, policy, node.x + plate.x, node.y + plate.y, size, size)
    }

    private fun addCompletion(policy: Policy) {
        val isDone = model.isAdopted(policy)
        val row = Table()
        row.background = style.background(if (isDone) PolicyTreeModel.State.Adopted else PolicyTreeModel.State.Locked)
        row.pad(2f, 10f, 2f, 10f)
        row.add(ImageGetter.getImage("OtherIcons/Star").apply { color = if (isDone) style.brass else style.muted }).size(24f).padRight(10f)
        val texts = Table()
        val textWidth = inner - 20f - 34f
        texts.defaults().left().width(textWidth)
        texts.add((if (isDone) "Completed" else "On completion").toLabel(style.brass, 16)).row()
        val summary = Label(model.effects(policy).joinToString("; "), "".toLabel(if (isDone) Color.WHITE else style.muted, 15).style)
        summary.setFontScale("".toLabel(fontSize = 15).fontScaleX)
        PolicyStyle.wrapWithin(summary, textWidth, 38f)
        texts.add(summary)
        row.add(texts)
        row.setBounds(padding, padding, inner, completionHeight)
        addSelectable(row, policy, padding, padding, inner, completionHeight)
    }

    private inner class Lines : Actor() {
        private val lines = layout.links.map { link ->
            val isAdopted = model.isAdopted(model.ruleset.policies[link.to]!!)
            val isOpen = if (link.from == null) model.isAdopted(branch) else model.isAdopted(model.ruleset.policies[link.from]!!)
            val points = link.points.copyOf()
            points[1] += spaceBelowName[link.from] ?: 0f
            // Those that matter more go on top
            Triple(RoutedLine(points, 8f), if (isAdopted) style.adoptedLine else if (isOpen) style.openLine else style.lockedLine,
                if (isAdopted) 2 else if (isOpen) 1 else 0)
        }.sortedBy { it.third }

        override fun draw(batch: Batch, parentAlpha: Float) {
            for ((line, color, _) in lines) line.draw(batch, color, 2.5f, parentAlpha, x, y)
        }
    }
}
