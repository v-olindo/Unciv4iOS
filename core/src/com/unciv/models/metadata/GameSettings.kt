package com.unciv.models.metadata

import com.badlogic.gdx.Application.ApplicationType
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.Base64Coder
import com.unciv.GUI
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.UncivShowableException
import com.unciv.logic.multiplayer.FriendList
import com.unciv.logic.multiplayer.chat.ChatWebSocket
import com.unciv.models.UncivSound
import com.unciv.models.metadata.GameSettings.WindowState.Companion.minimumHeight
import com.unciv.models.metadata.GameSettings.WindowState.Companion.minimumWidth
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.FontFamilyData
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBindings
import com.unciv.ui.screens.worldscreen.NotificationsScroll
import com.unciv.ui.screens.worldscreen.moments.MomentSetting
import com.unciv.utils.Display
import com.unciv.utils.Log
import com.unciv.utils.ScreenOrientation
import yairm210.purity.annotations.Readonly
import java.text.Collator
import java.text.NumberFormat
import org.threeten.bp.Duration
import java.util.Locale

/** Settings that apply across all games, stored in GameSettings.json */
class GameSettings {
    // This should group and order fields into regions by their Tab in OptionsPopup
    //// 4-slash comments correspond to "section" headers within an Options Tab

    //region 1: Display

    //// Screen
    var screenSize: ScreenSize = ScreenSize.Small
    /** Orientation for mobile platforms */
    var displayOrientation = ScreenOrientation.Landscape
    var iosUseDisplayCutout = true
    var screenMode = 0
    /** Allows panning the map by moving the pointer to the screen edges */
    var mapAutoScroll = false
    /** How fast the map pans using keyboard or with [mapAutoScroll] and mouse */
    var mapPanningSpeed = 6f

    //// Graphics
    var tileSet: String = Constants.defaultTileset
    var unitSet: String? = Constants.defaultUnitset
    var skin: String = Constants.defaultSkin

    //// UI
    /** NotificationScroll on Word Screen visibility control - mapped to [NotificationsScroll.UserSetting] enum */
    // Defaulting this to "" - and implement the fallback only in NotificationsScroll leads to Options popup and actual effect being in disagreement!
    var notificationScroll: String = NotificationsScroll.UserSetting.default().name
    var showMinimap = true
    var showTutorials = true
    // There have no UI other than the "Reset tutorials" button:
    var tutorialsShown = HashSet<String>()
    var tutorialTasksCompleted = HashSet<String>()

    enum class LongPressIndicatorSetting {
        Default, Off, On, Debug; // Debug only offered on Debug page of Options
        /** Android defaults to off - Desktop defaults to on.
         * Manually setting it once turns it into "On" or "Off" properly */
        fun toBoolean() = this == On || Gdx.app.type == ApplicationType.Desktop && this == Default
        companion object {
            fun of(bool: Boolean) = if (bool) On else Off
        }
    }
    var showLongPressIndicators = LongPressIndicatorSetting.Default

    var showZoomButtons = false
    /** Use the upstream tech and policy pickers instead of those described in docs/ios-port/Tech-tree.md */
    var classicPickerScreens = false
    /** The flat icons of upstream for gold, science and the like, instead of those described in docs/ios-port/Stat-icons.md */
    var classicStatIcons = false
    /** How to celebrate milestones, see docs/ios-port/Reward-moments.md */
    var rewardMoments = MomentSetting.Full
    /** Vibration on phones, for moments and the turn button */
    var haptics = true
    var forbidPopupClickBehindToClose = false
    var useCirclesToIndicateMovableTiles = false
    /** Size of automatic display of UnitSet art in Civilopedia - 0 to disable */
    var pediaUnitArtSize = 0f

    //// Visual Hints
    var showUnitMovements = false
    var showSettlersSuggestedCityLocations = true
    var showTileYields = false
    /** The city screen as upstream has it, instead of the one in `ui/screens/cityscreen/panels` */
    var useClassicCityScreen = false
    /** Touch devices: the city fills its screen, with drawers that open when needed, instead of two panels beside it.
     *  See docs/ios-port/City-screen.md */
    var cityFillsScreen = true
    /** Same for the one in `ui/screens/diplomacyscreen/scene` */
    var useClassicDiplomacyScreen = false
    /** Leaders blink, breathe and change their expression where their painting has the files for it, see docs/ios-port/Leader-animation.md */
    var animatedLeaderPortraits = true
    var showWorkedTiles = false
    var showResourcesAndImprovements = true
    var showPixelImprovements = true
    var unitIconOpacity = 1f // default corresponds to fully opaque

