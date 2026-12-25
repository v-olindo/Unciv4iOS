package com.unciv.ui.screens.mainmenuscreen

import com.badlogic.gdx.utils.Scaling
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Button.ButtonStyle
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Stack
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.ui.screens.newgamescreen.QuickSetupScreen
import com.unciv.Constants
import com.unciv.GUI
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.logic.GameStarter
import com.unciv.logic.HolidayDates
import com.unciv.logic.UncivShowableException
import com.unciv.logic.map.MapParameters
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.MapType
import com.unciv.logic.map.mapgenerator.MapGenerator
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.ruleset.Ruleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.models.tilesets.TileSetCache
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.UncivTooltip.Companion.addTooltip
import com.unciv.ui.components.extensions.center
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.surroundWithThinCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyShortcutDispatcherVeto
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onLongPress
import com.unciv.ui.components.tilegroups.TileGroupMap
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.popups.closeAllPopups
import com.unciv.ui.popups.hasOpenPopups
import com.unciv.ui.popups.options.AboutTab
import com.unciv.ui.popups.popups
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.ui.screens.mainmenuscreen.EasterEggRulesets.modifyForEasterEgg
import com.unciv.ui.screens.mapeditorscreen.EditorMapHolder
import com.unciv.ui.screens.mapeditorscreen.MapEditorScreen
import com.unciv.ui.screens.modmanager.ModManagementScreen
import com.unciv.ui.screens.multiplayerscreens.MultiplayerScreen
import com.unciv.ui.screens.savescreens.LoadGameScreen
import com.unciv.ui.screens.savescreens.QuickSave
import com.unciv.ui.screens.worldscreen.BackgroundActor
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.mainmenu.WorldScreenMenuPopup
import com.unciv.ui.theme.PaperVeil
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.ThemeTextures
import com.unciv.utils.Concurrency
import com.unciv.utils.ONLINE_MULTIPLAYER_UNAVAILABLE
import com.unciv.utils.launchOnGLThread
import kotlinx.coroutines.Job
import yairm210.purity.annotations.Pure
import kotlin.math.ceil


class MainMenuScreen: BaseScreen(), RecreateOnResize {
    private val backgroundStack = Stack()
    /** Portrait: title above, menu below. Otherwise both on the left, with the map to their right. */
    private val isStacked = isNarrowerThan4to3()
    private val chart = MenuChart()

    /** With the 3D map on, a picture of it takes the place of the chart and its 2D map. It never moves: that costs nothing. */
    private val still: Texture? = loadStill()
    private val usesChart = still == null && PaperVeil.isAvailable()

    private val backgroundMapRuleset: Ruleset
    private var easterEggRuleset: Ruleset? = null  // Cache it so the next 'egg' can be found in Civilopedia

    private var backgroundMapGenerationJob: Job? = null
    private var backgroundMapExists = false

    companion object {
        const val mapFadeTime = 1.3f
        const val mapFirstFadeTime = 0.3f
        const val mapReplaceDelay = 20f
        /** Inner size of the Civilopedia+Discord+Github buttons (effective size adds 2f for the thin circle) */
        const val buttonsSize = 54f
        /** Distance of the Civilopedia and Discord+Github buttons from the stage edges */
        const val buttonsPosFromEdge = 16f
        const val stackedButtonsBottom = 44f
        /** 44pt on an iPhone in landscape */
        private const val menuButtonHeight = 72f
        private const val menuButtonMinWidth = 226f
        private const val menuButtonPad = 5f
        private const val menuIconSize = 32f
        private const val screenPad = 16f
        private const val titleMaxWidth = 480f
        /** The image is squeezed to a power of two */
        private const val titleAspect = 0.33f
        /** Of the background map, when it is part of the chart */
        private const val mapZoom = 0.7f
    }

