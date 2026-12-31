package com.unciv.ui.screens.cityscreen.panels

import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.logic.city.CityFocus
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.screens.cityscreen.CityScreen
import kotlin.math.roundToInt

/** The city's yields per turn in large type. Tapping one makes citizens favour it, tapping it again stops that. */
class YieldsBar(private val cityScreen: CityScreen, private val style: PanelStyle) : Table() {

    /** @param columns How many yields to show in one row */
    fun update(width: Float, columns: Int) {
        clear()
        val cityView = cityScreen.cityView
        val stats = Stat.entries.filter { it != Stat.Faith || cityView.isReligionEnabled() }
        val columnsUsed = columns.coerceAtMost(stats.size)
        for ((index, stat) in stats.withIndex()) {
            val amount =
                if (stat == Stat.Happiness) cityView.getHappinessList().values.sum()
                else cityView.getCurrentCityStats()[stat]
            val content = Table()
            val rounded = amount.roundToInt()
            val icon = if (stat == Stat.Happiness && rounded < 0) "Malcontent" else stat.name
            content.add(ImageGetter.getStatIcon(icon)).size(style.inline + 2f).padRight(5f)
            content.add(style.text(rounded.tr(), style.value, if (rounded < 0) style.bad else Color.WHITE)).padTopDescent()
            // The top bar shows the empire's happiness, this is what the city adds to or takes from it
            if (stat == Stat.Happiness) content.add(style.text("City", style.small - 2, style.muted)).padLeft(4f)

            val focus = CityFocus.safeValueOf(stat)
            val isFocus = focus == cityView.getCityFocus() && focus != CityFocus.NoFocus
            val cell = if (isFocus) style.tab(content, true) else Table().apply { add(content) }
            // Happiness has no focus of its own to choose
            if (cityScreen.canCityBeChanged() && focus.tableEnabled && focus != CityFocus.NoFocus) {
                cell.touchable = Touchable.enabled
                val newFocus = if (isFocus) CityFocus.NoFocus else focus
                cell.onActivation(binding = newFocus.binding) {
                    cityView.trySetCityFocus(newFocus)
                    cityScreen.updateAsync()
                }
            }
            add(cell).width(width / columnsUsed).height(style.touch - if (style.isPhone) 0f else 4f)
            if ((index + 1) % columnsUsed == 0) row()
        }
    }
}