    //// Performance
    var continuousRendering = false
    var disableNewerRendering = false

    //// Experimental
    var unitMovementButtonAnimation = false
    var unitActionsTableAnimation = false
    /** Draw the world map in 3D, see docs/ios-port/3D-architecture.md */
    /** New games get more civilizations and city-states for their map size */
    var crowdedWorld = false

    /** A small display of frames per second, see [com.unciv.ui.screens.benchmark.FrameMeter] */
    var showFrameRate = false

    var map3d = true
    /** Whether waves, trees and animals on the 3D map move while nothing else is happening: 0 for no. They do so at the rate of the display; older settings have a rate here. */
    var map3dAmbientFps = 10

    /** [continuousRendering], unless the device is saving power */
    val isContinuousRenderingNow get() = continuousRendering && !Display.isLowPowerMode()
    /** [map3dAmbientFps], 0 while the device is saving power */
    val map3dAmbientFpsNow get() = if (Display.isLowPowerMode()) 0 else map3dAmbientFps
    enum class Map3DQuality {
        Full,
        /** The same land and light, but shadows are worked out once and those of units are only hinted at */
        Balanced,
        /** Simpler water and ground, drawn at three quarters of the resolution. Text and buttons stay sharp. */
        Economy
    }
    var map3dQuality = Map3DQuality.Balanced
    /** Buildings, streets and rails of physical materials, see docs/ios-port/PBR-materials.md. Not in [Map3DQuality.Economy]. */
    var map3dMaterials = true
    /** See [com.unciv.utils.MapQualityByDevice] */
    var isMap3DQualityDecided = false

    //endregion

    //region 2: Gameplay
    var checkForDueUnits = true
    /** On touch devices "Next unit" only looks at the next idle unit; skipping one is the separate "Skip" button */
    var checkForDueUnitsCycles = GUI.isTouchPlatform
    var smallUnitButton = true
    var autoUnitCycle = true
    /** Touch devices: a slim card for what is selected instead of the framed panel */
    var compactSelectionPanel = true
    /** Touch devices: Technologies, Policies, Diplomacy and the like as icons without their names */
    var compactShortcutButtons = true
    /** Touch devices: a smaller turn button */
    var compactTurnButton = true
    /** Phones: with [showMinimap], the minimap is not on the map all the time but opened by a button */
    var minimapBehindButton = true
    /** Touch devices: "Lenses" is a button beside Technologies and the like, not beside the turn button */
    var lensesInTopRow = true
    /** Phones: no top bar, the menu, the yields and the rest float over the map on pills of their own */
    var floatingTopBar = false
    /** Phones: a beginner's task is told once in passing and read again from the menu, instead of by a banner on the map */
    var tutorialTasksAsToast = true
    /** Tasks already told that way */
    var tutorialTasksAnnounced = HashSet<String>()
    /** Cycle units by distance instead of queue */
    var alternateUnitCycleOrder = false
    var singleTapMove = false
    var longTapMove = true
    /** A unit at work, fortified, asleep or automated is only moved after a yes, see [com.unciv.logic.map.mapunit.BusyWork] */
    var confirmBusyUnitMoves = GUI.isTouchPlatform
    /** Improvements are chosen on a sheet over the map instead of on a page of their own */
    var improvementSheet = GUI.isTouchPlatform
    var orderTradeOffersByAmount = true
    var confirmNextTurn = false
    var notificationsLogMaxTurns = 5
    //endregion

    //region 3: Automation

    //// Automation
    var autoAssignCityProduction = false
    var autoBuildingRoads = true
    var automatedWorkersReplaceImprovements = true
    var stopAutomatedWorkersRemoveVegetation = false
    /** On by default on touch devices, so that ending the turn takes one tap */
    var automatedUnitsMoveOnTurnStart = GUI.isTouchPlatform
    var automatedUnitsCanUpgrade = false
    var automatedUnitsChoosePromotions = false
    var citiesAutoBombardAtEndOfTurn = false
    var autoAssignSpecialistsInNewCities = true