    /** Create one **Main Menu Button** including onClick/key binding
     *  @param text      The text to display on the button
     *  @param icon      The path of the icon to display on the button
     *  @param binding   keyboard binding
     *  @param isPrimary The one action to stand out
     *  @param function  Action to invoke when the button is activated
     */
    private fun getMenuButton(
        text: String,
        icon: String,
        binding: KeyboardBinding = KeyboardBinding.None,
        isPrimary: Boolean = false,
        function: () -> Unit
    ): Button {
        val path = "MainMenuScreen/MenuButton" + if (isPrimary) "Primary" else ""
        val button = Button(ButtonStyle().apply {
            up = skinStrings.getUiBackground(path, skinStrings.roundedEdgeRectangleShape, skinStrings.skinConfig.baseColor)
        })
        ThemeStyles.setBackground(button, path)
        button.pad(0f, 16f, 0f, 14f)

        val color = skinStrings.getUIFontColor(path) ?: ThemeStyles.headingColor
        button.add(ImageGetter.getImage(icon, color)).size(menuIconSize).padRight(12f)
        val label = text.toLabel(color, Constants.headingFontSize)
        button.add(label).expandX().left().padTopDescent()

        button.onActivation(binding = binding) {
            stopBackgroundMapGeneration()
            function()
        }
        return button
    }

