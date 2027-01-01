package com.unciv.ui.screens.cityscreen.panels

import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Container
import com.badlogic.gdx.graphics.g2d.Batch
import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.city.CityFlags
import com.unciv.logic.city.CityFocus
import com.unciv.models.Counter
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.tile.TileResource
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.cityscreen.CityReligionInfoTable
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.DetailedStatsPopup
import com.unciv.ui.screens.cityscreen.GreatPersonPointsBreakdownPopup
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.dimWithReason

enum class CityInfoTab(val label: String, val icon: String, val binding: KeyboardBinding) {
    Growth("Growth", "StatIcons/Food", KeyboardBinding.None),
    Citizens("Citizens", "StatIcons/Specialist", KeyboardBinding.CitizenManagement),
    Buildings("Buildings", "OtherIcons/Cities", KeyboardBinding.BuildingsDetail),
    Religion("Religion", "StatIcons/Faith", KeyboardBinding.ReligionDetail)
}

/** Yields, growth and borders, citizens and specialists, what is built, and religion */
internal class CityInfoPanel(private val cityScreen: CityScreen, private val style: PanelStyle, private val yields: YieldsBar?,
    /** Whether the rare actions are part of it, for layouts without a menu for them */
    private val hasActions: Boolean = false) : Table() {
    private companion object {
        /** Remembered for the duration of one app run */
        var lastTab = CityInfoTab.Growth
    }

    private val cityView get() = cityScreen.cityView
    private val tabsTable = Table()
    private val content = Table()
    private val pane = style.scroll(content)
    private var contentWidth = 0f

    var tab = lastTab
        private set

    init {
        blocksMap()
        background = style.panel()
    }

    /** @param corner Shown at the top right, if there is no other place for it */
    fun layoutFor(width: Float, height: Float, corner: Actor?) {
        clearChildren()
        setSize(width, height)
        contentWidth = width - padLeft - padRight
        if (corner != null) {
            val top = Table()
            val stats = style.textButton("Stats")
            stats.onActivation(binding = KeyboardBinding.ShowStats) { DetailedStatsPopup(cityScreen).open() }
            top.add(stats).growX().height(style.touch - 6f).pad(3f)
            top.add(corner)
            add(top).growX().row()
        }
        if (yields != null) add(yields).width(contentWidth).row()
        add(tabsTable).width(contentWidth).padTop(4f).row()
        add(pane).width(contentWidth).padTop(4f).grow()
        validate()
    }

    /** As high as its content, if that is less than [maxHeight] */
    fun fitInto(width: Float, maxHeight: Float) {
        layoutFor(width, maxHeight, null)
        update()
        val needed = maxHeight - pane.height + content.prefHeight + 4f
        if (needed < maxHeight) setSize(width, needed)
        validate()
    }

    fun open(entry: CityInfoTab) = select(entry)

    private fun hasReligion() = cityView.isReligionEnabled() &&
        (cityView.getNumberOfFollowers().isNotEmpty() || cityView.getReligionThisIsTheHolyCityOf() != null)

    fun update() {
        yields?.update(contentWidth, 4)
        if (tab == CityInfoTab.Religion && !hasReligion()) tab = CityInfoTab.Growth
        updateTabs()
        fill()
        validate()
    }

    private fun updateTabs() {
        tabsTable.clear()
        val tabs = CityInfoTab.entries.filter { it != CityInfoTab.Religion || hasReligion() }
        val width = contentWidth / tabs.size
        for (entry in tabs) {
            val face = Table()
            val isSelected = entry == tab
            face.add(ImageGetter.getImage(entry.icon).apply {
                if (entry == CityInfoTab.Citizens || entry == CityInfoTab.Buildings) color = ThemeStyles.headingColor
            }).size(style.inline).padBottom(1f).row()
            val label = style.text(entry.label, style.small - 2, if (isSelected) Color.WHITE else style.muted)
            if (label.prefWidth > width - 8f) label.setFontScale(label.fontScaleX * (width - 8f) / label.prefWidth)
            face.add(label)
            val button = style.tab(face, isSelected)
            button.onActivation(binding = entry.binding) { select(entry) }
            tabsTable.add(button).width(width).height(style.touch - 2f)
        }
    }

    private fun select(entry: CityInfoTab) {
        tab = entry
        lastTab = entry
        pane.scrollY = 0f
        update()
        cityScreen.panels!!.onInfoTabChanged()
    }

    fun leaveCitizens() {
        if (tab == CityInfoTab.Citizens) select(CityInfoTab.Growth)
    }

    private fun fill() {
        val scrollY = pane.scrollY
        content.clear()
        content.defaults().growX()
        when (tab) {
            CityInfoTab.Growth -> fillGrowth()
            CityInfoTab.Citizens -> fillCitizens()
            CityInfoTab.Buildings -> fillBuildings()
            CityInfoTab.Religion -> content.add(CityReligionInfoTable(cityView, showMajority = true)).pad(style.gap).row()
        }
        content.invalidateHierarchy()
        pane.validate()
        pane.scrollY = scrollY
        pane.updateVisualScroll()
    }

    //region Growth
    private fun fillGrowth() {
        addProgress("StatIcons/Food", cityView.getGrowthText(),
            cityView.getFoodStored(), cityView.getFoodToNextPopulation(), Color(0.45f, 0.75f, 0.3f, 1f))
        addProgress("StatIcons/Culture", cityView.getExpansionText(),
            cityView.getCultureStored(), cityView.getCultureToNextTile(), Color(0.65f, 0.45f, 0.85f, 1f),
            isActive = cityView.getTurnsToNextTile() != null)

        if (cityView.isInResistance())
            addLine(ImageGetter.getImage("StatIcons/Resistance"),
                "In resistance for another [${cityView.getFlag(CityFlags.Resistance)}] turns", style.bad)
        if (cityView.isWeLoveTheKingDayActive())
            addLine(ImageGetter.getImage("OtherIcons/WLTKD"),
                "We Love The King Day for another [${cityView.getFlag(CityFlags.WeLoveTheKing)}] turns", style.good, ::openKingDayHelp)
        else if (cityView.demandedResource.isNotEmpty())
            addLine(ImageGetter.getResourcePortrait(cityView.demandedResource, style.inline),
                "Demanding [${cityView.demandedResource}]".tr(hideIcons = true), action = ::openKingDayHelp)

        for ((resource, amount) in getCityWideResources())
            addLine(ImageGetter.getResourcePortrait(resource.name, style.inline), "${resource.name.tr(hideIcons = true)}: ${amount.tr()}") {
                cityScreen.openCivilopedia(resource.makeLink())
            }

        addActions()

        val units = if (cityScreen.isSpying) emptyList() else cityView.centerTile().getVisibleUnits()
        if (units.isNotEmpty()) {
            content.add(style.sectionHeader("Units")).padTop(style.gap).row()
            for (unit in units) {
                val row = Table()
                row.add(UnitIconGroup(unit, style.inline + 6f)).size(style.inline + 10f).pad(6f, 12f, 6f, 12f)
                row.add(style.ellipsis(unit.getBaseUnit().name)).minWidth(0f).growX().left()
                content.add(row).row()
            }
        }
    }

    private fun addActions() {
        if (!hasActions) return
        for (row in getCityActions(cityScreen).chunked(3)) {
            val table = Table()
            for (action in row) {
                val button = style.textButton(action.text, styleName = action.styleName)
                if (button.prefWidth > contentWidth / row.size - 8f) button.label.setFontScale(button.label.fontScaleX * (contentWidth / row.size - 8f) / button.prefWidth)
                button.onClick { action.run() }
                table.add(button).width(contentWidth / row.size - 6f).height(style.touch - 6f).pad(3f)
            }
            content.add(table).padTop(4f).row()
        }
    }

    private fun openKingDayHelp() = cityScreen.openCivilopedia("Tutorial/We Love The King Day")

    private fun getCityWideResources(): List<Pair<TileResource, Int>> {
        val counter = Counter<TileResource>()
        val state = cityView.getState()
        for (supply in cityView.getCityResourcesAvailableToCity()) counter.add(supply.resource, supply.amount)
        for ((name, amount) in cityView.getResourceStockpiles())
            cityView.getRuleset().tileResources[name]?.let { counter.add(it, amount) }
        return counter.filter { (resource, _) ->
            resource.isCityWide && resource.getMatchingUniques(UniqueType.NotShownOnWorldScreen, state).none()
        }.map { it.key to it.value }
    }

    /** @param text Already translated */
    private fun addProgress(icon: String, text: String, stored: Int, needed: Int, color: Color, isActive: Boolean = true) {
        val row = Table()
        row.add(ImageGetter.getImage(icon)).size(style.inline + 4f).pad(4f, 8f, 4f, 10f)
        val width = contentWidth - style.inline - 34f
        val texts = Table()
        texts.add(style.wrapped(text)).width(width).left().row()
        val line = Table()
        val numbers = style.text("${stored.tr()}/${needed.tr()}", style.small, style.muted)
        val barWidth = (width - numbers.prefWidth - 10f).coerceAtLeast(20f)
        if (isActive) line.add(style.bar(barWidth, 12f, stored / needed.coerceAtLeast(1).toFloat(), color)).size(barWidth, 12f).padRight(8f)
        if (isActive) line.add(numbers)
        texts.add(line).left()
        row.add(texts).expandX().left()
        content.add(row).padTop(6f).padBottom(6f).row()
    }

    private fun addLine(icon: Actor, text: String, color: Color = Color.WHITE, action: (() -> Unit)? = null) {
        val row = Table()
        row.add(icon).size(style.inline).pad(4f, 10f, 4f, 12f)
        row.add(style.wrapped(text, color = color)).growX().left().padRight(6f)
        if (action != null) {
            row.touchable = Touchable.enabled
            row.onClick(action = action)
        }
        content.add(row).minHeight(if (action != null) style.touch else 0f).row()
    }
    //endregion

    //region Citizens
    private fun fillCitizens() {
        val canChange = cityScreen.canCityBeChanged()
        val free = cityView.getFreePopulation()
        val unassigned = "{Unassigned population}: ".tr() + free.tr() + "/" + cityView.getPopulationCount().tr()
        content.add(style.wrapped(unassigned, color = if (free > 0) style.accent else Color.WHITE)).pad(6f, 10f, 2f, 10f).row()
        if (canChange)
            content.add(style.wrapped("Tap a tile to assign or free it. Double tap to lock it.", style.small, style.muted))
                .pad(0f, 10f, 6f, 10f).row()

        content.add(style.sectionHeader("Citizen Focus")).row()
        fun isShown(focus: CityFocus) = focus.tableEnabled && (focus != CityFocus.FaithFocus || cityView.isReligionEnabled())
        val (plain, byStat) = CityFocus.entries.filter(::isShown).partition { it == CityFocus.NoFocus || it == CityFocus.Manual }
        for (row in listOf(plain) + byStat.chunked(4)) {
            val table = Table()
            for (focus in row) {
                val isSelected = focus == cityView.getCityFocus()
                val button = style.tab(getFocusFace(focus), isSelected)
                if (canChange) button.onActivation(
                    // The yields bar has the keys, except for switching to what is already active
                    binding = if (isSelected) focus.binding else KeyboardBinding.None
                ) {
                    cityView.trySetCityFocus(focus)
                    cityScreen.updateAsync()
                }
                table.add(button).width(contentWidth / row.size.coerceAtLeast(2).let { if (row === plain) it else 4 }).height(style.touch - 4f)
            }
            content.add(table).left().row()
        }

        if (canChange) {
            val table = Table()
            fun addButton(text: String, isOn: Boolean, binding: KeyboardBinding, action: () -> Unit) {
                val label = style.text(text, style.small)
                val button = style.tab(label, isOn)
                button.onActivation(binding = binding) { action(); cityScreen.updateAsync() }
                table.add(button).width(contentWidth / 2).height(style.touch - 4f)
            }
            addButton("Avoid Growth", cityView.avoidGrowth, KeyboardBinding.AvoidGrowth) { cityView.tryToggleAvoidGrowth() }
            addButton("Reset Citizens", false, KeyboardBinding.ResetCitizens) { cityView.tryReassignPopulation(resetLocked = true) }
            content.add(table).padTop(4f).row()
        }

        addSpecialists()
        addGreatPeople()
    }

    /** The labels of most focuses consist of small stat symbols, show those as icons */
    private fun getFocusFace(focus: CityFocus): Actor {
        val stats = Stat.entries.filter { it.character in focus.label }
        if (stats.isEmpty()) return style.text(focus.label)
        return Table().apply { for (stat in stats) add(ImageGetter.getStatIcon(stat.name)).size(style.inline + 4f).pad(2f) }
    }

    private fun addSpecialists() {
        val ruleset = cityView.getRuleset()
        val slots = cityView.getMaxSpecialists().asSequence().sortedBy { it.key }.filter { it.key in ruleset.specialists }.toList()
        if (slots.isEmpty()) return
        content.add(style.sectionHeader("Specialists")).padTop(style.gap).row()
        if (cityScreen.canCityBeChanged()) {
            val isManual = cityView.manualSpecialists
            val table = Table()
            for (manual in listOf(false, true)) {
                val label = style.text(if (manual) "Manual Specialists" else "Auto Specialists", style.small)
                if (label.prefWidth > contentWidth / 2 - 10f) label.setFontScale(label.fontScaleX * (contentWidth / 2 - 10f) / label.prefWidth)
                val button = style.tab(label, manual == isManual)
                button.onClick {
                    if (manual) cityView.tryEnableManualSpecialists() else cityView.tryDisableManualSpecialists()
                    cityScreen.updateAsync()
                }
                table.add(button).width(contentWidth / 2).height(style.touch - 4f)
            }
            content.add(table).row()
        }
        for ((name, max) in slots) content.add(getSpecialistRow(name, max)).row()
    }

    private fun getSpecialistRow(name: String, max: Int): Table {
        val assigned = cityView.getNewSpecialists()[name]
        val specialist = cityView.getRuleset().specialists[name]!!
        val row = Table()
        fun addButton(sign: String, rejection: String?, action: () -> Unit) {
            if (!cityScreen.canCityBeChanged()) return
            val button: Button = style.iconButton(style.text(sign, 38, ThemeStyles.headingColor).apply { setAlignment(Align.center) })
            if (rejection == null) button.onClick { action(); cityScreen.updateAsync() }
            else button.dimWithReason(rejection, 0.35f)
            row.add(button).size(style.touch - 6f).pad(3f)
        }
        addButton("-", if (assigned > 0) null else "Nobody works as [$name] here.") { cityView.tryUnassignSpecialist(name) }
        val middle = Table()
        middle.add(style.ellipsis(name, style.small)).minWidth(0f).row()
        val icons = Table()
        for (i in 1..max) {
            icons.add(ImageGetter.getSpecialistIcon(if (i <= assigned) specialist.colorObject else Color.GRAY)).size(style.inline)
            if (i % 6 == 0) icons.row()
        }
        middle.add(icons).row()
        middle.add(style.statChanges(cityView.getStatsOfSpecialist(name), style.small - 2)).minWidth(0f)
        row.add(middle).growX().minWidth(0f)
        addButton("+", when {
            assigned >= max -> "There is no more room for a [$name]."
            cityView.getFreePopulation() <= 0 -> "All citizens are busy. Tap a tile they work on to free one."
            else -> null
        }) { cityView.tryAssignSpecialist(name) }
        return row
    }

    private fun addGreatPeople() {
        val breakdown = cityView.getGreatPersonPointsBreakdown()
        if (breakdown.allNames.isEmpty()) return
        val points = breakdown.sum()
        content.add(style.sectionHeader("Great People")).padTop(style.gap).row()
        for (name in breakdown.allNames) {
            if (name !in cityView.getRuleset().units) continue
            val current = cityView.viewingCiv().getGreatPersonPoints(name)
            val needed = cityView.viewingCiv().getPointsRequiredForGreatPerson(name)
            val row = Table()
            row.touchable = Touchable.enabled
            row.add(ImageGetter.getConstructionPortrait(name, style.icon)).size(style.icon).pad(6f, 8f, 6f, 10f)
            val texts = Table()
            val title = Table()
            title.add(style.ellipsis(name, style.small + 1)).minWidth(0f)
            title.add(style.text("+" + points[name].tr(), style.small + 1, style.good)).padLeft(8f)
            title.add().growX()
            texts.add(title).growX().row()
            val barWidth = contentWidth - style.icon - 34f
            texts.add(style.bar(barWidth, 10f, current / needed.coerceAtLeast(1).toFloat(), style.accent)).size(barWidth, 10f).left().padTop(4f).padBottom(2f).row()
            texts.add(style.text("${current.tr()}/${needed.tr()}", style.small - 2, style.muted)).left()
            row.add(texts).growX().minWidth(0f)
            row.onClick { GreatPersonPointsBreakdownPopup(cityScreen, breakdown, name) }
            content.add(row).row()
        }
    }
    //endregion

    //region Buildings
    /** That a building can be found on the picture of the city. Appears as soon as that is there. */
    private inner class PictureMark(private val building: String) : Container<Image>(ImageGetter.getImage("OtherIcons/Cities")) {
        init {
            size(style.inline)
            actor.color = ThemeStyles.headingColor
            touchable = Touchable.disabled
        }
        override fun draw(batch: Batch, parentAlpha: Float) {
            if (cityScreen.panels!!.isOnPicture(building)) super.draw(batch, parentAlpha)
        }
    }

    private fun fillBuildings() {
        if (cityScreen.panels?.hasPicture == true) {
            val legend = Table()
            legend.add(ImageGetter.getImage("OtherIcons/Cities").apply { color = ThemeStyles.headingColor }).size(style.inline).padRight(6f)
            legend.add(style.text("On the picture: tap to find it", style.small - 1, style.muted))
            content.add(legend).right().pad(4f, 8f, 4f, 10f).row()
        }
        for ((title, buildings) in BuiltBuildings.getSections(cityView.getBuiltBuildings())) {
            content.add(style.sectionHeader(title)).row()
            for (building in buildings) content.add(getBuildingRow(building)).minHeight(style.touch).padBottom(2f).row()
        }
    }

    private fun getBuildingRow(building: Building): Table {
        val row = Table()
        row.touchable = Touchable.enabled
        row.background = if (cityScreen.selectedConstruction == building) style.rowSelected() else style.row()
        row.add(ImageGetter.getConstructionPortrait(building.name, style.icon - 4f)).size(style.icon - 4f).pad(4f, 8f, 4f, 10f)
        val texts = Table()
        val name = if (cityScreen.hasFreeBuilding(building)) "{${building.name}} ({Free})" else building.name
        texts.add(style.ellipsis(name, style.small + 1)).minWidth(0f).growX().left().row()
        val line = Table()
        line.add(style.statChanges(cityView.getBuildingStats(building), style.small - 1)).left()
        val assigned = cityView.getNewSpecialists()
        for ((specialistName, amount) in building.newSpecialists()) {
            val specialist = cityView.getRuleset().specialists[specialistName] ?: continue
            for (i in 1..amount)
                line.add(ImageGetter.getSpecialistIcon(if (i <= assigned[specialistName]) specialist.colorObject else Color.GRAY)).size(style.small.toFloat())
        }
        texts.add(line).left()
        row.add(texts).growX().minWidth(0f)
        if (cityScreen.panels?.hasPicture == true) row.add(PictureMark(building.name)).pad(0f, 6f, 0f, 10f)
        row.onClick { cityScreen.panels!!.showConstruction(building) }
        return row
    }
    //endregion
}