    //// Autoplay
    var autoPlay = GameSettingsAutoPlay()

    //endregion

    //region 4: Language
    var language: String = Constants.english
    @Transient
    var locale: Locale? = null
    //endregion

    //region 5: Sound
    var soundEffectsVolume = 0.5f
    var citySoundsVolume = 0.5f
    var musicVolume = 0.5f
    var voicesVolume = 0.5f
    var pauseBetweenTracks = 10
    //endregion

    //region 6: Multiplayer
    var multiplayer = GameSettingsMultiplayer()
    //endregion

    //region 7: Keyboard
    var keyBindings = KeyboardBindings()
    //endregion

    //region 8: Advanced
    var maxAutosavesStored = 10
    var turnsBetweenAutosaves = 1

    var androidCutout = false
    var androidHideSystemUi = true
    var fontFamilyData: FontFamilyData = FontFamilyData.default
    var fontSizeMultiplier: Float = 1f
    var longPressDelay = 1.1f
    var multiTapInterval = 0.25f

    /** Maximum zoom-out of the map - performance heavy */
    var maxWorldZoomOut = 2f
    var enableEasterEggs = true
    /** If on, selected notifications are drawn enlarged with wider padding */
    var enlargeSelectedNotification = true
    var useAStarPathfinding = false
    //endregion

    //region 9: Not in OptionsPopup

    // Controlled by dragging the minimap
    var minimapSize = 6    // default corresponds to 15% screen space

    // This was a checkbox setting long ago
    val showPixelUnits get() = unitSet != null

    // Preserves desktop window size between runs
    var windowState = WindowState()

    // Used by launcher to recognize a first-run
    var isFreshlyCreated = false

    companion object {
        /** The settings of a first start. Those of an existing file stay as the player left them. */
        fun forNewInstall(platform: ApplicationType?) = GameSettings().apply {
            isFreshlyCreated = true
            // A phone or tablet is held either way, and the game follows
            if (platform == ApplicationType.iOS) displayOrientation = ScreenOrientation.Auto
        }
    }

    /** Never written to the file: those of a benchmark, see [com.unciv.ui.screens.benchmark.BenchmarkRun] */
    @Transient
    var isTemporary = false

    // Controlled from ModManagementScreen
    var visualMods = HashSet<String>()

    // On load screen
    var showAutosaves = false

    /** Holds EmpireOverviewScreen per-page persistable states */
    val overview = OverviewPersistableData()

    /** Saves the last successful new game's setup */
    var lastGameSetup: GameSetupInfo? = null

    /** Whether the Nation Picker shows icons only or the horizontal "civBlocks" with leader/nation name */
    var nationPickerListMode = NationPickerListMode.List

    /** Don't close developer console after a successful command */
    var keepConsoleOpen = false
    /** Persist the history of successful developer console commands */
    val consoleCommandHistory = ArrayList<String>()

    //endregion


    /** used to migrate from older versions of the settings */
    var version: Int? = null

    init {
        // 26 = Android Oreo. Versions below may display permanent icon in notification bar.
        if (Gdx.app?.type == ApplicationType.Android && Gdx.app.version < 26) {
            multiplayer.turnCheckerPersistentNotificationEnabled = false
        }
    }

    //region <Methods>

    fun save() {
        if (isTemporary) return
        if (Gdx.app == null) return // Simulation mode from ConsoleLauncher
        refreshWindowSize()
        UncivGame.Current.files.setGeneralSettings(this)
    }

    fun refreshWindowSize() {
        if (isFreshlyCreated || Gdx.app.type != ApplicationType.Desktop) return
        if (!Display.hasUserSelectableSize(screenMode)) return
        windowState = WindowState.current()
    }

    fun addCompletedTutorialTask(tutorialTask: String): Boolean {
        if (!tutorialTasksCompleted.add(tutorialTask)) return false
        save()
        return true
    }

    fun updateLocaleFromLanguage() {
        locale = LocaleCode.getLocale(language)
    }

    fun getFontSize(): Int {
        return (Fonts.ORIGINAL_FONT_SIZE * fontSizeMultiplier).toInt()
    }

    private fun getCurrentLocale(): Locale {
        if (locale == null)
            updateLocaleFromLanguage()
        return locale!!
    }