    init {
        SoundPlayer.initializeForMainMenu()

        val background = skinStrings.getUiBackground("MainMenuScreen/Background", tintColor = clearColor)
        backgroundStack.add(BackgroundActor(background, Align.center))
        if (still != null) backgroundStack.add(Image(still).apply { setScaling(Scaling.fill) }) // fills, cut off where the shape differs
        stage.addActor(backgroundStack)
        backgroundStack.setFillParent(false)
        updateBackgroundBounds()
        if (usesChart) stage.addActor(chart)

        // If we were in a mod, some of the resource images for the background map we're creating
        // will not exist unless we reset the ruleset and images
        val baseRuleset = RulesetCache.getVanillaRuleset()
        ImageGetter.setNewRuleset(baseRuleset)

        if (game.settings.enableEasterEggs) {
            val holiday = HolidayDates.getHolidayByDate()
            if (holiday != null)
                EasterEggFloatingArt(stage, holiday.name)
            val easterEggMod = EasterEggRulesets.getTodayEasterEggRuleset()
            if (easterEggMod != null)
                easterEggRuleset = RulesetCache.getComplexRuleset(baseRuleset, listOf(easterEggMod))
        }
        backgroundMapRuleset = easterEggRuleset ?: baseRuleset

        val buttons = ArrayList<Button>()

        val canResume = game.files.autosaves.autosaveExists()
        if (canResume) {
            buttons += getMenuButton("Resume","OtherIcons/Resume", KeyboardBinding.Resume, isPrimary = true)
                { resumeGame() }
        }

        buttons += getMenuButton("Quickstart", "OtherIcons/Quickstart", KeyboardBinding.Quickstart, isPrimary = !canResume)
            { quickstartNewGame() }

        buttons += getMenuButton("Start new game", "OtherIcons/New", KeyboardBinding.StartNewGame) {
            game.pushScreen{ QuickSetupScreen.newGameScreen() }
        }

        buttons += getMenuButton("Load game", "OtherIcons/Load", KeyboardBinding.MainMenuLoad) {
            game.pushScreen{ LoadGameScreen() }
        }

        buttons += getMenuButton("Multiplayer", "OtherIcons/Multiplayer", KeyboardBinding.Multiplayer) {
            if (game.platformCapabilities.onlineMultiplayer) {
                game.pushScreen { MultiplayerScreen() }
            } else {
                Popup(stage).apply {
                    addGoodSizedLabel(ONLINE_MULTIPLAYER_UNAVAILABLE).row()
                    addCloseButton()
                    open()
                }
            }
        }

        buttons += getMenuButton("Map editor", "OtherIcons/MapEditor", KeyboardBinding.MapEditor) {
            game.pushScreen{ MapEditorScreen() }
        }

        if (game.platformCapabilities.onlineModManagement) {
            buttons += getMenuButton("Mods", "OtherIcons/Mods", KeyboardBinding.ModManager) {
                game.pushScreen{ ModManagementScreen() }
            }
        }

        val optionsTable = getMenuButton("Options", "OtherIcons/Options", KeyboardBinding.MainMenuOptions)
            { openMenuOptions() }
        optionsTable.onLongPress { openMenuOptions(withDebug = true) }
        buttons += optionsTable

        val menu = Table().apply { defaults().pad(menuButtonPad).height(menuButtonHeight).minWidth(menuButtonMinWidth).uniformX().fillX() }
        // Down the first column, then the second
        val rows = (buttons.size + 1) / 2
        for (row in 0 until rows) {
            menu.add(buttons[row])
            buttons.getOrNull(row + rows)?.let { menu.add(it) }
            menu.row()
        }
        menu.pack()

        val title = getTitle(menu.width.coerceAtMost(titleMaxWidth))
        val menuPane = AutoScrollPane(menu)
        menuPane.setOverscroll(false, false)
        // Upright the version line lies below the round buttons, which stand clear of it
        val buttonsBottom = if (isStacked) stackedButtonsBottom else buttonsPosFromEdge
        val menuHeight = menu.height.coerceAtMost(stage.height - title.height - 2 * screenPad - buttonsBottom - buttonsSize)
        menuPane.setSize(menu.width, menuHeight)
        if (isStacked) {
            title.setPosition(stage.width / 2, stage.height - screenPad, Align.top)
            menuPane.setPosition(stage.width / 2, buttonsBottom + buttonsSize + screenPad, Align.bottom)
            chart.placeMap(stage.width / 2, (title.y + menuPane.top) / 2, stage.width * 0.88f, (title.y - menuPane.top) * 0.86f)
            chart.compassX = stage.width - 120f
            chart.compassY = menuPane.top + 70f
        } else {
            // Centered as one block in the height above the version line
            val blockHeight = title.height + menuHeight + 12f
            val top = (stage.height + buttonsPosFromEdge + buttonsSize + blockHeight) / 2
            title.setPosition(screenPad + menu.width / 2, top, Align.top)
            menuPane.setPosition(screenPad, top - blockHeight)
            val left = menuPane.right
            chart.placeMap(left + (stage.width - left) * 0.52f, stage.height * 0.57f, (stage.width - left) * 0.80f, stage.height * 0.76f)
            chart.compassX = stage.width - 120f
            chart.compassY = 105f
        }
        if (still != null) addShade(menuPane.right)
        stage.addActor(title)
        stage.addActor(menuPane)

        // This is an extreme safeguard - should an invalid settings.tileSet ever make it past the
        // guard in UncivGame.create, simply omit the background so the user can at least get to options
        // (let him crash when loading a game but avoid locking him out entirely)
        if (game.settings.tileSet in TileSetCache)
            startBackgroundMapGeneration()

        globalShortcuts.add(KeyboardBinding.QuitMainMenu) {
            if (hasOpenPopups()) {
                closeAllPopups()
                return@add
            }
            game.popScreen()
        }

        val civilopediaButton = "?".toLabel(fontSize = 48)
            .apply { setAlignment(Align.center) }
            .surroundWithCircle(buttonsSize, color = skinStrings.skinConfig.baseColor)
            .apply { actor.y -= Fonts.getDescenderHeight(48) / 2 } // compensate font baseline
            .surroundWithThinCircle(ThemeStyles.lineColor(Color.WHITE))
        civilopediaButton.touchable = Touchable.enabled
        // Passing the binding directly to onActivation gives you a size 26 tooltip...
        civilopediaButton.onActivation { openCivilopedia() }
        civilopediaButton.keyShortcuts.add(KeyboardBinding.Civilopedia)
        civilopediaButton.addTooltip(KeyboardBinding.Civilopedia, 30f)

        val rightSideButtons = Table().apply { defaults().space(10f) }
        rightSideButtons.add(civilopediaButton)
        val discordButton = ImageGetter.getImage("OtherIcons/Discord")
            .surroundWithCircle(buttonsSize, color = skinStrings.skinConfig.baseColor)
            .surroundWithThinCircle(ThemeStyles.lineColor(Color.WHITE))
            .onActivation { Gdx.net.openURI("https://discord.gg/GGGAn4SGT") }
        rightSideButtons.add(discordButton)

        val githubButton = ImageGetter.getImage("OtherIcons/Github")
            .surroundWithCircle(buttonsSize, color = skinStrings.skinConfig.baseColor)
            .surroundWithThinCircle(ThemeStyles.lineColor(Color.WHITE))
            .onActivation { Gdx.net.openURI(Constants.uncivRepoURL) }
        rightSideButtons.add(githubButton)

        if (game.achievementsAvailable) {
            val gold = Color.valueOf("f3ca73")
            val achievementsButton = ImageGetter.getImage("OtherIcons/AchievementTrophy", gold)
                .surroundWithCircle(buttonsSize, color = Color.valueOf("112a40"))
                .surroundWithThinCircle(gold)
                .onActivation { game.showAchievements() }
            achievementsButton.name = "Achievements"
            achievementsButton.addTooltip("Achievements", 30f)
            rightSideButtons.add(achievementsButton)
        }

        rightSideButtons.pack()
        if (isStacked) rightSideButtons.setPosition(stage.width / 2, stackedButtonsBottom, Align.bottom)
        else rightSideButtons.setPosition(screenPad + menuButtonPad, buttonsPosFromEdge, Align.bottomLeft)
        stage.addActor(rightSideButtons)

        val displayVersion = game.displayBuildNumber
            ?.let { "{Version} ${UncivGame.VERSION.text} ($it)" }
            ?: "{Version} ${UncivGame.VERSION.text}"
        val versionColor = if (still != null) Color.WHITE else ThemeStyles.textColorOn("MainMenuScreen/Version")
        val versionLabel = displayVersion.toLabel(versionColor, 14)
        versionLabel.setAlignment(Align.center)
        val versionTable = Table()
        versionTable.background = skinStrings.getUiBackground("MainMenuScreen/Version",
            skinStrings.roundedEdgeRectangleShape, Color.DARK_GRAY.cpy().apply { a = 0.7f })
        versionTable.add(versionLabel)
        versionTable.pack()
        if (isStacked) versionTable.setPosition(stage.width / 2, 0f, Align.bottom)
        else versionTable.setPosition(rightSideButtons.right + 8f, buttonsPosFromEdge + buttonsSize / 2, Align.left)
        versionTable.touchable = Touchable.enabled
        versionTable.onClick {
            val popup = Popup(stage)
            popup.add(AboutTab.asTable()).row()
            popup.addCloseButton()
            popup.open()
        }
        stage.addActor(versionTable)
    }

