package com.unciv.ui.screens.worldscreen

import com.unciv.ui.popups.activePopup
import com.unciv.ui.popups.options.OptionsPopup
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.logic.civilization.managers.DueUnitOrder
import com.unciv.logic.civilization.AlertType
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.unciv.ui.components.tilegroups.citybutton.CityButton
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Group
import com.unciv.ui.screens.basescreen.TutorialController
import com.unciv.ui.screens.benchmark.FrameMeter
import com.unciv.ui.screens.worldscreen.unit.actions.UnitActionBar
import com.unciv.ui.screens.worldscreen.status.TurnRibbon
import com.unciv.ui.screens.worldscreen.status.TurnCluster
import com.badlogic.gdx.utils.TimeUtils
import com.badlogic.gdx.math.Vector2
import com.unciv.GUI
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.ui.screens.newgamescreen.QuickSetupScreen
import com.unciv.Constants
import com.badlogic.gdx.graphics.Color
import com.unciv.ui.components.extensions.addRoundCloseButton
import com.unciv.ui.components.extensions.toLabel
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.view.MapUnitView
import com.unciv.view.GameView
import com.unciv.view.TileView
import com.unciv.logic.UncivShowableException
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PlayerType
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.event.EventBus
import com.unciv.logic.map.HexCoord
import com.unciv.logic.multiplayer.MultiplayerGameUpdated
import com.unciv.logic.multiplayer.PendingTurnPersistenceException
import com.unciv.logic.multiplayer.PendingTurnUploadResolution
import com.unciv.logic.multiplayer.PendingTurnUploadState
import com.unciv.logic.multiplayer.TurnUploadUnconfirmedReason
import com.unciv.logic.multiplayer.storage.FileStorageRateLimitReached
import com.unciv.logic.multiplayer.storage.MultiplayerAuthException
import com.unciv.logic.multiplayer.storage.MultiplayerFileNotFoundException
import com.unciv.logic.multiplayer.storage.MultiplayerServer
import com.unciv.logic.trade.TradeEvaluation
import com.unciv.models.TutorialTrigger
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.ruleset.Event
import com.unciv.models.ruleset.tile.ResourceType
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.centerX
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.input.KeyShortcutDispatcherVeto
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.KeyboardPanningListener
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.AuthPopup
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.popups.hasOpenPopups
import com.unciv.ui.popups.options.OptionsPopupPages
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.benchmark.BenchmarkRun
import com.unciv.ui.screens.basescreen.TutorialCard
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.devconsole.DevConsolePopup
import com.unciv.ui.screens.mainmenuscreen.MainMenuScreen
import com.unciv.ui.screens.overviewscreen.EmpireOverviewCategories
import com.unciv.ui.screens.overviewscreen.EmpireOverviewScreen
import com.unciv.ui.screens.pickerscreens.DiplomaticVoteResultScreen
import com.unciv.ui.screens.pickerscreens.GreatPersonPickerScreen
import com.unciv.ui.screens.savescreens.LoadGameScreen
import com.unciv.ui.screens.savescreens.QuickSave
import com.unciv.ui.screens.savescreens.SaveGameScreen
import com.unciv.ui.screens.victoryscreen.VictoryScreen
import com.unciv.ui.screens.worldscreen.bottombar.BattleTable
import com.unciv.ui.screens.worldscreen.bottombar.TileInfoTable
import com.unciv.ui.screens.worldscreen.chat.ChatButton
import com.unciv.ui.screens.worldscreen.mainmenu.WorldScreenMusicPopup
import com.unciv.ui.screens.worldscreen.lens.LensController
import com.unciv.ui.screens.worldscreen.lens.TileInspectionCard
import com.unciv.ui.screens.worldscreen.moments.Moments
import com.unciv.ui.screens.worldscreen.minimap.MinimapHolder
import com.unciv.ui.screens.worldscreen.status.AutoPlayStatusButton
import com.unciv.ui.screens.worldscreen.status.MultiplayerStatusButton
import com.unciv.ui.screens.worldscreen.status.NextTurnButton
import com.unciv.ui.screens.worldscreen.status.NextTurnProgress
import com.unciv.ui.screens.worldscreen.status.SmallUnitButton
import com.unciv.ui.screens.worldscreen.status.StatusButtons
import com.unciv.ui.screens.worldscreen.topbar.WorldScreenTopBar
import com.unciv.ui.screens.worldscreen.unit.AutoPlay
import com.unciv.ui.screens.worldscreen.unit.UnitTable
import com.unciv.ui.screens.worldscreen.unit.actions.UnitActionsTable
import com.unciv.ui.screens.worldscreen.worldmap.isRebaseCity
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapHolder
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapTileUpdater.canUpdateSelection
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapTileUpdater.updateSelection
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapTileUpdater.updateTiles
import com.unciv.utils.Concurrency
import com.unciv.utils.Display
import com.unciv.utils.debug
import com.unciv.utils.launchOnGLThread
import com.unciv.utils.launchOnThreadPool
import com.unciv.utils.withGLContext
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Job
import kotlinx.coroutines.coroutineScope
import org.jetbrains.annotations.VisibleForTesting
import yairm210.purity.annotations.Readonly
import java.util.Timer
import kotlin.concurrent.timer
import kotlin.reflect.KMutableProperty0

@VisibleForTesting
fun multiplayerUploadFailureReason(exception: Exception): String =
    if (exception is UncivShowableException) exception.localizedMessage else "Unknown".tr()

/** Farther than this a plate would not be taken for its city's */

/**
 * Do not create this screen without seriously thinking about the implications: this is the single most memory-intensive class in the application.
 * There really should ever be only one in memory at the same time, likely managed by [UncivGame].
 *
 * @param gameInfo The game state the screen should represent
 * @param viewingCiv The currently active [civilization][Civilization]
 * @param restoreState
 */
