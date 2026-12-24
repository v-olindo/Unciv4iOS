package com.unciv.logic.civilization

import com.badlogic.gdx.Gdx
import com.unciv.UncivGame
import com.unciv.logic.civilization.managers.DueUnitOrder
import com.unciv.logic.files.UncivFiles
import com.unciv.models.metadata.GameSettings
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** On the playtest's save: after the fighting at New York the button went to another continent */
@RunWith(GdxTestRunner::class)
class DueUnitOrderTest {
    @Test
    fun fromTheFrontTheUnitsNearbyComeFirstSoldiersBeforeCivilians() {
        UncivGame.Current = UncivGame()
        UncivGame.Current.files = UncivFiles(Gdx.files)
        UncivGame.Current.settings = GameSettings()
        RulesetCache.loadRulesets(noMods = true)
        // Unit tests run in the asset folder
        val game = UncivFiles.gameInfoFromString(Gdx.files.local("../../docs/ios-port/screenshots/playtest15/T281wonder.save")
            .takeIf { it.exists() }?.readString()
            ?: Gdx.files.local("../../docs/ios-port/screenshots/playtest14/T281wonder.save").readString())
        val civ = game.getCurrentPlayerCivilization()
        val newYork = civ.cities.first { it.name == "New York" }.getCenterTile()

        val due = civ.units.getDueUnits().toList()
        val visited = HashSet<Int>()
        var from = newYork
        var current = DueUnitOrder.next(civ, from, visited)!!
        val shown = arrayListOf(current)
        repeat(due.size - 1) {
            from = current.currentTile
            current = DueUnitOrder.next(civ, from, visited, current)!!
            shown.add(current)
        }

        assertEquals("Each one once before any comes again", due.size, shown.toSet().size)
        for (unit in shown.take(5)) {
            assertTrue("${unit.name} is ${unit.currentTile.aerialDistanceTo(newYork)} from New York",
                unit.currentTile.aerialDistanceTo(newYork) <= 16)
            assertTrue("${unit.name} before the soldiers", !unit.isCivilian())
        }
    }
}