    /** The game's name, inked on the paper. Skins without paper get it in white over the map. */
    private fun getTitle(width: Float): Actor {
        val texture = ThemeTextures.get("Theme/Title.png")
            ?: return "Unciv".toLabel(fontSize = 90)
        val ink = if (usesChart) ThemeStyles.textColorOn("MainMenuScreen/Version") else Color.WHITE
        return Image(texture).apply {
            color = ink
            setSize(width, width * titleAspect)
            touchable = Touchable.disabled
        }
    }

    private fun loadStill(): Texture? {
        if (!UncivGame.Current.settings.map3d) return null
        val file = Gdx.files.internal("ExtraImages/Menu3D-${if (isStacked) "portrait" else "landscape"}.jpg")
        if (!file.exists()) return null
        return Texture(file).apply { setFilter(Texture.TextureFilter.Linear, Texture.TextureFilter.Linear) }
    }

    /** Darkens the picture where the title and the buttons are, so that they stand out from it */
    private fun addShade(menuRight: Float) {
        val bounds = (stage.viewport as com.unciv.ui.screens.basescreen.SafeAreaViewport).drawingBounds
        val dark = Color(0.02f, 0.06f, 0.09f, 0.45f)
        fun shade(x: Float, width: Float, left: Color, right: Color) =
            stage.addActor(Shade(left, right).apply { setBounds(x, bounds.y, width, bounds.height) })
        if (isStacked) shade(bounds.x, bounds.width, dark, dark)
        else {
            // Solid behind the menu, gone a little further on
            shade(bounds.x, menuRight - bounds.x, dark, dark)
            shade(menuRight, 160f, dark, Color(dark.r, dark.g, dark.b, 0f))
        }
    }