class WorldScreen(
    val gameInfo: GameInfo,
    val autoPlay: AutoPlay,
    private val viewingCiv: Civilization,
    restoreState: RestoreState? = null
) : BaseScreen(useFullScreenLayout = true) {
    private companion object {
        /** Height of the next turn button when it has a second line */
        const val twoLineStatusHeight = 95f
        /** Share of the stage width the notification column may take */
        const val notificationWidthOfStage = 0.34f
    }

    /** When set, causes the screen to update in the next [render][render] event */
    var shouldUpdate = false

    /** Set by [selectionChanged]. An update asked for with [shouldUpdate] includes it. */
    private var isSelectionUpdateDue = false

    /**
     *  Instead of setting [shouldUpdate], for whoever has changed nothing but what is selected or marked: a unit, a city, a tile.
     *  Then the land, the cities, the units of others, the fog and the minimap stay as they are. On a big map they take most of the
     *  time of an update, and a tap on a unit has to answer at once.
     */
    fun selectionChanged() {
        isSelectionUpdateDue = true
        Gdx.graphics.requestRendering()
    }

    /** Likewise when only something on the panels around the map has been opened or closed */
    fun panelsChanged() = selectionChanged()

    /** Indicates it's the player's ([viewingCiv]) turn */
    var isPlayersTurn = viewingCiv.isCurrentPlayer()
        internal set     // only this class is allowed to make changes
    
    /** Indicates that a game failed to upload, and needs to be uploaded */
    var failedUpload = false
        private set
    private val pendingTurnUploadState = if (gameInfo.gameParameters.isOnlineMultiplayer) {
        game.onlineMultiplayer.pendingTurnUploadStateFor(gameInfo)
    } else PendingTurnUploadState()

    // Declared before the init block, which already sets some of these: declared after it, their initial
    // values would be written over what it set.
    /** Cards are held back until the map has shown what happened; with a limit, so that they can never be lost */
    /** A unit this close to what is in view is picked up when a turn begins */
    private val NEAR_UNIT_TILES get() = 6
    private val RETURN_AFTER_SECONDS get() = 0.4f
    private val showingHold = ReplayHold(30_000)
    private var isAlertWaiting = false
    private var isUnitCyclePending = false
    private var nextUnitNear: HexCoord? = null
    private var unitBeforeCycle: Int? = null
    private var cityBeforeCycle: String? = null
    private var isCycleSkippingUnit = true

    /** Defers reopening an unfulfilled free-Great-Person choice until the player requests it. */
    internal var deferFreeGreatPersonPicker = false

    /** Selected civilization, used in spectator and replay mode, equals viewingCiv in ordinary games */
    var selectedCiv = viewingCiv
        internal set
    /** The [selectedCiv]'s perspective. For non-spectators this this equals the viewingGameView.
     *  Only ever differs from [spectatorGameView] for spectators. */
    var selectedGameView = GameView(gameInfo, selectedCiv, spectatorMode = viewingCiv.isSpectator())
        internal set

    /** The [viewingCiv]'s own perspective.
     * This should only ever be used A. for spectators B. when forOfWar is false, for specific UI elements */
    private val spectatorGameView by lazy {
        if (!viewingCiv.isSpectator()) throw Exception("Managed to disable fog of war without being spectator?!")
        GameView(gameInfo, viewingCiv, spectatorMode = true)
    }  
    fun getGameViewConsideringForOfWar() = if (fogOfWar) selectedGameView else spectatorGameView    

    /** UI toggle only (spectator mode): whether the map/tile panel should show [selectedGameView]'s
     *  (fogged) vision or [spectatorGameView]'s (the spectator's own, unrestricted) vision. */
    var fogOfWar = true

    /** `true` when it's the player's turn unless he is a spectator */
    val canChangeState
        get() = isPlayersTurn && !viewingCiv.isSpectator()

    internal val lensController = LensController(this)

    val mapHolder = WorldMapHolder(this, gameInfo.tileMap)

    internal var waitingForAutosave = false

    // Floating Widgets going counter-clockwise
    internal val topBar = WorldScreenTopBar(this)
    internal val techPolicyAndDiplomacy = TechPolicyDiplomacyButtons(this)
    internal val chatButton = ChatButton(this)
    private val isTouch = GUI.isTouchPlatform
    private val unitActionsTable = UnitActionsTable(this)
    /** Replaces [unitActionsTable] on touch devices */
    private val unitActionBar = UnitActionBar(this)
    private val unitActions: Table = if (isTouch) unitActionBar else unitActionsTable
    /** Bottom left widget holding information about a selected unit or city */
    internal val bottomUnitTable = UnitTable(this)
    internal val battleTable = BattleTable(this)
    private val zoomController = ZoomButtonPair(mapHolder)
    internal val minimapWrapper = MinimapHolder(mapHolder)
    private val bottomTileInfoTable = TileInfoTable(this)
    internal val tileInspectionCard = TileInspectionCard(this)
    internal val notificationsScroll = NotificationsScroll(this)
    /** Replaces the list of [notificationsScroll] on phones, and on tablets held upright where it has no room.
     *  The screen is made anew when the device is rotated. */
    internal val notificationColumn =
        if (GUI.isTouchPlatform && (Display.isPhoneSized() || stage.height > stage.width)) NotificationColumn(this) else null
    internal val nextTurnButton = NextTurnButton(this)
    private val statusButtons = StatusButtons(nextTurnButton, holdsNextTurnButton = !isTouch)
    internal val turnCluster = TurnCluster(this)
    internal val smallUnitButton = SmallUnitButton(this, statusButtons)
    private val tutorialTaskBackground =
        skinStrings.getUiBackground("WorldScreen/TutorialTaskTable", tintColor = skinStrings.skinConfig.baseColor.darken(0.5f))
    private val tutorialTaskTable = object : Table() {
        override fun draw(batch: Batch, parentAlpha: Float) {
            // Collapsed it is one of the chips, which fade where they lie on a city's banner
            super.draw(batch, parentAlpha)
        }
    }.apply { background = tutorialTaskBackground }
    private var tutorialTaskTableHash = 0

    private fun isBannerAtSide() = isTouch && stage.width > stage.height

    /** Whether there is a task to show. On a phone it may be kept back all the same, see [showTaskBanner] */
    private var hasTask = false

    /** A phone has room for one card: the open task banner waits while another is up */
    private fun showTaskBanner() {
        if (!Display.isPhoneSized()) return
        val isKeptBack = !game.isTutorialTaskCollapsed && (tileInspectionCard.isVisible || battleTable.isVisible
            || stage.actors.any { it is TutorialCard })
        // The welcome to the game comes first, also on the frames before its card is up
        val isBeforeWelcome = TutorialTrigger.Introduction.name !in game.settings.tutorialsShown
            && !FirstTimeTips.isLateGame(gameInfo.gameId, gameInfo.turns)
        val isShown = hasTask && uiEnabled && !isKeptBack && !isBeforeWelcome
        if (tutorialTaskTable.isVisible == isShown) return
        tutorialTaskTable.isVisible = isShown
        Gdx.graphics.requestRendering()
    }

    private fun positionTutorialTask() {
        tutorialTaskTable.centerX(stage)
        var top = topBar.getYForTutorialTask()
        if (isTouch) {
            val buttons = techPolicyAndDiplomacy
            val buttonsRight = buttons.x + buttons.prefWidth
            // Collapsed, it joins the button row. Expanded, it goes below the buttons if it would cover them
            if (UncivGame.Current.isTutorialTaskCollapsed) tutorialTaskTable.x = buttonsRight + 4f
            else if (isBannerAtSide()) {
                val safeArea = safeAreaBoundsInWorld()
                // Left of the notification icons
                tutorialTaskTable.x = safeArea.x + safeArea.width - 90f - tutorialTaskTable.width
                top = minOf(top, topBar.getOverviewBottom())
            }
            else if (tutorialTaskTable.x < buttonsRight && buttons.height > 0f) top = buttons.y - 4f
        }
        // The close button sticks out above the banner, keep it clear of the top bar
        if (isTouch && !UncivGame.Current.isTutorialTaskCollapsed) top -= 12f
        tutorialTaskTable.y = top - tutorialTaskTable.height
        // Collapsed it is one more chip of that row
        if (isTouch && UncivGame.Current.isTutorialTaskCollapsed && techPolicyAndDiplomacy.height > 0f)
            tutorialTaskTable.y = techPolicyAndDiplomacy.y
        // Upright, the row may be full, e.g. with "Undo": then it goes below it
        if (isTouch && UncivGame.Current.isTutorialTaskCollapsed) {
            val safeArea = safeAreaBoundsInWorld()
            if (tutorialTaskTable.x + tutorialTaskTable.width > safeArea.x + safeArea.width) {
                tutorialTaskTable.x = techPolicyAndDiplomacy.x
                tutorialTaskTable.y = techPolicyAndDiplomacy.y - tutorialTaskTable.height - 4f
            }
        }
        // Upright, an open banner can reach down to the minimap. It can be closed, so it goes on top
        if (isTouch && !UncivGame.Current.isTutorialTaskCollapsed && tutorialTaskTable.stage != null
                && tutorialTaskTable.y < minimapWrapper.y + minimapWrapper.height
                && tutorialTaskTable.zIndex < minimapWrapper.zIndex)
            tutorialTaskTable.zIndex = minimapWrapper.zIndex
    }

    private var nextTurnUpdateJob: Job? = null

    private val events = EventBus.EventReceiver()

    private var uiEnabled = true

    internal val undoHandler = UndoHandler(this)


    init {
        // notifications are right-aligned, they take up only as much space as necessary.
        notificationsScroll.width = stage.width / 2

        positionMinimap()

        // This is the most memory-intensive operation we have currently, most OutOfMemory errors will occur here
        mapHolder.addTiles()
        mapHolder.reloadMaxZoom()

        // resume music (in case choices from the menu lead to instantiation of a new WorldScreen)
        UncivGame.Current.musicController.resume()

        stage.addActor(mapHolder)
        stage.scrollFocus = mapHolder
        stage.addActor(notificationsScroll)  // very low in z-order, so we're free to let it extend _below_ tile info and minimap if we want
        notificationColumn?.let {
            notificationsScroll.isVisible = false
            stage.addActor(it)
        }
        stage.addActor(tutorialTaskTable)    // behind topBar!
        tutorialTaskTable.touchable = Touchable.enabled // or taps between the lines reach the map behind it
        // Added once here: each call adds a further handler, and two toggles would cancel out
        tutorialTaskTable.onClick {
            UncivGame.Current.isTutorialTaskCollapsed = !UncivGame.Current.isTutorialTaskCollapsed
            displayTutorialTaskOnUpdate()
            shouldUpdate = true // what's around the banner makes room, or takes it
        }
        stage.addActor(topBar)
        stage.addActor(statusButtons)
        stage.addActor(techPolicyAndDiplomacy)
        stage.addActor(chatButton)

        stage.addActor(zoomController)
        zoomController.isVisible = UncivGame.Current.settings.showZoomButtons

        stage.addActor(bottomUnitTable)
        stage.addActor(unitActions)
        if (isTouch) {
            turnCluster.add(nextTurnButton) // so it has a stage before the first update
            stage.addActor(turnCluster)
        }
        stage.addActor(bottomTileInfoTable)
        stage.addActor(minimapWrapper)
        battleTable.width = stage.width / 3
        battleTable.x = stage.width / 3
        stage.addActor(battleTable)
        stage.addActor(tileInspectionCard)

        val tileToCenterOn: HexCoord =
                when {
                    viewingCiv.getCapital() != null -> viewingCiv.getCapital()!!.location.toHexCoord()
                    viewingCiv.units.getCivUnits().any() -> viewingCiv.units.getCivUnits().first().getTile().position
                    else -> HexCoord.Zero
                }

        mapHolder.isAutoScrollEnabled = Gdx.app.type == Application.ApplicationType.Desktop && game.settings.mapAutoScroll
        mapHolder.mapPanningSpeed = game.settings.mapPanningSpeed

        // Don't select unit and change selectedCiv when centering as spectator
        mapHolder.setCenterPosition(tileToCenterOn, immediately = true, selectUnit = !viewingCiv.isSpectator())

        tutorialController.allTutorialsShowedCallback = { shouldUpdate = true }

        addKeyboardListener() // for map panning by W,S,A,D
        addKeyboardPresses()  // shortcut keys like F1


        if (gameInfo.gameParameters.isOnlineMultiplayer && !gameInfo.isUpToDate)
            isPlayersTurn = false // until we're up to date, don't let the player do anything

        if (pendingTurnUploadState.requiresRecovery()) {
            failedUpload = true
            isPlayersTurn = false
        }

        if (gameInfo.gameParameters.isOnlineMultiplayer) {
            val gameId = gameInfo.gameId
            val serverUrl = gameInfo.gameParameters.multiplayerServerUrl?.trimEnd('/')
            events.receive(MultiplayerGameUpdated::class, {
                it.preview.gameId == gameId
                    && it.preview.gameParameters.multiplayerServerUrl?.trimEnd('/') == serverUrl
            }) {
                if (isNextTurnUpdateRunning() || game.onlineMultiplayer.hasLatestGameState(gameInfo, it.preview)) {
                    return@receive
                }
                Concurrency.run("Load latest multiplayer state") {
                    loadLatestMultiplayerState()
                }
            }
        }

        if (restoreState != null) restore(restoreState)
        val isViewRestored = restoreState == null && restoreLastView()
        if (isViewRestored) UncivGame.Current.lastUnitSelectionTurn = "${gameInfo.gameId}/${gameInfo.turns}/${viewingCiv.civID}"
        else if (isTouch) selectFirstDueUnit(isOpening = restoreState == null)

        // don't run update() directly, because the UncivGame.worldScreen should be set so that the city buttons and tile groups
        //  know what the viewing civ is.
        shouldUpdate = true
    }

    override fun dispose() {
        resizeDeferTimer?.cancel()
        notificationColumn?.dispose()
        for (card in stage.actors.filterIsInstance<TutorialCard>()) card.dispose()
        events.stopReceiving()
        statusButtons.dispose()
        minimapWrapper.dispose()
        mapHolder.map3d?.dispose()
        mapHolder.veilLayer?.dispose()
        super.dispose()
    }

    override fun getCivilopediaRuleset() = gameInfo.ruleset

    // Handle disabling and re-enabling WASD listener while Options are open
    override fun openOptionsPopup(startingPage: OptionsPopupPages, withDebug: Boolean, onClose: () -> Unit) {
        val oldListener = stage.root.listeners.filterIsInstance<KeyboardPanningListener>().firstOrNull()
        if (oldListener != null) {
            stage.removeListener(oldListener)
            oldListener.dispose()
        }
        super.openOptionsPopup(startingPage, withDebug) {
            addKeyboardListener()
            onClose()
        }
    }

    fun openEmpireOverview(category: EmpireOverviewCategories? = null, selection: String = "") {
        game.pushScreen{ EmpireOverviewScreen(selectedGameView.civView, category, selection) }
    }

    fun openNewGameScreen() {
        val newGameSetupInfo = GameSetupInfo(gameInfo)
        newGameSetupInfo.mapParameters.reseed()
        val newGameScreen = QuickSetupScreen.newGameScreen(newGameSetupInfo)
        game.pushScreen{ newGameScreen }
    }

    fun openSaveGameScreen() {
        // See #10353 - we don't support locally saving an online multiplayer game
        if (gameInfo.gameParameters.isOnlineMultiplayer) return
        rememberView()
        game.pushScreen{ SaveGameScreen(gameInfo) }
    }

    private fun addKeyboardPresses() {
        globalShortcuts.add(KeyboardBinding.DeselectOrQuit) { backButtonAndESCHandler() }

        // Space and N are assigned in NextTurnButton constructor
        // Functions that have a big button are assigned there (WorldScreenTopBar, TechPolicyDiplomacyButtons..)
        globalShortcuts.add(KeyboardBinding.Civilopedia) { openCivilopedia() }
        globalShortcuts.add(KeyboardBinding.EmpireOverviewTrades) { openEmpireOverview(EmpireOverviewCategories.Trades) }
        globalShortcuts.add(KeyboardBinding.EmpireOverviewUnits) { openEmpireOverview(EmpireOverviewCategories.Units) }
        globalShortcuts.add(KeyboardBinding.EmpireOverviewPolitics) { openEmpireOverview(EmpireOverviewCategories.Politics) }
        globalShortcuts.add(KeyboardBinding.EmpireOverviewNotifications) { openEmpireOverview(EmpireOverviewCategories.Notifications) }
        globalShortcuts.add(KeyboardBinding.VictoryScreen) { game.pushScreen{ VictoryScreen(this) } }
        globalShortcuts.add(KeyboardBinding.EmpireOverviewStats) { openEmpireOverview(EmpireOverviewCategories.Stats) }
        globalShortcuts.add(KeyboardBinding.EmpireOverviewResources) { openEmpireOverview(EmpireOverviewCategories.Resources) }
        globalShortcuts.add(KeyboardBinding.QuickSave) { QuickSave.save(gameInfo, this) }
        globalShortcuts.add(KeyboardBinding.QuickLoad) { QuickSave.load(this) }
        globalShortcuts.add(KeyboardBinding.ViewCapitalCity) {
            val capital = gameInfo.getCurrentPlayerCivilization().getCapital()
            if (capital != null && !mapHolder.setCenterPosition(capital.location.toHexCoord()))
                game.pushScreen{ CityScreen(selectedGameView.getCityView(capital)) }
        }
        globalShortcuts.add(KeyboardBinding.Options) { // Game Options
            openOptionsPopup { nextTurnButton.update() }
        }
        globalShortcuts.add(KeyboardBinding.SaveGame) { openSaveGameScreen() }    //   Save
        globalShortcuts.add(KeyboardBinding.LoadGame) { game.pushScreen{ LoadGameScreen() } }    //   Load
        globalShortcuts.add(KeyboardBinding.QuitGame) { game.popScreen() }    //   WorldScreen is the last screen, so this quits
        globalShortcuts.add(KeyboardBinding.NewGame) { openNewGameScreen() }
        globalShortcuts.add(KeyboardBinding.MusicPlayer) {
            WorldScreenMusicPopup(this).open(force = true)
        }
        globalShortcuts.add(Input.Keys.NUMPAD_ADD) { this.mapHolder.zoomIn() }    //   '+' Zoom
        globalShortcuts.add(Input.Keys.NUMPAD_SUBTRACT) { this.mapHolder.zoomOut() }    //   '-' Zoom
        globalShortcuts.add(KeyboardBinding.ToggleUI) { toggleUI() }
        globalShortcuts.add(KeyboardBinding.ToggleYieldDisplay) { toggleOverlay(game.settings::showTileYields) }
        globalShortcuts.add(KeyboardBinding.ToggleWorkedTilesDisplay) { toggleOverlay(game.settings::showWorkedTiles) }
        globalShortcuts.add(KeyboardBinding.ToggleMovementDisplay) { toggleOverlay(game.settings::showUnitMovements) }
        globalShortcuts.add(KeyboardBinding.ToggleResourceDisplay) { toggleOverlay(game.settings::showResourcesAndImprovements) }
        globalShortcuts.add(KeyboardBinding.ToggleImprovementDisplay) { toggleOverlay(game.settings::showPixelImprovements) }

        globalShortcuts.add(KeyboardBinding.DeveloperConsole, action = ::openDeveloperConsole)
    }

    @Readonly
    fun openDeveloperConsole() {
        // No cheating unless you're by yourself, ignoring a possible spectator
        if (gameInfo.civilizations.count { it.isHuman() && !it.isSpectator() } > 1) return
        DevConsolePopup(this)
    }

    private fun toggleOverlay(setting: KMutableProperty0<Boolean>) {
        setting.set(!setting.get())
        shouldUpdate = true
    }

    private fun toggleUI() {
        uiEnabled = !uiEnabled
        topBar.isVisible = uiEnabled
        statusButtons.isVisible = uiEnabled
        techPolicyAndDiplomacy.isVisible = uiEnabled
        tutorialTaskTable.isVisible = uiEnabled && hasTask
        bottomTileInfoTable.isVisible = uiEnabled
        unitActions.isVisible = uiEnabled
        turnCluster.isVisible = uiEnabled
        notificationsScroll.isVisible = uiEnabled && notificationColumn == null
        notificationColumn?.isVisible = uiEnabled
        minimapWrapper.isVisible = uiEnabled
        if (!uiEnabled) minimapWrapper.close()
        bottomUnitTable.isVisible = uiEnabled
        if (uiEnabled) battleTable.update() else battleTable.isVisible = false
        if (!uiEnabled) tileInspectionCard.hide()
    }

    /** Entry point for on-demand tile info: opens a non-modal card with everything we know about [tileView].
     *  Works from any trigger. The map calls it for a long press, or right-click with a mouse.
     *  @return `false` if there is nothing to show, because [tileView] is unexplored */
    fun inspectTile(tileView: TileView): Boolean {
        if (!uiEnabled || !(tileView.isForceVisible() || tileView.isExplored())) return false
        minimapWrapper.lensBar.collapse()
        tileInspectionCard.showFull(tileView)
        shouldUpdate = true
        return true
    }

    /** It would be in the way of what's happening */
    internal fun collapseLensBar() = minimapWrapper.lensBar.collapse()

    /** A plain tap selects or moves, as handled by the map. If a lens is on it also explains the tile. */
    internal fun onTileTapped(tileView: TileView) {
        minimapWrapper.lensBar.collapse()
        tileInspectionCard.showLens(tileView)
    }

    private fun addKeyboardListener() {
        stage.addListener(KeyboardPanningListener(mapHolder, allowWASD = true))
    }

    // We contain a map...
    override fun getShortcutDispatcherVetoer() = KeyShortcutDispatcherVeto.createTileGroupMapDispatcherVetoer()

    private suspend fun loadLatestMultiplayerState(
        replacePendingRecovery: Boolean = false,
    ): Unit = coroutineScope {
        if (game.screen != this@WorldScreen) return@coroutineScope // User already went somewhere else

        val loadingGamePopup = withGLContext {
            Popup(this@WorldScreen).apply {
                addGoodSizedLabel("Loading latest game state...")
                open()
            }
        }

        try {
            debug("loadLatestMultiplayerState current game: gameId: %s, turn: %s, curCiv: %s",
                gameInfo.gameId, gameInfo.turns, gameInfo.currentPlayer)
            val multiplayerServer = game.onlineMultiplayer
                .serverFor(gameInfo.gameParameters.multiplayerServerUrl)
            val latestGame = if (replacePendingRecovery) {
                multiplayerServer.tryDownloadVerifiedGame(gameInfo.gameId).apply {
                    isUpToDate = true
                }
            } else multiplayerServer.downloadGame(gameInfo.gameId)
            debug("loadLatestMultiplayerState downloaded game: gameId: %s, turn: %s, curCiv: %s",
                latestGame.gameId, latestGame.turns, latestGame.currentPlayer)
            if (replacePendingRecovery) {
                game.onlineMultiplayer.persistGamePreviewLocally(latestGame)
                if (!game.files.autosaves.autoSave(latestGame)) {
                    throw UncivShowableException("Could not persist the latest server state locally.")
                }
                pendingTurnUploadState.clear()
            }
            if (viewingCiv.civID == latestGame.currentPlayer || viewingCiv.civID == Constants.spectator) {
                game.notifyTurnStarted()
            }
            launchOnGLThread {
                loadingGamePopup.close()
            }
            startNewScreenJob(latestGame, autoPlay)
        } catch (ex: CancellationException) {
            Concurrency.runOnGLThread { loadingGamePopup.close() }
            throw ex
        } catch (ex: Throwable) {
            launchOnGLThread {
                val (message) = LoadGameScreen.getLoadExceptionMessage(ex, "Couldn't download the latest game state!")
                loadingGamePopup.clear()
                loadingGamePopup.addGoodSizedLabel(message).colspan(2).row()
                loadingGamePopup.addButton("Retry") {
                    launchOnThreadPool("Load latest multiplayer state after error") {
                        loadLatestMultiplayerState(replacePendingRecovery)
                    }
                }.right()
                loadingGamePopup.addButton("Main menu") {
                    game.pushScreen{ MainMenuScreen() }
                }.left()
            }
        }
    }

    // This is private so that we will set the shouldUpdate to true instead.
    // That way, not only do we save a lot of unnecessary updates, we also ensure that all updates are called from the main GL thread
    // and we don't get any silly concurrency problems!
    private fun update(isSelectionOnly: Boolean = false) {
        // Which is only known once the selected unit is, as that may turn a lens on
        var isLight = isSelectionOnly

        if (uiEnabled) {
            val safeArea = safeAreaBoundsInWorld()
            bottomUnitTable.x = safeArea.x
            bottomUnitTable.y = safeArea.y
            unitActions.x = safeArea.x

            displayTutorialsOnUpdate()

            updateSelectedCiv()

            bottomUnitTable.update()

            lensController.update()
            isLight = isLight && mapHolder.canUpdateSelection(getGameViewConsideringForOfWar().civView)
            // Where it is done again below, that is soon enough for the picture
            minimapWrapper.update(getGameViewConsideringForOfWar().civView.getCiv(), isMapStale = !isLight && !isTouch)
            positionMinimap()
            bottomTileInfoTable.civView = getGameViewConsideringForOfWar().civView
            bottomTileInfoTable.updateTileTable(mapHolder.selectedTile)

            battleTable.update()
            displayTutorialTaskOnUpdate()

            tileInspectionCard.update()
            positionTileInfo()
        }

        isLight = isLight && uiEnabled
        // Which of them are shown depends on the selected unit, too
        val showsMovements = UncivGame.Current.settings.showUnitMovements
        if (!isLight || showsMovements) mapHolder.resetArrows()
        if (showsMovements) {
            mapHolder.updateMovementOverlay(
                getGameViewConsideringForOfWar(),
                selectedGameView.civView.getUnits().asSequence(),
            )
        }

        zoomController.isVisible = UncivGame.Current.settings.showZoomButtons

        // if we use the clone, then when we update viewable tiles
        // it doesn't update the explored tiles of the civ... need to think about that harder
        // it causes a bug when we move a unit to an unexplored tile (for instance a cavalry unit which can move far)

        if (isLight) mapHolder.updateSelection(getGameViewConsideringForOfWar().civView)
        else mapHolder.updateTiles(getGameViewConsideringForOfWar().civView)

        // What a fight or a bomb has cost is not told before it has been shown
        val isCostUnseen = mapHolder.map3d?.isCostUnseen == true
        topBar.update(selectedCiv, isHeld = isCostUnseen)
        if (techPolicyAndDiplomacy.update(isHeld = isCostUnseen))
            tip(TutorialTrigger.OtherCivEncountered)
        if (tutorialTaskTable.isVisible) positionTutorialTask()

        if (uiEnabled) {
            // UnitActionsTable measures geometry (its own y, techPolicyAndDiplomacy and fogOfWarButton), so call update this late
            unitActions.y = if (isTouch) maxOf(bottomUnitTable.y + bottomUnitTable.height, getActionBarFloor())
                else bottomUnitTable.y + bottomUnitTable.height
            val unit = bottomUnitTable.selectedUnit?.getUnit()
            if (isTouch) unitActionBar.update(unit) else unitActionsTable.update(unit)
            if (isTouch) {
                // The lens chips fit themselves beside the action bar, which may just have appeared
                minimapWrapper.update(getGameViewConsideringForOfWar().civView.getCiv(), isMapStale = !isLight)
                positionMinimap()
            }
        }

        // If the game has ended, lets stop AutoPlay
        if (autoPlay.isAutoPlaying() && !gameInfo.oneMoreTurnMode && (viewingCiv.isDefeated() || gameInfo.checkForVictory())) {
            autoPlay.stopAutoPlay()
        }

        // The fight that led to it is seen first
        // Your own action first, then what the others did, then the cards about either
        val isStillShowing = isStillShowing()
        val canShowAlerts = !hasOpenPopups() && !isStillShowing && !autoPlay.isAutoPlaying() && isPlayersTurn
        // Closing a popup asks for no update of its own: what waits behind one has to be fetched
        isAlertWaiting = isStillShowing || hasOpenPopups() && viewingCiv.popupAlerts.isNotEmpty()
        // Before the replay of the others' fights, not after it
        val map3d = mapHolder.map3d
        if (map3d?.hasUnseenReplay == true && !map3d.isBeingTimed && !hasOpenPopups() && isPlayersTurn && !autoPlay.isAutoPlaying())
            Moments.showRewardsFirst(this, viewingCiv)
        val unmetEnemy = if (canShowAlerts) RoutineAlerts.contactBeforeWar(viewingCiv) else null
        if (unmetEnemy != null) AlertPopup(this, unmetEnemy)
        else if (canShowAlerts && !Moments.showConquestFirst(this, viewingCiv) && !Moments.showPending(this, viewingCiv)) {
            val nextModalAlert = viewingCiv.popupAlerts.firstOrNull { !RoutineAlerts.isRoutine(it, viewingCiv) }
            when {
                viewingCiv.shouldShowDiplomaticVotingResults() ->
                    UncivGame.Current.pushScreen{ DiplomaticVoteResultScreen(gameInfo.diplomaticVictoryVotesCast, viewingCiv) }
                !gameInfo.oneMoreTurnMode && (viewingCiv.isDefeated() || gameInfo.checkForVictory()) ->
                    game.pushScreen{ VictoryScreen(this) }
                hasPendingFreeGreatPerson() && !deferFreeGreatPersonPicker ->
                    openGreatPersonPicker()
                nextModalAlert != null -> {
                    val denouncements = viewingCiv.popupAlerts.filter { it.type == AlertType.Denounced }
                    if (nextModalAlert.type == AlertType.Denounced && denouncements.size >= DenouncementsPopup.FROM)
                        DenouncementsPopup(this, denouncements).open()
                    else AlertPopup(this, nextModalAlert)
                }
                viewingCiv.tradeRequests.isNotEmpty() -> {
                    // In the meantime this became invalid, perhaps because we accepted previous trades
                    for (tradeRequest in viewingCiv.tradeRequests.toList())
                        if (!TradeEvaluation().isTradeValid(tradeRequest.trade, viewingCiv,
                                gameInfo.getCivilization(tradeRequest.requestingCiv)))
                            viewingCiv.tradeRequests.remove(tradeRequest)

                    if (viewingCiv.tradeRequests.isNotEmpty()) // if a valid one still exists
                        TradePopup(this).open()
                }
            }
            // After any popup, or the toast would run out unseen behind it
            if (!hasOpenPopups()) RoutineAlerts.showPending(this, viewingCiv)
        }

        cycleUnitIfPending()

        updateGameplayButtons()
        // A message placed before a card opened moves out of its way
        stage.actors.filterIsInstance<AlertToast>().forEach { it.place(this) }
        if (uiEnabled && isTouch) arrangeNukePreview()

        // Placed again, now that the turn cluster and action bar have their current size
        if (uiEnabled && isTouch) {
            positionMinimap()
            positionTileInfo()
        }

        // Before the notification icons, which end above these buttons
        val zoomRightEdge = when {
            !game.settings.showMinimap ->
                if (bottomTileInfoTable.isVisible) bottomTileInfoTable.x else stage.width
            isTileInfoBesideMinimap() && bottomTileInfoTable.isVisible -> bottomTileInfoTable.x
            else -> minimapWrapper.x
        }
        if (isTouch) {
            // Beside the unit panel there is no room: above the lens chips and the minimap
            zoomController.setPosition(minimapWrapper.x + minimapWrapper.width - 4f,
                minimapWrapper.y + minimapWrapper.height + 6f, Align.bottomRight)
        } else zoomController.setPosition(zoomRightEdge - 10f, safeAreaBoundsInWorld().y + 10f, Align.bottomRight)

        // The next turn button may grow to two lines before it is next positioned, so keep that space free
        var coveredNotificationsTop = stage.height -
            minOf(statusButtons.y, statusButtons.y + statusButtons.height - twoLineStatusHeight)
        // An expanded tutorial banner can reach into the notification column
        if (tutorialTaskTable.isVisible && tutorialTaskTable.right > stage.width * (1f - notificationWidthOfStage))
            coveredNotificationsTop = maxOf(coveredNotificationsTop, stage.height - tutorialTaskTable.y)
        var coveredNotificationsBottom =
            if (bottomTileInfoTable.isVisible) bottomTileInfoTable.y + bottomTileInfoTable.height else 0f
        if (game.settings.showMinimap && isTileInfoBesideMinimap())
            coveredNotificationsBottom = minimapWrapper.y + minimapWrapper.height
        if (isTouch) coveredNotificationsBottom = maxOf(coveredNotificationsBottom, turnCluster.y + turnCluster.height)
        if (notificationColumn == null)
            notificationsScroll.update(viewingCiv.notifications, coveredNotificationsTop, coveredNotificationsBottom)
        else {
            val safeArea = safeAreaBoundsInWorld()
            val shown = if (game.settings.notificationScroll == NotificationsScroll.UserSetting.Disabled.name) emptyList()
                else viewingCiv.notifications
            var bottom = turnCluster.y + turnCluster.height
            var top = minOf(topBar.y, statusButtons.y)
            if (stage.height > stage.width) {
                // Narrow: the minimap is above the turn button, and the texts would run under the chips
                bottom = maxOf(bottom, minimapWrapper.y + minimapWrapper.height)
                if (zoomController.isVisible) bottom = maxOf(bottom, zoomController.y + zoomController.height)
                top = minOf(top, techPolicyAndDiplomacy.y)
            }
            val bannerOpen = tutorialTaskTable.isVisible && !UncivGame.Current.isTutorialTaskCollapsed
            notificationColumn.update(shown, safeArea.x + safeArea.width - 4f, bottom + 4f, top - 4f, !bannerOpen && stage.actors.none { it is AlertToast })
        }
    }

    private fun positionMinimap() {
        val safeArea = safeAreaBoundsInWorld()
        val right = safeArea.x + safeArea.width - minimapWrapper.width
        when {
            !isTouch -> minimapWrapper.setPosition(right, safeArea.y)
            // The turn button owns the corner: beside it in landscape, above it and the action bar in portrait.
            // The lens chips may not fit beside it either (tablets), then they open above it
            stage.width > stage.height && !minimapWrapper.isLensBarRaised() ->
                minimapWrapper.setPosition(right - TurnCluster.width - 8f, safeArea.y)
            stage.width > stage.height -> minimapWrapper.setPosition(right, turnCluster.y + turnCluster.height + 5f)
            // With or without a unit selected: what is here does not jump when one is
            else -> minimapWrapper.setPosition(right, maxOf(
                turnCluster.y + turnCluster.height, getReservedBottomLeftTop()) + 5f)
        }
    }

    /** Upright, the turn button stands beside the unit panel, and the action bar is wide enough to reach over it */
    private fun getActionBarFloor() = safeAreaBoundsInWorld().y +
        if (stage.height > stage.width) TurnCluster.buttonTop else 0f

    /** Where the unit panel and the row of actions end when a unit is selected */
    internal fun getReservedBottomLeftTop() =
        maxOf(safeAreaBoundsInWorld().y + bottomUnitTable.reservedHeight, getActionBarFloor()) + UnitActionBar.rowHeight

    /** On landscape phones there is no height to stack the tile info box above the minimap */
    private fun isTileInfoBesideMinimap() = Display.isPhoneSized() && !isNarrowerThan4to3()

    private fun positionTileInfo() {
        val safeArea = safeAreaBoundsInWorld()
        val rightEdge = safeArea.x + safeArea.width
        when {
            !game.settings.showMinimap -> bottomTileInfoTable.setPosition(
                rightEdge - bottomTileInfoTable.width, safeArea.y)
            isTileInfoBesideMinimap() -> bottomTileInfoTable.setPosition(
                minimapWrapper.x - bottomTileInfoTable.width - 5f, safeArea.y + 5f)
            else -> bottomTileInfoTable.setPosition(
                rightEdge - bottomTileInfoTable.width, minimapWrapper.y + minimapWrapper.height + 5f)
        }
        // The battle table needs the bottom of a phone screen, and shows the more relevant information
        // (an empty box must be hidden, its background would still draw as a tiny square)
        bottomTileInfoTable.isVisible = uiEnabled && bottomTileInfoTable.hasChildren()
            && !(Display.isPhoneSized() && battleTable.isVisible)
            && !(Display.isPhoneSized() && minimapWrapper.lensBar.isExpanded) // There is no room beside it
            && !tileInspectionCard.isShowingFull // Says the same and more, possibly about another tile
            && !isTouch // Long press asks for it
    }

    /** Where the tutorial banner lies while it is open, else `null` */
    internal fun openTutorialBanner(): Rectangle? =
        // On a phone it gives way to any card, so it takes no room from one
        if (Display.isPhoneSized() || !tutorialTaskTable.isVisible || game.isTutorialTaskCollapsed) null
        else tutorialTaskTable.run { Rectangle(x, y, width, height) }

    /** Free areas for a non-modal card of [cardWidth], clear of the HUD's buttons and panels.
     *  Landscape: right and left edge. Portrait: bottom and top. */
    internal fun getCardDocks(cardWidth: Float): List<Rectangle> {
        val margin = 5f
        val safeArea = safeAreaBoundsInWorld()
        fun Actor.topIfVisible() = if (isVisible) y + height else safeArea.y
        fun dock(x: Float, bottom: Float, top: Float): Rectangle {
            // An open tutorial banner is not to be covered either: a card there ends below it
            val banner = openTutorialBanner()
            val isUnderBanner = banner != null && x < banner.x + banner.width && x + cardWidth > banner.x
            val end = if (isUnderBanner) minOf(top, banner!!.y - margin) else top
            // Lower than usual there, it scrolls
            return Rectangle(x, bottom, cardWidth, (end - bottom).coerceAtLeast(cardWidth / if (isUnderBanner) 4 else 2))
        }

        // Beside the notification icons, not on top of them
        val icons = if (notificationColumn?.isVisible == true && notificationColumn.hasChildren()) NotificationColumn.rowHeight else 0f
        val rightX = safeArea.x + safeArea.width - cardWidth - margin - icons
        val aboveMinimap = maxOf(minimapWrapper.topIfVisible(),
            if (isTouch) turnCluster.topIfVisible() else safeArea.y) + margin
        val belowStatusButtons = statusButtons.y - margin
        if (stage.height > stage.width) {
            val middle = (aboveMinimap + belowStatusButtons) / 2
            return listOf(
                dock(rightX, aboveMinimap, middle - margin / 2),
                dock(rightX, middle + margin / 2, belowStatusButtons)
            )
        }
        // The touch action bar is a row above the unit panel, the desktop actions a column beside which cards fit
        val leftX = if (isTouch) safeArea.x + margin
            else maxOf(bottomUnitTable.x + bottomUnitTable.width, unitActionsTable.x + unitActionsTable.prefWidth) + 3 * margin
        val leftBottom = when {
            isTouch -> maxOf(bottomUnitTable.topIfVisible(), unitActionBar.y + unitActionBar.height) + margin
            minimapWrapper.x < leftX + cardWidth -> aboveMinimap
            else -> safeArea.y + margin
        }
        return listOf(
            dock(rightX, aboveMinimap, belowStatusButtons),
            // Over the minimap, if the card is too high for the above. Never over the turn button and what is with it
            dock(rightX, if (isTouch && turnCluster.isVisible && rightX + cardWidth > turnCluster.x) turnCluster.topIfVisible() + margin
                else safeArea.y + margin, belowStatusButtons),
            dock(leftX, leftBottom, minOf(techPolicyAndDiplomacy.y, topBar.y) - margin)
        )
    }

    @Readonly
    internal fun hasPendingFreeGreatPerson() = viewingCiv.greatPeople.freeGreatPeople > 0

    internal fun openGreatPersonPicker() {
        deferFreeGreatPersonPicker = false
        game.pushScreen { GreatPersonPickerScreen(this, viewingCiv) }
    }

    /** The room for a strip above the unit panel: in portrait the minimap reaches down beside it */
    internal fun getStripWidth(): Float {
        val safeArea = safeAreaBoundsInWorld()
        return if (stage.height > stage.width && minimapWrapper.isVisible) minimapWrapper.x - safeArea.x - 16f
            else safeArea.width * 0.6f
    }

    /** Right edge of whatever shows bottom left: unit panel and, on touch devices, the action bar */
    internal fun getBottomLeftWidth() =
        maxOf(bottomUnitTable.width, if (isTouch) unitActionBar.width else 0f)

    /** Top of the unit panel and its actions, bottom left */
    internal fun getBottomLeftTop() = maxOf(bottomUnitTable.y + bottomUnitTable.height,
        if (isTouch) unitActionBar.y + unitActionBar.height else 0f)

    /** What the HUD covers of the map, in stage coordinates */
    internal fun getHudRects(except: Actor? = null, withCards: Boolean = true): List<Rectangle> {
        val rects = ArrayList<Rectangle>()
        fun add(actor: Actor) {
            if (actor === except || !actor.isVisible || actor.stage == null) return
            // Where only the children take taps, the gaps between them belong to the map
            if (actor is Group && actor.touchable == Touchable.childrenOnly) {
                actor.children.forEach { add(it) }
                return
            }
            if (actor.width <= 0f || actor.height <= 0f) return
            val corner = actor.localToStageCoordinates(Vector2(0f, 0f))
            rects.add(Rectangle(corner.x, corner.y, actor.width, actor.height))
        }
        for (actor in listOfNotNull(topBar, techPolicyAndDiplomacy, tutorialTaskTable, statusButtons, notificationColumn,
            bottomUnitTable, unitActionBar, turnCluster, minimapWrapper, zoomController))
            add(actor)
        // The frame of the minimap takes no taps itself, so its parts alone would leave a rim uncovered
        minimapWrapper.getFrame()?.takeIf { minimapWrapper.isVisible && minimapWrapper !== except }?.let {
            val corner = it.localToStageCoordinates(Vector2())
            rects.add(Rectangle(corner.x, corner.y, it.width, it.height))
        }
        if (withCards) for (actor in listOfNotNull(bottomTileInfoTable, battleTable, tileInspectionCard)) add(actor)
        return rects
    }

    /** City banners on the map, in stage coordinates. Messages should not cover them. */
    internal fun getCityBannerRects(): List<Rectangle> {
        val rects = ArrayList<Rectangle>()
        // It knows which are in view, and has names of its own from afar
        mapHolder.map3d?.let {
            for (name in it.names) rects.add(Rectangle(mapHolder.x + name.x, mapHolder.y + name.y, name.width, name.height))
            return rects
        }
        for (tileGroup in mapHolder.tileGroups.values) {
            val banner = tileGroup.layerCityButton.banner ?: continue
            val bottomLeft = banner.localToStageCoordinates(Vector2(0f, 0f))
            val topRight = banner.localToStageCoordinates(Vector2(banner.width, banner.height))
            rects.add(Rectangle(bottomLeft.x, bottomLeft.y, topRight.x - bottomLeft.x, topRight.y - bottomLeft.y))
        }
        return rects
    }

    /**
     *  There is no room for the nuke preview beside the unit card and its actions: it takes the card's place,
     *  and the actions ride on top of it.
     */
    private fun arrangeNukePreview() {
        if (!battleTable.isVisible || !battleTable.isNukePreview) return
        val safeArea = safeAreaBoundsInWorld()
        bottomUnitTable.isVisible = false
        battleTable.setPosition(safeArea.x + 4f, safeArea.y + 4f)
        // On top of the card they would reach up into the lens button; closing the card brings them back
        unitActionBar.isVisible = false
    }

    /**
     *  Buttons on the map stay solid and where they are: on the 3D map a city's name plate under one gets smaller
     *  or goes. Call once a frame, after the map was drawn.
     */
    private fun placePlates() {
        if (!GUI.isTouchPlatform) return
        // Under the top bar a plate is off the map. Cards that come for a moment (attack, tile) may lie over
        // plates, so that these do not change while one is open. With no bar, the map goes on up and each pill is in the way like a button.
        val isBarFloating = topBar.isFloating
        val screen = Rectangle(0f, 0f, stage.width, if (isBarFloating) topBar.plateCeiling else topBar.y)
        val isFixed = mapHolder.map3d != null
        var isChanged = false
        // Where the selected aircraft may rebase to
        val flying = bottomUnitTable.selectedUnit?.getUnit()?.takeIf { it.baseUnit.isAirUnit() && it.hasMovement() }
        val rebaseTiles = ArrayList<com.unciv.logic.map.tile.Tile>()
        val banners = ArrayList<CityButton>()
        val requests = ArrayList<PlateRequest>()
        // Each frame looks at all tiles of the world, so no more than a list is gone through
        if (cityButtonsOf !== mapHolder.tileGroups.values || cityButtons.size != mapHolder.tileGroups.size) {
            cityButtonsOf = mapHolder.tileGroups.values
            cityButtons = mapHolder.tileGroups.values.map { it.layerCityButton }
        }
        for (i in cityButtons.indices) {
            val button = cityButtons[i]
            val banner = button.banner ?: continue
            // One put away while a bomb goes off takes no room from the others
            if (!button.isVisible || banner.parent == null) continue
            // Most cities of a late game are out of view, and those have no plate, see arrangePlates. It rests on the middle of its lower edge.
            if (isFixed && flying == null) {
                val low = banner.localToStageCoordinates(plateCorner.set(0f, 0f))
                val lowX = low.x
                val lowY = low.y
                val highX = banner.localToStageCoordinates(plateCorner.set(banner.width, banner.height)).x
                if (!screen.contains(lowX + (highX - lowX) / 2, lowY)) {
                    if (!banner.isRebaseTarget && !banner.isOverSelection && banner.state == PlateState.Hidden) continue
                    banner.isRebaseTarget = false
                    banner.isOverSelection = false
                    banner.state = PlateState.Hidden
                    isChanged = true
                    continue
                }
            }
            val full = stageBounds(banner, 0f, 0f, banner.width, banner.height)
            // On the 2D map plates move with their tiles, and the buttons are drawn over them. Fading the whole plate
            // made it hard to read close up, where it is large and soon reaches under one
            if (!isFixed) continue
            val chip = banner.chipBounds.let { stageBounds(banner, it.x, it.y, it.width, it.height) }
            val city = banner.foreignCityView
            banners.add(banner)
            val center = gameInfo.tileMap[city.getCenterTile().position()]
            val isTarget = flying != null && isRebaseCity(flying, center)
            if (isTarget) rebaseTiles.add(center)
            if (banner.isRebaseTarget != isTarget) {
                banner.isRebaseTarget = isTarget
                isChanged = true
            }
            requests.add(PlateRequest(full, chip, full.x + full.width / 2, full.y,
                plateRank(city.isCapital(), city.isOwnedByViewer(), city.getPopulationCount(), isTarget = isTarget)))
        }
        // From afar the names take the place of the plates
        mapHolder.map3d?.markRebaseTargets(rebaseTiles)
        if (requests.isEmpty()) {
            if (isChanged) Gdx.graphics.requestRendering()
            return
        }
        val buttons = getHudRects(except = if (isBarFloating) null else topBar, withCards = false).toMutableList()
        // It sticks out of the unit card, so the card's own bounds miss it
        bottomUnitTable.closeButton.let {
            if (bottomUnitTable.isVisible && it.isVisible) {
                val corner = it.localToStageCoordinates(Vector2())
                buttons.add(Rectangle(corner.x, corner.y, it.width, it.height))
            }
        }
        val states = arrangePlates(requests, buttons, screen)
        val selected = bottomUnitTable.selectedUnit?.getUnit()?.let { mapHolder.map3d?.unitArea(it.id) }
        for ((index, banner) in banners.withIndex()) {
            val shown = when (states[index]) {
                PlateState.Full -> requests[index].full
                PlateState.Chip -> requests[index].chip
                PlateState.Hidden -> null
            }
            val isOver = selected != null && shown != null && shown.overlaps(selected)
            if (banner.isOverSelection == isOver) continue
            banner.isOverSelection = isOver
            isChanged = true
        }
        for ((banner, state) in banners.zip(states)) {
            if (banner.state == state) continue
            banner.state = state
            isChanged = true
        }
        if (isChanged) Gdx.graphics.requestRendering()
    }

    private var cityButtonsOf: Any? = null
    private var cityButtons: List<com.unciv.ui.components.tilegroups.layers.TileLayerCityButton> = emptyList()
    private val plateCorner = Vector2()

    private fun stageBounds(actor: Actor, x: Float, y: Float, width: Float, height: Float): Rectangle {
        val low = actor.localToStageCoordinates(Vector2(x, y))
        val high = actor.localToStageCoordinates(Vector2(x + width, y + height))
        return Rectangle(low.x, low.y, high.x - low.x, high.y - low.y)
    }

    /** Whether a city's name shows there. Touch areas that reach beyond what is seen of a button give way to it. */
    internal fun isOnCityName(stagePoint: Vector2) = mapHolder.tileGroups.values.any {
        val banner = it.layerCityButton.banner
        // As it shows right now, whole or compact
        banner != null && it.layerCityButton.isVisible && banner.state != PlateState.Hidden && banner.parent != null
            && banner.stageToLocalCoordinates(Vector2(stagePoint)).let { at ->
                if (banner.state == PlateState.Chip) banner.chipBounds.contains(at)
                else at.x >= 0f && at.x < banner.width && at.y >= 0f && at.y < banner.height
            }
    }

    /** Between a toast and the HUD, in stage units: about 6 points on a phone */
    private val toastClearance = 10f

    /** Where a message of this size goes on a phone: centered below the top bar, moved aside
     *  or further down only as far as needed to keep city banners readable */
    internal fun getToastPosition(width: Float, height: Float): Vector2 {
        val safeArea = safeAreaBoundsInWorld()
        val centeredX = (stage.width - width) / 2
        val topY = getToastTop() - height
        if (!Display.isPhoneSized()) return Vector2(centeredX, topY)
        val banners = getCityBannerRects()
        // With some air around them: a bubble that touches the task banner reads as part of it
        val hud = getHudRects(withCards = false)
            .map { Rectangle(it.x - toastClearance, it.y - toastClearance, it.width + 2 * toastClearance, it.height + 2 * toastClearance) }
        // A card is there to be read right now, a city name can wait the two seconds
        val cards = getOpenCardRects()
        val area = Rectangle(0f, 0f, width, height)
        val common = Rectangle()
        fun overlap(others: List<Rectangle>) = others.sumOf {
            if (com.badlogic.gdx.math.Intersector.intersectRectangles(area, it, common)) (common.width * common.height).toDouble() else 0.0
        }.toFloat()
        val xs = listOf(centeredX, safeArea.x + 5f, safeArea.x + safeArea.width - width - 5f)
        var best = Vector2(centeredX, topY)
        var bestScore = Float.MAX_VALUE
        var y = topY
        while (y >= safeArea.y) {
            for (x in xs) {
                area.setPosition(x, y)
                val score = 200f * overlap(cards) + 100f * overlap(banners) + 10f * overlap(hud) + 2f * (topY - y) + kotlin.math.abs(x - centeredX)
                if (score < bestScore) {
                    bestScore = score
                    best = Vector2(x, y)
                }
            }
            y -= 20f
        }
        return best
    }

    /** The cards that are up, in stage coordinates */
    internal fun getOpenCardRects(): List<Rectangle> = listOfNotNull(bottomTileInfoTable, battleTable, tileInspectionCard)
        .filter { it.isVisible && it.stage != null && it.width > 0f && it.height > 0f }
        .map { actor -> actor.localToStageCoordinates(Vector2()).let { Rectangle(it.x, it.y, actor.width, actor.height) } }

    /** Whether the tutorial banner lies over part of [actor] */
    internal fun isUnderTutorialBanner(actor: Actor) = tutorialTaskTable.isVisible
        && actor.x < tutorialTaskTable.right && actor.right > tutorialTaskTable.x
        && actor.y < tutorialTaskTable.top && actor.top > tutorialTaskTable.y

    /** Where a [com.unciv.ui.screens.basescreen.TutorialCard] goes. On touch devices there is one place for each way
     *  of holding it, at the top: across beside the buttons for tech and policies, upright below them. The unit panel,
     *  the lens and turn buttons are at the bottom, and the selected unit is in the middle of the map */
    internal fun getTutorialCardPosition(cardWidth: Float, cardHeight: Float): Vector2 {
        if (!isTouch) return Vector2(bottomUnitTable.x + bottomUnitTable.width + 10f, 5f)
        val safeArea = safeAreaBoundsInWorld()
        val buttons = techPolicyAndDiplomacy
        // With room for the close button, which sticks out on top
        return if (stage.width > stage.height)
            Vector2(maxOf(safeArea.x, buttons.x + buttons.width) + 8f, topBar.y - cardHeight - 24f)
        else Vector2(safeArea.x + 4f, minOf(buttons.y, topBar.y) - cardHeight - 24f)
    }

    /** How wide that place is: up to the notification icons */
    internal fun getTutorialCardWidth(): Float {
        val safeArea = safeAreaBoundsInWorld()
        val left = if (stage.width > stage.height) techPolicyAndDiplomacy.x + techPolicyAndDiplomacy.width + 8f
            else safeArea.x + 4f
        return (safeArea.x + safeArea.width - NotificationColumn.rowHeight - 20f - left).coerceIn(300f, 640f)
    }

    /** Whether [area] lies over the unit or city the player has selected */
    internal fun coversSelection(area: Rectangle): Boolean {
        val unit = bottomUnitTable.selectedUnit?.getUnit()
        val tile = unit?.currentTile
            ?: bottomUnitTable.selectedCity?.getCenterTile()?.let { gameInfo.tileMap[it.position()] } ?: return false
        // In 3D the flag shows where the unit is: a tile group there is placed for its labels, above the figure
        unit?.let { mapHolder.map3d?.unitArea(it.id) }?.let { return it.overlaps(area) }
        val group = mapHolder.tileGroups.entries.firstOrNull { it.key.position() == tile.position }?.value ?: return false
        val from = group.localToStageCoordinates(Vector2(0f, 0f))
        val to = group.localToStageCoordinates(Vector2(group.width, group.height))
        return area.overlaps(Rectangle(from.x, from.y, to.x - from.x, to.y - from.y))
    }

    /** Each turn starts on the first unit that needs orders. Once per turn, so a rebuilt screen keeps the selection */
    private fun selectFirstDueUnit(isOpening: Boolean) {
        val turn = "${gameInfo.gameId}/${gameInfo.turns}/${viewingCiv.civID}"
        if (!canChangeState || UncivGame.Current.lastUnitSelectionTurn == turn) return
        UncivGame.Current.lastUnitSelectionTurn = turn
        if (isTouch && gameInfo.turns > 0) TurnRibbon.show(this)
        if (!viewingCiv.units.getDueUnits().any()) return
        // Nothing has been seen yet, so there is nothing to leave behind: the view begins there, and only that part of the map has to be built
        if (isOpening) {
            switchToNextUnit(resetDue = false, isAtOnce = true)
            return
        }
        // In 3D the others' fights are played back first, where the camera is now
        if (mapHolder.map3d != null) cycleUnitWhenSeen(isSkippingUnit = false) else switchToNextUnit(resetDue = false)
    }

    /** Highest free y coordinate for a toast: below the top bar, the tutorial banner and, on touch, the chip row */
    internal fun getToastTop(): Float {
        val top = if (tutorialTaskTable.isVisible) tutorialTaskTable.y else topBar.getYForTutorialTask()
        return (if (isTouch) minOf(top, techPolicyAndDiplomacy.y) else top) - 5f
    }

    private fun getCurrentTutorialTask(): Event? {
        if (!game.settings.tutorialTasksCompleted.contains("Create a trade route")) {
            if (TutorialTaskChecks.hasTradeRoute(viewingCiv))
                game.settings.addCompletedTutorialTask("Create a trade route")
        }
        // Tapping a destination already counts, this also covers moves by Explore, Automate, Swap, etc.
        if (!game.settings.tutorialTasksCompleted.contains("Move unit")) {
            val hasMovedAUnit = viewingCiv.units.getCivUnits().any { unit ->
                unit.movementMemories.any { it.position != unit.currentTile.position }
            }
            if (hasMovedAUnit) game.settings.addCompletedTutorialTask("Move unit")
        }
        // However the research was chosen, there is nothing left to teach
        if (viewingCiv.tech.currentTechnology() != null && !game.settings.tutorialTasksCompleted.contains("Pick technology"))
            game.settings.addCompletedTutorialTask("Pick technology")
        val stateForConditionals = viewingCiv.state
        return gameInfo.ruleset.events.values.firstOrNull {
            it.presentation == Event.Presentation.Floating &&
                it.isAvailable(stateForConditionals)
        }
    }

    private fun displayTutorialsOnUpdate() {

        // The leader speaks first, before anything can be done. The welcome to the game waits for that.
        if (viewingCiv.popupAlerts.none { it.type == AlertType.StartIntro } && !FirstTimeTips.isLateGame(gameInfo.gameId, gameInfo.turns))
            displayTutorial(TutorialTrigger.Introduction)
        for (tutorial in TutorialController.takeDeferred()) displayTutorial(tutorial)

        val isCityToStorm = {
            viewingCiv.diplomacy.values.asSequence()
                    .filter { it.diplomaticStatus == DiplomaticStatus.War }
                    .map { it.otherCiv } // we're now lazily enumerating over CivilizationInfo's we're at war with
                    .flatMap { it.cities.asSequence() } // ... all *their* cities
                    .filter { it.health == 1 } // ... those ripe for conquering
                    .flatMap { it.getCenterTile().getTilesInDistance(2) }
                    // ... all tiles around those in range of an average melee unit
                    // -> and now we look for a unit that could do the conquering because it's ours
                    //    no matter whether civilian, air or ranged, tell user he needs melee
                    .any { it.getUnits().any { unit -> unit.civ == viewingCiv } }
        }
        tip(TutorialTrigger.EnemyCityNeedsConqueringWithMeleeUnit, isCityToStorm)
        dropStaleTip(TutorialTrigger.EnemyCityNeedsConqueringWithMeleeUnit, isCityToStorm)
        tip(TutorialTrigger.AfterConquering) { viewingCiv.cities.any { it.hasJustBeenConquered } }

        tip(TutorialTrigger.InjuredUnits) { gameInfo.getCurrentPlayerCivilization().units.getCivUnits().any { it.health < 100 } }

        tip(TutorialTrigger.Workers) {
            gameInfo.getCurrentPlayerCivilization().units.getCivUnits().any {
                it.cache.hasUniqueToBuildImprovements && it.isCivilian() && !it.isGreatPerson()
            }
        }
    }

    /** Phones: a task is told in passing and read from the menu, the map keeps its room */
    private val isTutorialToast get() = isTouch && Display.isPhoneSized() && game.settings.tutorialTasksAsToast

    /** The beginner's task that is open while it has no banner, for the menu */
    internal var openTutorialTask: Event? = null
        private set
    private var taskToAnnounce: Event? = null
    private var announceWait = 0f

    private fun setOpenTutorialTask(task: Event?) {
        openTutorialTask = task
        taskToAnnounce = task?.takeIf { it.name !in game.settings.tutorialTasksAnnounced }
        topBar.showTaskDot(task != null)
    }

    /** Once per task, when nothing has covered the map for a moment: tips come up just after the screen */
    private fun announceTutorialTask(delta: Float) {
        val task = taskToAnnounce ?: return
        val isBeforeWelcome = TutorialTrigger.Introduction.name !in game.settings.tutorialsShown
            && !FirstTimeTips.isLateGame(gameInfo.gameId, gameInfo.turns)
        if (!uiEnabled || isBeforeWelcome || hasOpenPopups() || stage.actors.any { it is TutorialCard || it is AlertToast }) {
            announceWait = 0f
            return
        }
        // Capped, as the first frame after a long load would be the whole wait
        announceWait += minOf(delta, 0.1f)
        if (announceWait < 1.2f) return Gdx.graphics.requestRendering()
        taskToAnnounce = null
        announceWait = 0f
        game.settings.tutorialTasksAnnounced.add(task.name)
        game.settings.save()
        val lines = TouchWording.reword(task.civilopediaText).map { it.text }.filter { it.isNotEmpty() }
        // The arrows are drawn in white, which the paper of a toast does not show
        ToastPopup((lines + "Find it again in the menu").joinToString("\n") { it.tr().replace(Fonts.rightArrow, '›') }, this, 5000)
    }

    private fun displayTutorialTaskOnUpdate() {
        fun setInvisible() {
            setOpenTutorialTask(null)
            hasTask = false
            tutorialTaskTable.isVisible = false
            tutorialTaskTable.clearChildren() // not clear(), that would remove the tap listener
            tutorialTaskTableHash = 0
        }
        // Beginner's tasks too: whoever is three hundred turns in has moved a unit
        if (!game.settings.showTutorials || viewingCiv.isDefeated() || FirstTimeTips.isLateGame(gameInfo.gameId, gameInfo.turns)) return setInvisible()
        val tutorialTask = getCurrentTutorialTask() ?: return setInvisible()
        if (isTutorialToast) {
            setInvisible()
            setOpenTutorialTask(tutorialTask)
            return
        }

        // On touch devices the collapsed button is a chip, which brings its own background
        tutorialTaskTable.background =
            if (isTouch && UncivGame.Current.isTutorialTaskCollapsed) null else tutorialTaskBackground
        if (!UncivGame.Current.isTutorialTaskCollapsed) {
            val hash = tutorialTask.hashCode()  // Default implementation is OK - we see the same instance or not
            if (hash != tutorialTaskTableHash) {
                // In landscape the banner keeps to the right half: the selected unit is in the middle
                val textWidth = if (isBannerAtSide()) stage.width * 0.27f else null
                val renderEvent = RenderEvent(tutorialTask, this, textWidth = textWidth) {
                    shouldUpdate = true
                }
                if (!renderEvent.isValid) return setInvisible()
                tutorialTaskTable.clearChildren()
                // Tapping anywhere on the banner collapses it, this chevron says so.
                // It goes on the left: the right edge can end up under the "Cycle" button.
                val collapseHint = ImageGetter.getImage("OtherIcons/ArrowRight")
                collapseHint.setSize(24f, 24f)
                collapseHint.setOrigin(Align.center)
                collapseHint.rotation = 90f
                tutorialTaskTable.add(collapseHint).size(24f).padLeft(12f)
                tutorialTaskTable.add(renderEvent).pad(10f)
                tutorialTaskTableHash = hash
                if (isTouch) {
                    tutorialTaskTable.pack()
                    // No action of its own: the tap goes on to the banner, which collapses
                    addRoundCloseButton(tutorialTaskTable) {}
                }
            }
            UncivGame.Current.lastReadTutorialTask = tutorialTask.name
        } else {
            tutorialTaskTable.clearChildren()
            val icon = ImageGetter.getImage("OtherIcons/HiddenTutorialTask")
            // Stay out of the way once collapsed, only hint that there is something new
            val isNew = UncivGame.Current.lastReadTutorialTask != tutorialTask.name
            if (isTouch) {
                icon.setSize(30f, 30f)
                // One name for one button. That there is something new shows in its icon.
                if (isNew) icon.color = skinStrings.getNamedColor("brass-200", Color.GOLD)
                tutorialTaskTable.add(
                    if (game.settings.compactShortcutButtons) HudIcon(icon) else HudChip(icon, "Tutorial")
                )
            } else {
                tutorialTaskTable.add(icon).size(36f).pad(10f) // big enough to tap
                if (isNew) tutorialTaskTable.add("New step".toLabel(Color.YELLOW)).padRight(10f)
            }
            tutorialTaskTableHash = 0
        }
        tutorialTaskTable.pack()
        positionTutorialTask()
        hasTask = true
        tutorialTaskTable.isVisible = true
    }

    fun setSelectedCiv(civ: Civilization) {
        // Views only pass on what the game says, so the same one goes on being right. Another would mean another view for every tile, with every update.
        if (civ === selectedCiv) return
        selectedCiv = civ
        selectedGameView = GameView(gameInfo, civ, viewingCiv.isSpectator())
    }

    private fun updateSelectedCiv() {
        setSelectedCiv(when {
            bottomUnitTable.selectedUnit != null -> bottomUnitTable.selectedUnit!!.civ().getCiv()
            bottomUnitTable.selectedCity != null -> bottomUnitTable.selectedCity!!.owningCiv().getCiv()
            else -> viewingCiv
        })
    }

    class RestoreState(
        mapHolder: WorldMapHolder,
        val selectedCivName: String,
        val viewingCivName: String,
        val fogOfWar: Boolean
    ) {
        val zoom = mapHolder.scaleX
        val scrollX = mapHolder.scrollX
        val scrollY = mapHolder.scrollY
    }
    
    @Readonly
    fun getRestoreState(): RestoreState {
        return RestoreState(mapHolder, selectedCiv.civID, viewingCiv.civID, fogOfWar)
    }

    private fun restore(restoreState: RestoreState) {

        // This is not the case if you have a multiplayer game where you play as 2 civs
        if (viewingCiv.civID == restoreState.viewingCivName) {
            mapHolder.zoom(restoreState.zoom)
            mapHolder.scrollX = restoreState.scrollX
            mapHolder.scrollY = restoreState.scrollY
            mapHolder.updateVisualScroll()
            // The next player on the same device must not go on with the eyes of the one before
            setSelectedCiv(gameInfo.getCivilization(restoreState.selectedCivName))
            fogOfWar = restoreState.fogOfWar
        }
    }

    /** Notes where the player looks, so that loading this game goes on there and not at the capital */
    fun rememberView() {
        gameInfo.lastViewCivID = viewingCiv.civID
        gameInfo.lastViewPosition = mapHolder.getCenterPosition()
        gameInfo.lastViewUnitID = bottomUnitTable.selectedUnit?.getUnit()?.id ?: -1
    }

    /** @return `true` if there was a remembered view of the current player */
    private fun restoreLastView(): Boolean {
        val position = gameInfo.lastViewPosition ?: return false
        if (gameInfo.lastViewCivID != viewingCiv.civID || viewingCiv.isSpectator()) return false
        val unit = viewingCiv.units.getUnitById(gameInfo.lastViewUnitID)
        // Selecting centers on the unit, so the camera goes last
        if (unit != null) selectUnitById(unit.id)
        // The view only: what is ringed stays what the panel is about, the unit picked up again or the capital
        return mapHolder.setCenterPosition(position, immediately = true, selectUnit = false, markTile = false)
    }

    private suspend fun requestMultiplayerAuthentication(
        multiplayerServer: MultiplayerServer,
    ): Boolean {
        val authResult = CompletableDeferred<Boolean>()
        withGLContext {
            AuthPopup(this@WorldScreen, multiplayerServer, authResult::complete).open(true)
        }
        return authResult.await()
    }

    private suspend fun markTurnUploadUnconfirmed(
        message: String,
        exception: Exception? = null,
        reason: TurnUploadUnconfirmedReason = TurnUploadUnconfirmedReason.UploadFailed,
    ) {
        withGLContext {
            pendingTurnUploadState.markUnconfirmed(reason)
            failedUpload = true
            shouldUpdate = true
            Popup(this@WorldScreen).apply {
                addGoodSizedLabel(message).row()
                if (exception != null) {
                    addButton("Copy to clipboard") {
                        Gdx.app.clipboard.contents = exception.stackTraceToString()
                    }
                }
                addCloseButton()
                open()
            }
        }
    }

    /** Called on the GL thread when the app returns to the foreground. */
    internal fun resumeMultiplayerUploadState() {
        if (pendingTurnUploadState.unconfirmedReason == null) return
        failedUpload = true
        isPlayersTurn = false
        shouldUpdate = true
    }

    private suspend fun uploadPendingTurn(gameInfo: GameInfo, previewOnly: Boolean = false): Boolean {
        if (!isActiveWorldScreen()) {
            pendingTurnUploadState.ensureUnconfirmed(TurnUploadUnconfirmedReason.UploadFailed)
            return false
        }
        val multiplayerServer = game.onlineMultiplayer
            .serverFor(gameInfo.gameParameters.multiplayerServerUrl)
        while (true) {
            if (!isActiveWorldScreen()) {
                pendingTurnUploadState.ensureUnconfirmed(TurnUploadUnconfirmedReason.UploadFailed)
                return false
            }
            var backgroundTaskExpired = false
            val needsAuthentication = try {
                val backgroundTask = game.beginMultiplayerUploadBackgroundTask {
                    pendingTurnUploadState.markBackgroundTaskExpired()
                }
                try {
                    if (backgroundTask?.isExpired == true) {
                        backgroundTaskExpired = true
                        false
                    } else try {
                        game.onlineMultiplayer.withTurnUploadContinuation {
                            if (previewOnly) game.onlineMultiplayer.updateGamePreview(gameInfo)
                            else game.onlineMultiplayer.updateGame(gameInfo)
                        }
                        false
                    } catch (_: MultiplayerAuthException) {
                        true
                    }
                } finally {
                    backgroundTaskExpired = backgroundTask?.isExpired == true
                    backgroundTask?.finish()
                }
            } catch (ex: CancellationException) {
                throw ex
            } catch (ex: Exception) {
                val message = if (backgroundTaskExpired) {
                    "Turn upload is unconfirmed because its background time expired. Retry after returning to the game."
                } else if (ex is FileStorageRateLimitReached) {
                    "Server limit reached! Please wait for [${ex.limitRemainingSeconds}] seconds before retrying."
                } else {
                    "Turn upload is unconfirmed. Reason: [${multiplayerUploadFailureReason(ex)}]"
                }
                markTurnUploadUnconfirmed(
                    message,
                    ex,
                    if (backgroundTaskExpired) TurnUploadUnconfirmedReason.BackgroundTaskExpired
                    else TurnUploadUnconfirmedReason.UploadFailed,
                )
                return false
            }

            if (backgroundTaskExpired) {
                markTurnUploadUnconfirmed(
                    "Turn upload is unconfirmed because its background time expired. Retry after returning to the game.",
                    reason = TurnUploadUnconfirmedReason.BackgroundTaskExpired,
                )
                return false
            }
            if (!needsAuthentication) return true

            val authenticationSucceeded = try {
                requestMultiplayerAuthentication(multiplayerServer)
            } catch (ex: Exception) {
                markTurnUploadUnconfirmed("Could not open authentication. The turn upload is unconfirmed.", ex)
                return false
            }
            if (!authenticationSucceeded) {
                markTurnUploadUnconfirmed(
                    "Authentication was cancelled. The turn upload is unconfirmed.",
                    reason = TurnUploadUnconfirmedReason.AuthenticationCancelled,
                )
                return false
            }
        }
    }

    private suspend fun resolvePendingTurnBeforeRetry(): PendingTurnUploadResolution? {
        val pendingTurn = pendingTurnUploadState.get() ?: return null
        val multiplayerServer = game.onlineMultiplayer
            .serverFor(pendingTurn.pendingGame.gameParameters.multiplayerServerUrl)
        while (true) {
            try {
                val serverGame = multiplayerServer
                    .tryDownloadVerifiedGame(pendingTurn.pendingGame.gameId)
                val serverPreview = multiplayerServer
                    .let { server ->
                        try {
                            server.tryDownloadGamePreview(pendingTurn.pendingGame.gameId)
                        } catch (_: MultiplayerFileNotFoundException) {
                            null
                        } catch (ex: MultiplayerAuthException) {
                            throw ex
                        } catch (ex: CancellationException) {
                            throw ex
                        } catch (_: Exception) {
                            // The strictly verified full game is authoritative. A missing, malformed,
                            // or unreadable preview can be repaired idempotently from that full game.
                            null
                        }
                    }
                return pendingTurn.resolve(
                    serverGame,
                    serverPreview,
                    checksumVerifiedBeforeSourceStamping = true,
                )
            } catch (_: MultiplayerAuthException) {
                val authenticationSucceeded = try {
                    requestMultiplayerAuthentication(multiplayerServer)
                } catch (ex: Exception) {
                    markTurnUploadUnconfirmed("Could not open authentication. The turn upload is unconfirmed.", ex)
                    return null
                }
                if (!authenticationSucceeded) {
                    markTurnUploadUnconfirmed(
                        "Authentication was cancelled. The turn upload is unconfirmed.",
                        reason = TurnUploadUnconfirmedReason.AuthenticationCancelled,
                    )
                    return null
                }
            } catch (_: MultiplayerFileNotFoundException) {
                if (pendingTurn.isCreationIntent) return PendingTurnUploadResolution.RetryUpload
                markTurnUploadUnconfirmed(
                    "The server no longer has the game. The pending turn was kept and was not uploaded."
                )
                return null
            } catch (ex: CancellationException) {
                throw ex
            } catch (ex: Exception) {
                markTurnUploadUnconfirmed(
                    "Could not confirm the previous turn upload. Reason: [${multiplayerUploadFailureReason(ex)}]",
                    ex,
                )
                return null
            }
        }
    }

    fun nextTurn(fromAutoPlay: Boolean = false) {
        if (!isActiveWorldScreen()) return
        val autoPlayAuthorized = fromAutoPlay && autoPlay.consumeTurnEndAuthorization()
        if (!isPlayersTurn && !failedUpload && !autoPlayAuthorized) return
        if (!pendingTurnUploadState.tryStartTurnProcessing()) return
        if (autoPlayAuthorized) UncivGame.Current.returnView.forget()
        else UncivGame.Current.returnView.remember(gameInfo.gameId, gameInfo.turns, mapHolder.getCenterPosition())
        // A city left selected would have its strength panel come up unasked in the new turn
        if (isTouch && bottomUnitTable.selectedCity != null) {
            bottomUnitTable.selectUnit()
            mapHolder.selectedTile = null
        }
        isPlayersTurn = false
        shouldUpdate = true
        val progressBar = try {
            NextTurnProgress(nextTurnButton).also { it.start(this) }
        } catch (ex: Throwable) {
            pendingTurnUploadState.finishTurnProcessing()
            throw ex
        }

        // on a separate thread so the user can explore their world while we're passing the turn
        val updateJob = try {
            Concurrency.runOnNonDaemonThreadPool("NextTurn") {
                debug("Next turn starting")
                val startTime = System.currentTimeMillis()
                val originalGameInfo = gameInfo
                val existingPendingTurn = pendingTurnUploadState.get()

                progressBar.increment()

                if (!isActiveWorldScreen()) return@runOnNonDaemonThreadPool

                if (pendingTurnUploadState.hasRecoveryFailure()) {
                    loadLatestMultiplayerState(replacePendingRecovery = true)
                    return@runOnNonDaemonThreadPool
                }

                fun computeNextTurn() = originalGameInfo.clone().apply {
                    setTransients()  // this can get expensive on large games, not the clone itself
                    nextTurn(progressBar, true)
                }
                // Only a game on a server keeps the turn to upload. That serializes all of it, twice over for the checksum
                // and the preview, which single player games have no use for: they are serialized once, by the autosave.
                val gameInfoClone = if (!originalGameInfo.gameParameters.isOnlineMultiplayer)
                    computeNextTurn().apply { checksum = ""; BenchmarkRun.current?.afterTurn?.invoke(this) }
                else try {
                    pendingTurnUploadState.getOrCreate(originalGameInfo) { computeNextTurn() }.pendingGame
                } catch (ex: PendingTurnPersistenceException) {
                    markTurnUploadUnconfirmed(ex.message, ex)
                    return@runOnNonDaemonThreadPool
                }
                if (!isActiveWorldScreen()) {
                    pendingTurnUploadState.ensureUnconfirmed(TurnUploadUnconfirmedReason.UploadFailed)
                    return@runOnNonDaemonThreadPool
                }

                if (originalGameInfo.gameParameters.isOnlineMultiplayer) {
                    if (existingPendingTurn != null) {
                        when (resolvePendingTurnBeforeRetry() ?: return@runOnNonDaemonThreadPool) {
                            PendingTurnUploadResolution.Confirmed -> Unit
                            PendingTurnUploadResolution.RetryUpload ->
                                if (!uploadPendingTurn(gameInfoClone)) return@runOnNonDaemonThreadPool
                            PendingTurnUploadResolution.RepairPreview ->
                                if (!uploadPendingTurn(gameInfoClone, previewOnly = true)) return@runOnNonDaemonThreadPool
                            PendingTurnUploadResolution.ServerChanged -> {
                                loadLatestMultiplayerState(replacePendingRecovery = true)
                                return@runOnNonDaemonThreadPool
                            }
                            PendingTurnUploadResolution.InvalidServerGame -> {
                                markTurnUploadUnconfirmed(
                                    "The server's full game could not be verified. " +
                                        "The pending turn was kept and was not uploaded."
                                )
                                return@runOnNonDaemonThreadPool
                            }
                        }
                    } else if (!uploadPendingTurn(gameInfoClone)) {
                        return@runOnNonDaemonThreadPool
                    }
                }

                if (game.gameInfo != originalGameInfo) // while this was turning we loaded another game
                    return@runOnNonDaemonThreadPool

                if (gameInfo.gameParameters.isOnlineMultiplayer) {
                    try {
                        game.onlineMultiplayer.persistGamePreviewLocally(gameInfoClone)
                        if (!game.files.autosaves.autoSave(gameInfoClone)) {
                            throw UncivShowableException("Could not persist the confirmed turn locally.")
                        }
                    } catch (ex: Exception) {
                        markTurnUploadUnconfirmed(
                            "The server confirmed the turn, but it could not be saved locally. Retry to recover safely.",
                            ex,
                        )
                        return@runOnNonDaemonThreadPool
                    }
                }

                pendingTurnUploadState.clear()
                failedUpload = false
                debug("Next turn took %sms", System.currentTimeMillis() - startTime)

                // Special case: when you are the only alive human player, the game will always be up to date
                if (gameInfo.gameParameters.isOnlineMultiplayer
                        && gameInfoClone.civilizations.count { it.isAlive() && it.playerType == PlayerType.Human } == 1) {
                    gameInfoClone.isUpToDate = true
                }

                progressBar.increment()

                startNewScreenJob(gameInfoClone, autoPlay)
            }
        } catch (ex: Throwable) {
            pendingTurnUploadState.finishTurnProcessing()
            throw ex
        }
        nextTurnUpdateJob = updateJob
        updateJob.invokeOnCompletion {
            // Crash-handling launchers may consume CancellationException and report normal
            // completion. A remaining pending turn is therefore itself the failure signal.
            pendingTurnUploadState.ensureUnconfirmed(TurnUploadUnconfirmedReason.UploadFailed)
            Concurrency.runOnGLThread("NextTurnFinished") {
                pendingTurnUploadState.finishTurnProcessing()
                // Expiration can race with resume(), and a failure repaint can race with this
                // completion. Re-read the durable state only after releasing the single-flight gate.
                val visibleWorldScreen = game.worldScreen ?: this@WorldScreen
                visibleWorldScreen.resumeMultiplayerUploadState()
                visibleWorldScreen.shouldUpdate = true
            }
        }
    }

    /** Selects [unitView] and brings it into view */
    internal fun selectUnit(unitView: MapUnitView) {
        mapHolder.clearMovementOffer()
        mapHolder.setCenterPosition(unitView.getUnit().currentTile.position, immediately = false, selectUnit = false)
        bottomUnitTable.selectUnit(unitView)
        selectionChanged()
    }

    /** Back from another screen */
    override fun resume() {
        super.resume()
        notificationColumn?.closeOpened()
    }

    // As long as the cards wait: getting ready for the next fight takes a while, and nothing changes meanwhile
    private val replayHold = ReplayHold(30_000)

    /** Whether messages should wait for the 3D map to finish showing a fight */
    internal fun isHoldingMessages() =
        replayHold.isHolding(mapHolder.map3d?.isReplaying == true, TimeUtils.millis(), mapHolder.map3d?.replayStep ?: 0,
            hasOpenPopups())

    /** Selects and shows our unit with [unitId], if there still is one */
    internal fun selectUnitById(unitId: Int) {
        val unit = viewingCiv.units.getCivUnits().firstOrNull { it.id == unitId } ?: return
        selectUnit(selectedGameView.getForeignMapUnitView(unit).tryGetMapUnitView() ?: return)
    }

    private var hadReplay = false
    private fun isStillShowing() = showingHold.isHolding(mapHolder.map3d?.isBusy == true, TimeUtils.millis(),
        mapHolder.map3d?.replayStep ?: 0, hasOpenPopups())

    /** Auto unit cycle: goes on to the next unit after [update] has shown what just happened, a discovery or what a
     *  great person did, and that was closed. Else the camera would be gone before it is seen. */
    internal fun cycleUnitWhenSeen(
        /** Whether the unit selected now is done for this turn. Not so when a turn begins. */
        isSkippingUnit: Boolean = true
    ) {
        isCycleSkippingUnit = isSkippingUnit
        isUnitCyclePending = true
        unitBeforeCycle = bottomUnitTable.selectedUnit?.id
        cityBeforeCycle = bottomUnitTable.selectedCity?.name
        shouldUpdate = true
    }

    /** Pulses the unit's action buttons, and says what the turn button does when held */
    internal fun pointOutUnitActions() {
        unitActions.clearActions()
        unitActions.color.a = 1f
        unitActions.addAction(Actions.repeat(3, Actions.sequence(Actions.alpha(0.2f, 0.22f), Actions.alpha(1f, 0.22f))))
        Gdx.graphics.requestRendering()
        if (stage.actors.none { it is ToastPopup })
            ToastPopup("Give the unit an order. To end the turn anyway, hold this button.", this)
    }

    /** After a card about a place the camera stays there, and the next unit is the one nearest to it */
    internal fun stayAt(place: HexCoord) {
        nextUnitNear = place
    }

    /** The player has moved the map: wherever they went, they stay */
    internal fun cancelPendingUnitCycle() {
        // The view moves away from what these are about
        if (tileInspectionCard.isVisible) tileInspectionCard.hide()
        notificationColumn?.closeOpened()
        UncivGame.Current.returnView.forget()
        isUnitCyclePending = false
    }

    /** Back to where the turn was ended from, see [ReturnView] */
    private fun returnToView() {
        val returnView = UncivGame.Current.returnView
        if (!returnView.isPending || !isPlayersTurn) return
        val place = returnView.take(gameInfo.gameId, gameInfo.turns, mapHolder.map3d?.isViewOnOwnOutcome == true) ?: return
        // The player has picked something up meanwhile: that is where they are
        if (bottomUnitTable.selectedUnit != null) return
        mapHolder.setCenterPosition(place, immediately = true, selectUnit = false, markTile = false)
    }

    /** The screen has been quiet for this long: no card, no fight left to show */
    private var quietSeconds = 0f

    private fun returnWhenQuiet(delta: Float) {
        if (!UncivGame.Current.returnView.isPending) return
        val isQuiet = !shouldUpdate && !isSelectionUpdateDue && isPlayersTurn && !hasOpenPopups() && !isAlertWaiting && !isStillShowing()
            && mapHolder.map3d?.hasUnseenReplay != true
        quietSeconds = if (isQuiet) quietSeconds + delta else 0f
        if (quietSeconds >= RETURN_AFTER_SECONDS) returnToView()
        else Gdx.graphics.requestRendering()
    }

    private fun cycleUnitIfPending() {
        // The same wait as for cards, so that the camera does not set off before a card takes it elsewhere
        if (!isUnitCyclePending || hasOpenPopups() || isStillShowing()) return
        isUnitCyclePending = false
        returnToView()
        // Unless the player has already gone on to something else
        val selected = bottomUnitTable.selectedUnit
        // A city may well have been selected from the start, as the capital is when a turn begins
        if (bottomUnitTable.selectedCity?.name == cityBeforeCycle && (selected == null || selected.id == unitBeforeCycle))
            if (isCycleSkippingUnit) return switchToNextUnit(resetDue = true)
        // A turn begins: the view is where the player left it, or where the last thing happened, and it stays there.
        // A unit is picked up if one needs orders close by, never one across the map.
        val anchor = (nextUnitNear ?: mapHolder.getCenterPosition() ?: return).let { gameInfo.tileMap[it] }
        val isNear = viewingCiv.units.getDueUnits().any { it.currentTile.aerialDistanceTo(anchor) <= NEAR_UNIT_TILES }
        if (isNear) {
            nextUnitNear = anchor.position
            switchToNextUnit(resetDue = false)
        } else {
            nextUnitNear = null
            bottomUnitTable.selectUnit()
            shouldUpdate = true
        }
    }

    /** See [DueUnitOrder]. [anchor] stands in for the view where one is given. */
    private fun nextUnitNearView(anchor: Tile?): MapUnit? {
        val from = anchor ?: mapHolder.getCenterPosition()?.let { gameInfo.tileMap[it] }
            ?: return viewingCiv.units.cycleThroughDueUnits(bottomUnitTable.selectedUnit?.getUnit())
        val turn = "${gameInfo.gameId}/${gameInfo.turns}/${viewingCiv.civID}"
        if (UncivGame.Current.dueUnitsSeenTurn != turn) {
            UncivGame.Current.dueUnitsSeenTurn = turn
            UncivGame.Current.dueUnitsSeen.clear()
        }
        return DueUnitOrder.next(viewingCiv, from, UncivGame.Current.dueUnitsSeen, bottomUnitTable.selectedUnit?.getUnit())
    }

    fun switchToNextUnit(resetDue: Boolean = true, isAtOnce: Boolean = false) {
        notificationColumn?.closeOpened()
        // Try to select something new if we already have the next pending unit selected.
        if (bottomUnitTable.selectedUnit != null && resetDue)
            bottomUnitTable.selectedUnit!!.getUnit().due = false
        mapHolder.clearMovementOffer()
        // With nothing selected there is no unit to go on from: the nearest to what is in view
        val near = (nextUnitNear ?: mapHolder.getCenterPosition().takeIf { bottomUnitTable.selectedUnit == null && !isAtOnce })
            ?.let { gameInfo.tileMap[it] }
        nextUnitNear = null
        val nextDueUnit = if (isTouch) nextUnitNearView(near)
            else near?.let { anchor -> viewingCiv.units.getDueUnits().minByOrNull { it.currentTile.aerialDistanceTo(anchor) } }
                ?: viewingCiv.units.cycleThroughDueUnits(bottomUnitTable.selectedUnit?.getUnit())
        if (nextDueUnit != null) {
            mapHolder.setCenterPosition(
                nextDueUnit.currentTile.position,
                immediately = isAtOnce,
                selectUnit = false
            )
            bottomUnitTable.selectUnit(selectedGameView.getForeignMapUnitView(nextDueUnit).tryGetMapUnitView()!!)
        } else {
            mapHolder.removeAction(mapHolder.blinkAction)
            mapHolder.selectedTile = null
            bottomUnitTable.selectUnit()
        }
        selectionChanged()
    }
    
    @Readonly
    internal fun isNextTurnUpdateRunning(): Boolean {
        return pendingTurnUploadState.isTurnProcessing()
    }

    @Readonly
    private fun isActiveWorldScreen() = game.gameInfo === gameInfo && game.worldScreen === this

    private fun updateGameplayButtons() {
        nextTurnButton.update()

        updateAutoPlayStatusButton()
        updateMultiplayerStatusButton()

        if (isTouch) turnCluster.update()
        statusButtons.update(false)
        val safeArea = safeAreaBoundsInWorld()
        val maxWidth = safeArea.width - techPolicyAndDiplomacy.width - 25f
        if(statusButtons.width > maxWidth) {
            statusButtons.update(true)
        }
        statusButtons.setPosition(safeArea.x + safeArea.width - statusButtons.width - 10f,
            topBar.y - statusButtons.height - 10f)

        // Update chat button position to always be below techPolicyAndDiplomacy
        chatButton.updatePosition()
    }

    private fun updateAutoPlayStatusButton() {
        if (statusButtons.autoPlayStatusButton == null) {
            if (game.settings.autoPlay.showAutoPlayButton)
                statusButtons.autoPlayStatusButton = AutoPlayStatusButton(this, nextTurnButton)
        } else {
            if (!game.settings.autoPlay.showAutoPlayButton) {
                statusButtons.autoPlayStatusButton = null
                autoPlay.stopAutoPlay()
            }
        }
    }

    private fun updateMultiplayerStatusButton() {
        val multiplayer = game.onlineMultiplayerOrNull
        if (multiplayer == null) {
            statusButtons.multiplayerStatusButton = null
            return
        }

        if (gameInfo.gameParameters.isOnlineMultiplayer || game.settings.multiplayer.statusButtonInSinglePlayer) {
            if (statusButtons.multiplayerStatusButton != null) return
            statusButtons.multiplayerStatusButton = MultiplayerStatusButton(this,
                multiplayer.multiplayerFiles.getGameByGameId(
                    gameInfo.gameId,
                    gameInfo.gameParameters.multiplayerServerUrl,
                ))
        } else {
            if (statusButtons.multiplayerStatusButton == null) return
            statusButtons.multiplayerStatusButton = null
        }
    }


    private var resizeDeferTimer: Timer? = null
    /** The device was turned while a popup was open */
    private var isRebuildDue = false

    override fun resize(width: Int, height: Int) {
        if (Gdx.app.type == com.badlogic.gdx.Application.ApplicationType.iOS) {
            if (!hasSafeAreaChanged(width, height)) return
            val isTurned = isTurned(width, height)
            val options = activePopup as? OptionsPopup
            super.resize(width, height)
            // Much is laid out once for the way the device is held: the screen is made anew, as on other platforms.
            // Another popup would be lost with it, so then only once that is closed
            if (isTurned && options != null) {
                val page = options.activePage
                options.close()
                return startNewScreenJob(gameInfo, autoPlay, true, page, TurnedScreenState(this))
            }
            if (isTurned && activePopup == null) return startNewScreenJob(gameInfo, autoPlay, true, carried = TurnedScreenState(this))
            if (isTurned) isRebuildDue = true
            mapHolder.resizeViewport((stage.viewport as com.unciv.ui.screens.basescreen.SafeAreaViewport).drawingBounds)
            mapHolder.reloadMaxZoom()
            mapHolder.zoom(mapHolder.scaleX)
            notificationsScroll.width = stage.width / 2
            positionMinimap()
            battleTable.width = stage.width / 3
            battleTable.x = stage.width / 3
            bottomUnitTable.shouldUpdate = true
            shouldUpdate = true
            return
        }
        resizeDeferTimer?.cancel()
        if (resizeDeferTimer == null && !hasSafeAreaChanged(width, height)) return
        // Read here, not on the timer's thread
        val carried = TurnedScreenState(this)
        resizeDeferTimer = timer("Resize", daemon = true, 500L, Long.MAX_VALUE) {
            resizeDeferTimer?.cancel()
            resizeDeferTimer = null
            startNewScreenJob(gameInfo, autoPlay, true, (activePopup as? OptionsPopup)?.activePage, carried) // start over
        }
    }

    override fun coversWindow() = mapHolder.map3d?.coversWindow == true

    override fun render(delta: Float) {
        //  This is so that updates happen in the MAIN THREAD, where there is a GL Context,
        //    otherwise images will not load properly!
        // The panels do not tell what a bomb has done before it is there; going off asks for this update again
        if ((shouldUpdate || isSelectionUpdateDue) && resizeDeferTimer == null && mapHolder.map3d?.isBombInFlight != true) {
            val isSelectionOnly = !shouldUpdate
            shouldUpdate = false
            isSelectionUpdateDue = false

            // Since updating the worldscreen can take a long time, *especially* the first time, we disable input processing to avoid ANRs
            Gdx.input.inputProcessor = null
            FrameMeter.note(if (isSelectionOnly) "selection updated" else "world screen updated")
            update(isSelectionOnly)
            showTutorialsOnNextTurn()
            if (Gdx.input.inputProcessor == null) // Update may have replaced the worldscreen with a GreatPersonPickerScreen etc, so the input would already be set
                Gdx.input.inputProcessor = stage
        }

        if (isRebuildDue && activePopup == null) {
            isRebuildDue = false
            startNewScreenJob(gameInfo, autoPlay, true, carried = TurnedScreenState(this))
        }

        showTaskBanner()
        announceTutorialTask(delta)
        super.render(delta)
        placePlates()
        // Behind a card the replay stands still, which the limits of the holds must not count
        if (mapHolder.map3d?.hasUnseenReplay == true && hasOpenPopups()) {
            isStillShowing()
            isHoldingMessages()
        }
        // Nothing else asks for an update when a replay ends
        if (!shouldUpdate && isAlertWaiting && !hasOpenPopups() && !isStillShowing()) shouldUpdate = true
        if (!shouldUpdate && isUnitCyclePending) cycleUnitIfPending()
        returnWhenQuiet(delta)
        // The turn button offers to skip a replay for as long as there is one
        val hasReplay = mapHolder.map3d?.hasUnseenReplay == true
        if (hasReplay != hadReplay) {
            hadReplay = hasReplay
            shouldUpdate = true
        }
    }


    /** A first-time tip, unless what it is about is old news in this game, see [FirstTimeTips] */
    private fun tip(trigger: TutorialTrigger, test: () -> Boolean = { true }) {
        if (FirstTimeTips.isNews(gameInfo.gameId, gameInfo.turns, trigger, test)) displayTutorial(trigger, test)
    }

    /** A card about something that can be done goes away when that has been done */
    private fun dropStaleTip(trigger: TutorialTrigger, test: () -> Boolean) {
        val card = stage.actors.firstOrNull { it is TutorialCard && it.name == Constants.tutorialPopupNamePrefix + trigger.name } ?: return
        if (!test()) (card as TutorialCard).dismiss()
    }

    private fun showTutorialsOnNextTurn() {
        if (!game.settings.showTutorials || autoPlay.isAutoPlaying()) return
        tip(TutorialTrigger.SlowStart)
        tip(TutorialTrigger.CityExpansion) { viewingCiv.cities.any { it.expansion.tilesClaimed() > 0 } }
        tip(TutorialTrigger.BarbarianEncountered) { viewingCiv.viewableTiles.any { it.getUnits().any { unit -> unit.civ.isBarbarian } } }
        tip(TutorialTrigger.RoadsAndRailroads) { viewingCiv.cities.size > 2 }
        tip(TutorialTrigger.Happiness) { viewingCiv.getHappiness() < 5 }
        tip(TutorialTrigger.Unhappiness) { viewingCiv.getHappiness() < 0 }
        tip(TutorialTrigger.GoldenAge) { viewingCiv.goldenAges.isGoldenAge() }
        tip(TutorialTrigger.IdleUnits) { gameInfo.turns >= 50 && game.settings.checkForDueUnits }
        tip(TutorialTrigger.ContactMe) { gameInfo.turns >= 100 }
        val resources = viewingCiv.detailedCivResources.asSequence().filter { it.origin == "All" }  // Avoid full list copy
        tip(TutorialTrigger.LuxuryResource) { resources.any { it.resource.resourceType == ResourceType.Luxury } }
        tip(TutorialTrigger.StrategicResource) { resources.any { it.resource.resourceType == ResourceType.Strategic } }
        tip(TutorialTrigger.EnemyCity) {
            viewingCiv.getKnownCivs().filter { viewingCiv.isAtWarWith(it) }
                    .flatMap { it.cities.asSequence() }.any { viewingCiv.hasExplored(it.getCenterTile()) }
        }
        tip(TutorialTrigger.Embarking) { viewingCiv.hasUnique(UniqueType.LandUnitEmbarkation) }
        tip(TutorialTrigger.NaturalWonders) { viewingCiv.naturalWonders.size > 0 }
        tip(TutorialTrigger.WeLoveTheKingDay) { viewingCiv.cities.any { it.demandedResource != "" } }
    }

    private fun backButtonAndESCHandler() {
        if (minimapWrapper.isOpen) return minimapWrapper.close()

        // Deselect Unit
        if (bottomUnitTable.selectedUnit != null) {
            bottomUnitTable.selectUnit()
            selectionChanged()
            return
        }

        // Deselect city
        if (bottomUnitTable.selectedCity != null) {
            bottomUnitTable.selectUnit()
            selectionChanged()
            return
        }

        if (bottomUnitTable.selectedSpy != null) {
            bottomUnitTable.selectSpy(null)
            shouldUpdate = true
            return
        }

        game.popScreen()
    }

    fun autoSave() {
        waitingForAutosave = true
        shouldUpdate = true
        UncivGame.Current.files.autosaves.requestAutoSave(gameInfo, true).invokeOnCompletion {
            // only enable the user to next turn once we've saved the current one
            waitingForAutosave = false
            shouldUpdate = true
        }
    }
}

