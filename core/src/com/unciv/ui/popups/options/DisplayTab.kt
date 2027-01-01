package com.unciv.ui.popups.options

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.unciv.GUI
import com.unciv.UncivGame
import com.unciv.models.metadata.GameSettings
import com.unciv.models.metadata.GameSettings.ScreenSize
import com.unciv.models.skins.SkinCache
import com.unciv.models.tilesets.TileSetCache
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.brighten
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.UncivSlider
import com.unciv.ui.components.widgets.WrappableLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.screens.benchmark.FrameMeter
import com.unciv.ui.screens.worldscreen.NotificationsScroll
import com.unciv.ui.screens.worldscreen.moments.MomentSetting
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DView
import com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark.BenchmarkScreen
import com.unciv.utils.Display
import com.unciv.utils.NoveltyGuard
import com.unciv.utils.ScreenMode
import com.unciv.utils.ScreenOrientation

internal class DisplayTab(
    optionsPopup: OptionsPopup
): OptionsPopupTab(optionsPopup) {
    override fun lateInitialize() {
        defaults().pad(2.5f)

        // First on the tab: the choice that changes the most
        addHeader("3D map")

        addCheckbox("3D map", settings::map3d) { reloadWorldAndOptions() }
        if (settings.map3d && Map3DView.isGivenUp) {
            addRowLabel("3D is off for now, as something went wrong")
            val button = "Try 3D again".toTextButton()
            button.onClick {
                button.disable()
                Map3DView.tryAgain()
                reloadWorldAndOptions()
            }
            add(button).pad(10f).row()
        }
        addSelectBox("3D map quality", settings::map3dQuality, GameSettings.Map3DQuality.entries)
        addCheckbox("PBR materials (not in Economy)", settings::map3dMaterials)
        addCheckbox("Animate waves and trees on the 3D map", settings.map3dAmbientFps > 0) {
            settings.map3dAmbientFps = if (it) 10 else 0
        }
        if (Display.isLowPowerMode()) {
            val note = WrappableLabel("Low Power Mode is on: ambient animation paused", maxRowWidth, Color.ORANGE.brighten(0.7f), 14)
            note.wrap = true
            add(note).colspan(2).padTop(6f).row()
        }
        addBenchmarkButton()

        addHeader("Screen")

        addScreenSizeSelectBox()
        addScreenOrientationSelectBox()
        if (Gdx.app.type == Application.ApplicationType.iOS) {
            addCheckbox("Extend to fullscreen", settings::iosUseDisplayCutout) {
                Display.setCutout(it)
                settings.save()
            }
            add("Maps, backgrounds, and controls extend to the screen edges.".tr()
                .let { WrappableLabel(it, maxRowWidth, fontSize = 14).apply { wrap = true } })
                .colspan(2).growX().row()
        }
        addScreenModeSelectBox()


        if (Gdx.app.type == Application.ApplicationType.Desktop && !GUI.isTouchPlatform) {
            addCheckbox("Map mouse auto-scroll", settings::mapAutoScroll, updateWorld = true) {
                if (GUI.isWorldLoaded())
                    GUI.getMap().isAutoScrollEnabled = it
            }
            addScrollSpeedSlider()
        }

        addHeader("Graphics")

        addTileSetSelectBox()
        addUnitSetSelectBox()
        addSkinSelectBox()

        addHeader("UI")

        addNotificationScrollSelect()
        if (GUI.isTouchPlatform) {
            addCheckbox("Compact selection panel", settings::compactSelectionPanel) { reloadWorldAndOptions() }
            addCheckbox("Icon-only shortcut buttons", settings::compactShortcutButtons) { reloadWorldAndOptions() }
            addCheckbox("Small turn button", settings::compactTurnButton) { reloadWorldAndOptions() }
            if (settings.compactShortcutButtons)
                addCheckbox("Lenses button in the top row", settings::lensesInTopRow) { reloadWorldAndOptions() }
        }
        if (GUI.isTouchPlatform && Display.isPhoneSized()) {
            addCheckbox("Floating top bar", settings::floatingTopBar) { reloadWorldAndOptions() }
            addCheckbox("Tutorial tasks as a brief message", settings::tutorialTasksAsToast) { reloadWorldAndOptions() }
        }
        addCheckbox("Show minimap", settings::showMinimap, updateWorld = true)
        if (GUI.isTouchPlatform && Display.isPhoneSized())
            addCheckbox("Minimap opens from a button", settings::minimapBehindButton) { reloadWorldAndOptions() }
        addCheckbox("Show tutorials", settings.showTutorials, updateWorld = true, newRow = false) { settings.showTutorials = it }
        addResetTutorials()
        addCheckbox("Show long-press indicators", settings.showLongPressIndicators.toBoolean()) {
            settings.showLongPressIndicators = GameSettings.LongPressIndicatorSetting.of(it)
        }
        addCheckbox("Show zoom buttons in world screen", settings::showZoomButtons, true)
        addSelectBox("Reward moments", settings::rewardMoments, MomentSetting.entries)
        addCheckbox("Classic tech and policy screens", settings::classicPickerScreens)
        addCheckbox("Never close popups by clicking outside", settings::forbidPopupClickBehindToClose)
        addCheckbox("Use circles to indicate movable tiles", settings::useCirclesToIndicateMovableTiles, updateWorld = true)
        addCheckbox("Classic icons", settings::classicStatIcons) {
            ImageGetter.reloadImages()
            reloadWorldAndOptions()
        }
        if (GUI.isTouchPlatform) addCheckbox("City fills its screen", settings::cityFillsScreen)
        addCheckbox("Classic city screen", settings::useClassicCityScreen)
        addCheckbox("Classic diplomacy screen", settings::useClassicDiplomacyScreen)
        addCheckbox("Animated leader portraits", settings::animatedLeaderPortraits)
        addPediaUnitArtSizeSlider()

        addHeader("Visual Hints")

        addCheckbox("Show unit movement arrows", settings::showUnitMovements, updateWorld = true)
        addCheckbox("Show suggested city locations for units that can found cities", settings::showSettlersSuggestedCityLocations, updateWorld = true)
        addCheckbox("Show tile yields", settings::showTileYields, updateWorld = true)
        addCheckbox("Show worked tiles", settings::showWorkedTiles, updateWorld = true)
        addCheckbox("Show resources and improvements", settings::showResourcesAndImprovements, updateWorld = true)
        addCheckbox("Show pixel improvements", settings::showPixelImprovements, updateWorld = true)

        addUnitIconAlphaSlider()

        addHeader("Performance")

        addCheckbox("Show frame rate", settings::showFrameRate) { FrameMeter.switch(it) }

        addNoveltySwitch()

        addCheckbox("Continuous rendering", settings::continuousRendering) {
            Gdx.graphics.isContinuousRendering = it
        }

        val continuousRenderingDescription = "When disabled, saves battery life but certain animations will be suspended"
        val continuousRenderingLabel = WrappableLabel(
            continuousRenderingDescription,
            maxRowWidth, Color.ORANGE.brighten(0.7f), 14
        )
        continuousRenderingLabel.wrap = true
        add(continuousRenderingLabel).colspan(2).padTop(10f).row()

        addCheckbox("Disable newer rendering", settings::disableNewerRendering)

        val disableNewerRenderingDescription = "On some devices the older rendering method is faster"
        val disableNewerRenderingLabel = WrappableLabel(
            disableNewerRenderingDescription,
            maxRowWidth, Color.ORANGE.brighten(0.7f), 14
        )
        disableNewerRenderingLabel.wrap = true
        add(disableNewerRenderingLabel).colspan(2).padTop(10f).row()

        addHeader("Experimental")

        addCheckbox("Animate Unit movement button", settings::unitMovementButtonAnimation)
        addCheckbox("Animate Unit actions menu", settings::unitActionsTableAnimation)

        super.lateInitialize()
    }

    private fun addBenchmarkButton() {
        addRowLabel("How fast the 3D map runs here, takes about three minutes")
        val button = "Run benchmark".toTextButton()
        button.onClick {
            button.disable()
            BenchmarkScreen.start(UncivGame.Current)
        }
        add(button).pad(10f).row()
    }

    private fun addScrollSpeedSlider() {
        addSlider("Map panning speed", settings::mapPanningSpeed, 0.2f, 25f, 0.2f) {
            settings.save()
            if (GUI.isWorldLoaded())
                GUI.getMap().mapPanningSpeed = settings.mapPanningSpeed
        }
    }

    private fun addUnitIconAlphaSlider() {
        addSlider("Unit icon opacity", settings::unitIconOpacity, 0f, 1f, 0.1f, UncivSlider::formatPercent) {
            GUI.setUpdateWorldOnNextRender()
        }
    }

    private fun addPediaUnitArtSizeSlider() {
        addSlider("Size of Unitset art in Civilopedia", settings::pediaUnitArtSize, 0f, 360f) {
            GUI.setUpdateWorldOnNextRender() // TODO: I doubt that helps, the setting has only influence on CivilopediaScreen
        }.actor.apply {
            setSnapToValues(threshold = 60f, 0f, 32f, 48f, 64f, 96f, 120f, 180f, 240f, 360f)
        }
    }

    private fun addScreenModeSelectBox() {
        val modes = Display.getScreenModes()
        if (modes.isEmpty()) return
        val proxy = object {
            var value: ScreenMode
                get() = modes[settings.screenMode] ?: modes.values.first()
                set(value) { settings.screenMode = value.getId() }
        }
        addSelectBox("Screen Mode", proxy::value, modes.values) { mode, _ ->
            settings.refreshWindowSize()
            Display.setScreenMode(mode.getId(), settings)
        }
    }

    private fun addScreenSizeSelectBox() {
        addSelectBox("UI Scale", settings::screenSize, ScreenSize.entries) { _, _ ->
            reloadWorldAndOptions()
        }
    }

    private fun addScreenOrientationSelectBox() {
        if (!Display.hasOrientation()) return
        addSelectBox("Screen orientation", settings::displayOrientation, ScreenOrientation.entries) { orientation, _ ->
            Display.setOrientation(orientation)
            if (Gdx.app.type == Application.ApplicationType.iOS) settings.save()
            else reloadWorldAndOptions()
        }
    }

    private fun addTileSetSelectBox() {
        val unitSets = ImageGetter.getAvailableUnitsets()
        addSelectBox("Tileset", settings::tileSet, ImageGetter.getAvailableTilesets().asIterable()) { newValue, oldValue ->
            // Switch unitSet together with tileSet as long as one with the same name exists and both are selected
            if (oldValue == settings.unitSet && unitSets.contains(newValue)) {
                settings.unitSet = newValue
            }
            // ImageGetter ruleset should be correct no matter what screen we're on
            TileSetCache.assembleTileSetConfigs(ImageGetter.ruleset.mods)
            reloadWorldAndOptions()
        }
    }

    private fun addUnitSetSelectBox() {
        val nullValue = "None".tr()
        val choices = sequenceOf(nullValue) + ImageGetter.getAvailableUnitsets()
        addSelectBox("Unitset", settings::unitSet, choices.asIterable()) { value, _ ->
            if (value == nullValue) settings.unitSet = null
            // ImageGetter ruleset should be correct no matter what screen we're on
            TileSetCache.assembleTileSetConfigs(ImageGetter.ruleset.mods)
            reloadWorldAndOptions()
        }
    }

    private fun addSkinSelectBox() {
        addSelectBox("UI Skin", settings::skin, ImageGetter.getAvailableSkins().asIterable()) { _, _ ->
            // ImageGetter ruleset should be correct no matter what screen we're on
            SkinCache.assembleSkinConfigs(ImageGetter.ruleset.mods)
            reloadWorldAndOptions()
        }
    }

    /** Only there after the game has ended with something new that is meant to make it faster */
    private fun addNoveltySwitch() {
        val guard = NoveltyGuard.current ?: return
        if (guard.allOff().isEmpty()) return
        val label = WrappableLabel("Something that makes drawing faster is off, because the game once closed by itself with it.", maxRowWidth, Color.ORANGE.brighten(0.7f), 14)
        label.wrap = true
        add(label).colspan(2).padTop(10f).row()
        val button = "Try faster drawing again".toTextButton()
        button.onClick {
            guard.tryAgain()
            button.setText("You need to restart the game for this change to take effect.".tr())
            button.clearListeners()
        }
        add(button).colspan(2).center().row()
    }

    private fun addResetTutorials() {
        val resetTutorialsButton = "Reset tutorials".toTextButton()
        resetTutorialsButton.onClick {
            ConfirmPopup(
                stage,
                "Do you want to reset completed tutorials?",
                "Reset"
            ) {
                settings.tutorialsShown.clear()
                settings.tutorialTasksCompleted.clear()
                settings.tutorialTasksAnnounced.clear()
                resetTutorialsButton.setText("Done!".tr())
                resetTutorialsButton.clearListeners()
            }.open(true)
        }
        add(resetTutorialsButton).center().row()
    }

    private fun addNotificationScrollSelect() {
        addEnumAsStringSelectBox("Notifications on world screen", settings::notificationScroll, NotificationsScroll.UserSetting.entries) {
            GUI.setUpdateWorldOnNextRender()
        }
    }
}