    private fun openMenuOptions(withDebug: Boolean = false) {
        val was3d = game.settings.map3d
        openOptionsPopup(withDebug = withDebug) {
            // The other background
            if (game.settings.map3d != was3d) game.replaceCurrentScreen { MainMenuScreen() }
        }
    }

    /** A rectangle that runs from one color on its left to another on its right */
    private class Shade(private val left: Color, private val right: Color) : Actor() {
        private val region = ImageGetter.getDrawable(null).region
        private val vertices = FloatArray(20)

        init {
            touchable = Touchable.disabled
        }

        override fun draw(batch: Batch, parentAlpha: Float) {
            var i = 0
            fun corner(x: Float, y: Float, color: Color) {
                vertices[i++] = x
                vertices[i++] = y
                vertices[i++] = Color.toFloatBits(color.r, color.g, color.b, color.a * parentAlpha)
                vertices[i++] = region.u
                vertices[i++] = region.v
            }
            corner(x, y, left)
            corner(x, y + height, left)
            corner(x + width, y + height, right)
            corner(x + width, y, right)
            batch.draw(region.texture, vertices, 0, vertices.size)
        }
    }

    private fun startBackgroundMapGeneration() {
        stopBackgroundMapGeneration()  // shouldn't be necessary as resize re-instantiates this class
        if (still != null) return
        backgroundMapGenerationJob = Concurrency.run("ShowMapBackground") {
            // MapSize.Small has easily enough tiles to fill the entire background - unless the user sized their window to some extreme aspect ratio
            val visibleWidth = if (usesChart) chart.mapBounds.width * 1.3f / mapZoom else stage.width
            val visibleHeight = if (usesChart) chart.mapBounds.height * 1.3f / mapZoom else stage.height
            val mapWidth = visibleWidth / TileGroupMap.groupHorizontalAdvance
            val mapHeight = visibleHeight / TileGroupMap.groupSize
            @Pure fun Float.scaleCoord(scale: Float) = ceil(this * scale).toInt().coerceAtLeast(6)
            // These scale values are chosen so that a common 4:3 screen minus taskbar gives the same as MapSize.Small
            val backgroundMapSize = MapSize(mapWidth.scaleCoord(.77f), mapHeight.scaleCoord(1f))

            val newMap = MapGenerator(backgroundMapRuleset, this)
                .generateMap(MapParameters().apply {
                    shape = MapShape.rectangular
                    mapSize = backgroundMapSize
                    type = MapType.pangaea
                    temperatureintensity = .7f
                    waterThreshold = -0.1f // mainly land, gets about 30% water
                    modifyForEasterEgg()
                })

            launchOnGLThread { // for GL context
                ImageGetter.setNewRuleset(backgroundMapRuleset, ignoreIfModsAreEqual = true)
                val mapHolder = EditorMapHolder(
                    this@MainMenuScreen,
                    newMap
                ) {}
                mapHolder.color = mapHolder.color.cpy()
                mapHolder.color.a = 0f
                if (usesChart) {
                    // The stack resizes its children without regard to their scale, so the zoomed map needs a parent in between
                    mapHolder.setBounds(0f, 0f, backgroundStack.width, backgroundStack.height)
                    mapHolder.zoom(mapZoom)
                    backgroundStack.add(Group().apply { addActor(mapHolder) })
                } else backgroundStack.add(mapHolder)

                if (backgroundMapExists) {
                    mapHolder.addAction(Actions.sequence(
                        Actions.fadeIn(mapFadeTime),
                        Actions.run { backgroundStack.removeActorAt(1, false) }
                    ))
                } else {
                    backgroundMapExists = true
                    mapHolder.addAction(Actions.fadeIn(mapFirstFadeTime))
                    chart.reveal()
                }
            }
        }.apply {
            invokeOnCompletion {
                backgroundMapGenerationJob = null
                backgroundStack.addAction(Actions.sequence(
                    Actions.delay(mapReplaceDelay),
                    Actions.run { startBackgroundMapGeneration() }
                ))
            }
        }
    }

    private fun stopBackgroundMapGeneration() {
        backgroundStack.clearActions()
        val currentJob = backgroundMapGenerationJob
            ?: return
        backgroundMapGenerationJob = null
        if (currentJob.isCancelled) return
        currentJob.cancel()
    }