/** This exists so that no reference to the current world screen remains, so the old world screen can get garbage collected during [UncivGame.loadGame]. */
private fun startNewScreenJob(gameInfo: GameInfo, autoPlay: AutoPlay, autosaveDisabled: Boolean = false,
                              optionsPage: OptionsPopupPages? = null, carried: TurnedScreenState? = null) {
    Concurrency.run {
        val newWorldScreen = try {
            UncivGame.Current.loadGame(gameInfo, autoPlay)
        } catch (notAPlayer: UncivShowableException) {
            val (message) = LoadGameScreen.getLoadExceptionMessage(notAPlayer)
            withGLContext {
                UncivGame.Current.goToMainMenu { mainMenu -> ToastPopup(message, mainMenu) }
            }
            return@run
        } catch (_: OutOfMemoryError) {
            withGLContext {
                UncivGame.Current.goToMainMenu { mainMenu -> ToastPopup("Not enough memory on phone to load game!", mainMenu) }
            }
            return@run
        }

        if (carried != null) withGLContext { carried.applyTo(newWorldScreen) }

        if (optionsPage != null) withGLContext { newWorldScreen.openOptionsPopup(optionsPage) }

        val shouldAutoSave = !autosaveDisabled
                && gameInfo.turns % UncivGame.Current.settings.turnsBetweenAutosaves == 0
        if (shouldAutoSave) {
            newWorldScreen.autoSave()
        }
    }
}