    fun getCollatorFromLocale(): Collator {
        return Collator.getInstance(getCurrentLocale())
    }

    @Readonly
    fun getCurrentNumberFormat(): NumberFormat {
        return LocaleCode.getNumberFormatFromLanguage(language)
    }

    //endregion
    //region <Nested classes>

    enum class PathfindingAlgorithm {
        ClassicPathfinding,
        AStarPathfinding
    }

    enum class NationPickerListMode { Icons, List }

    /**
     *  Knowledge on Window "state", limited.
     *  - Size: Saved
     *  - Iconified, Maximized: Not saved
     *  - Position / Multimonitor display choice: Not saved
     *
     *  Note: Useful on desktop only, on Android we do not explicitly support `Activity.isInMultiWindowMode` returning true.
     *  (On Android Display.hasUserSelectableSize will return false, and AndroidLauncher & co ignore it)
     *
     *  Open to future enhancement - but:
     *  retrieving a valid position from our upstream libraries while the window is maximized or iconified has proven tricky so far.
     */
    data class WindowState(val width: Int = 900, val height: Int = 600) {
        companion object {
            /** Our choice of minimum window width */
            const val minimumWidth = 120
            /** Our choice of minimum window height */
            const val minimumHeight = 80

            fun current() = WindowState(Gdx.graphics.width, Gdx.graphics.height)
        }

        /**
         *  Constrains the dimensions of `this` [WindowState] to be within [minimumWidth] x [minimumHeight] to [maximumWidth] x [maximumHeight].
         *  @param maximumWidth defaults to unlimited
         *  @param maximumHeight defaults to unlimited
         *  @return `this` unchanged if it is within valid limits, otherwise a new WindowState that is.
         */
        fun coerceIn(maximumWidth: Int = Int.MAX_VALUE, maximumHeight: Int = Int.MAX_VALUE): WindowState {
            if (width in minimumWidth..maximumWidth && height in minimumHeight..maximumHeight)
                return this
            return WindowState(
                width.coerceIn(minimumWidth, maximumWidth),
                height.coerceIn(minimumHeight, maximumHeight)
            )
        }

    }

    enum class ScreenSize(
        @Suppress("unused")  // Actual width determined by screen aspect ratio, this as comment only
        val virtualWidth: Float,
        val virtualHeight: Float
    ) {
        Micro(630f,420f),
        Tiny(750f,500f),
        Small(900f,600f),
        Medium(1050f,700f),
        Large(1200f,800f),
        Huge(1500f,1000f),
        FullHD(1920f, 1280f),
        QuadHD(2560f, 1707f);
        override fun toString() = name.tr() // Allow direct use in a SelectBox
    }

    class GameSettingsAutoPlay {
        var showAutoPlayButton = false
        var autoPlayUntilEnd = false
        var autoPlayMaxTurns = 10
        var fullAutoPlayAI = true
        var autoPlayMilitary = true
        var autoPlayCivilian = true
        var autoPlayEconomy = true
        var autoPlayTechnology = true
        var autoPlayPolicies = true
        var autoPlayReligion = true
        var autoPlayDiplomacy = true
    }

    //endregion
    //region Multiplayer-specific

    class GameSettingsMultiplayer {
        private fun restartChatWebSocket() {
            if (UncivGame.isCurrentInitialized()
                    && UncivGame.Current.platformCapabilities.onlineMultiplayer
                    && UncivGame.Current.platformCapabilities.multiplayerChat) {
                ChatWebSocket.restart(force = true)
            }
        }

        @Readonly
        private fun securePasswordPlatform() =
            if (UncivGame.isCurrentInitialized()
                && UncivGame.Current.platformCapabilities.secureMultiplayerServerPasswords
            ) UncivGame.Current else null

        private var userId = ""
        fun getUserId() = userId
        fun setUserId(value: String) {
            if (userId.isNotEmpty() && userId != value) {
                restartChatWebSocket()
            }
            userId = value
        }