    private fun resumeGame() {
        if (GUI.isWorldLoaded()) {
            val currentTileSet = GUI.getMap().currentTileSetStrings
            val currentGameSetting = GUI.getSettings()
            if (currentTileSet.tileSetName != currentGameSetting.tileSet ||
                    currentTileSet.unitSetName != currentGameSetting.unitSet) {
                game.removeScreensOfType(WorldScreen::class)
                QuickSave.autoLoadGame(this)
            } else {
                GUI.resetToWorldScreen()
                GUI.getWorldScreen().popups.filterIsInstance<WorldScreenMenuPopup>().forEach(Popup::close)
            }
        } else {
            QuickSave.autoLoadGame(this)
        }
    }

    private fun quickstartNewGame() {
        ToastPopup(Constants.working, this)
        val errorText = "Cannot start game with the default new game parameters!"
        Concurrency.run("QuickStart") {
            val newGame: GameInfo
            // Can fail when starting the game...
            try {
                val gameInfo = GameSetupInfo.fromSettings("Chieftain")
                if (gameInfo.gameParameters.victoryTypes.isEmpty()) {
                    val ruleSet = RulesetCache.getComplexRuleset(gameInfo.gameParameters)
                    gameInfo.gameParameters.victoryTypes.addAll(ruleSet.selectableVictories().map { it.name })
                }
                newGame = GameStarter.startNewGame(gameInfo)

            } catch (notAPlayer: UncivShowableException) {
                val (message) = LoadGameScreen.getLoadExceptionMessage(notAPlayer)
                launchOnGLThread { ToastPopup(message, this@MainMenuScreen) }
                return@run
            } catch (_: Exception) {
                launchOnGLThread { ToastPopup(errorText, this@MainMenuScreen) }
                return@run
            }

            // ...or when loading the game
            try {
                game.loadGame(newGame)
            } catch (_: OutOfMemoryError) {
                launchOnGLThread {
                    ToastPopup("Not enough memory on phone to load game!", this@MainMenuScreen)
                }
            } catch (notAPlayer: UncivShowableException) {
                val (message) = LoadGameScreen.getLoadExceptionMessage(notAPlayer)
                launchOnGLThread {
                    ToastPopup(message, this@MainMenuScreen)
                }
            } catch (_: Exception) {
                launchOnGLThread {
                    ToastPopup(errorText, this@MainMenuScreen)
                }
            }
        }
    }

    override fun getCivilopediaRuleset(): Ruleset {
        if (easterEggRuleset != null) return easterEggRuleset!!
        val rulesetParameters = game.settings.lastGameSetup?.gameParameters
        if (rulesetParameters != null) return RulesetCache.getComplexRuleset(rulesetParameters)
        return RulesetCache[BaseRuleset.Civ_V_GnK.fullName]
            ?: throw IllegalStateException("No ruleset found")
    }

    override fun openCivilopedia(link: String) {
        stopBackgroundMapGeneration()
        val ruleset = getCivilopediaRuleset()
        UncivGame.Current.translations.translationActiveMods = ruleset.mods
        ImageGetter.setNewRuleset(ruleset)
        setSkin()
        openCivilopedia(ruleset, link = link)
    }

    override fun dispose() {
        chart.dispose()
        still?.dispose()
        super.dispose()
    }

    private fun updateBackgroundBounds() {
        val bounds = if (usesChart) chart.mapBounds else (stage.viewport as com.unciv.ui.screens.basescreen.SafeAreaViewport).drawingBounds
        backgroundStack.setBounds(bounds.x, bounds.y, bounds.width, bounds.height)
    }

    override fun render(delta: Float) {
        updateBackgroundBounds()
        super.render(delta)
    }

    override fun recreate(): BaseScreen {
        stopBackgroundMapGeneration()
        return MainMenuScreen()
    }

    override fun resume() {
        startBackgroundMapGeneration()
    }

    // We contain a map...
    override fun getShortcutDispatcherVetoer() = KeyShortcutDispatcherVeto.createTileGroupMapDispatcherVetoer()
}