        /**
         * Never ever make it public. If you need a method make it.
         * But do remember to call [ChatWebSocket.restart] with `force = true` whenever required.
         */
        private val passwords = mutableMapOf<String, String>()
        var securePasswordMigrationFailed = false
            private set
        @Readonly
        fun getPassword(serverUrl: String): String? {
            val securePlatform = securePasswordPlatform()
            return if (securePlatform != null) {
                credentialKeys(serverUrl).firstNotNullOfOrNull {
                    securePlatform.getMultiplayerServerPassword(it)
                }
            } else {
                credentialKeys(serverUrl).firstNotNullOfOrNull(passwords::get)
            }
        }
        @Readonly
        fun getCurrentServerPassword() = getPassword(server)
        fun setCurrentServerPassword(password: String) = setPassword(server, password)
        fun setPassword(serverUrl: String, password: String) {
            val oldPassword = getPassword(serverUrl)
            if (serverUrl == server && oldPassword != null && oldPassword != password) {
                restartChatWebSocket()
            }

            val securePlatform = securePasswordPlatform()
            val credentialKey = canonicalCredentialKey(serverUrl)
            if (securePlatform != null) {
                if (!securePlatform.setMultiplayerServerPassword(credentialKey, password)) {
                    throw UncivShowableException("Could not store the multiplayer password securely.")
                }
                credentialKeys(serverUrl).forEach(passwords::remove)
                return
            }
            credentialKeys(serverUrl).forEach(passwords::remove)
            passwords[credentialKey] = password
        }

        /** Moves legacy plaintext settings into platform secure storage and removes every plaintext copy. */
        fun migratePasswordsToSecureStorage(): Boolean {
            val securePlatform = securePasswordPlatform() ?: return false
            if (passwords.isEmpty()) return false

            var migrationFailed = false
            for ((serverUrl, password) in passwords) {
                val credentialKey = canonicalCredentialKey(serverUrl)
                val canonicalPassword = try {
                    securePlatform.getMultiplayerServerPassword(credentialKey)
                } catch (_: Exception) {
                    null
                }
                val existingPassword = canonicalPassword ?: try {
                    credentialKeys(serverUrl).firstNotNullOfOrNull {
                        securePlatform.getMultiplayerServerPassword(it)
                    }
                } catch (_: Exception) {
                    null
                }
                if (existingPassword == null
                    && !securePlatform.setMultiplayerServerPassword(credentialKey, password)
                ) {
                    migrationFailed = true
                } else if (existingPassword != null && canonicalPassword == null) {
                    // Older builds could use a trailing slash as the Keychain account. Keep reads
                    // compatible, and opportunistically establish the canonical account.
                    securePlatform.setMultiplayerServerPassword(credentialKey, existingPassword)
                }
            }
            passwords.clear()
            securePasswordMigrationFailed = migrationFailed
            if (migrationFailed) {
                Log.error("Could not migrate a multiplayer password to secure storage; reauthentication is required.")
            }
            return true
        }

        fun dismissSecurePasswordMigrationWarning() {
            securePasswordMigrationFailed = false
        }

        @Suppress("unused")  // @GGuenni knows what he intended with this field
        var userName: String = ""

        private var server = Constants.uncivXyzServer
        @Readonly
        fun getServer() = server
        fun setServer(value: String) {
            if (server != value) {
                server = value
                restartChatWebSocket()
            }
        }

        val friendList: MutableList<FriendList.Friend> = mutableListOf()
        var turnCheckerEnabled = true
        var turnCheckerPersistentNotificationEnabled = true
        var turnCheckerDelay: Duration = Duration.ofMinutes(5)
        var statusButtonInSinglePlayer = false
        var currentGameRefreshDelay: Duration = Duration.ofSeconds(10)
        var allGameRefreshDelay: Duration = Duration.ofMinutes(5)
        var currentGameTurnNotificationSound: UncivSound = UncivSound.Silent
        var otherGameTurnNotificationSound: UncivSound = UncivSound.Silent
        var hideDropboxWarning = false

        fun getAuthHeader(serverUrl: String = server): String {
            val serverPassword = getPassword(serverUrl) ?: ""
            val preEncodedAuthValue = "$userId:$serverPassword"
            return "Basic ${Base64Coder.encodeString(preEncodedAuthValue)}"
        }

        @Readonly
        private fun canonicalCredentialKey(serverUrl: String) = serverUrl.trimEnd('/')

        @Readonly
        private fun credentialKeys(serverUrl: String): List<String> {
            val canonical = canonicalCredentialKey(serverUrl)
            return listOf(canonical, serverUrl, "$canonical/").distinct()
        }
    }

    //endregion
}
