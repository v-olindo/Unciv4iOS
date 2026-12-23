package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Intersector
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.utils.ActorGestureListener
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.utils.TimeUtils
import com.unciv.ui.components.feel.Appear
import com.unciv.logic.civilization.Notification
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.ScreenTimer
import com.unciv.ui.screens.overviewscreen.EmpireOverviewCategories
import java.util.Collections
import java.util.IdentityHashMap

/**
 *  Notifications on phones: a narrow column of icons at the right edge, so they don't cover the map.
 *  Tap an icon to read it, tap the text to go there, swipe an icon sideways to dismiss it.
 *  The newest ones show their text for a few seconds by themselves.
 */
class NotificationColumn(private val worldScreen: WorldScreen) : Table() {
    internal companion object {
        /** 44pt, also the width of the strip of icons */
        const val rowHeight = 72f
        private const val circleSize = 58f
        private const val iconSize = 34f
        private const val textWidth = 300f
        private const val announced = 2
        private const val secondsAnnounced = 6f
        private const val swipeDistance = 25f

        private val memory = NotificationMemory()
    }

    private fun identitySet(): MutableSet<Notification> = Collections.newSetFromMap(IdentityHashMap())
    private var keys = IdentityHashMap<Notification, NotificationMemory.Key>()
    /** Reopened from the history in the overview, may be from an earlier turn */
    private var reopened: Notification? = null
    /** Showing their text for a few seconds because they are new */
    private val announcing = identitySet()
    /** Showing its text because the player tapped it */
    private var opened: Notification? = null
    private var shownState: List<Any> = emptyList()
    /** New texts are hidden while the 3D map shows a fight */
    private var holding = false
    /** Texts that are already up, only new ones ease in */
    private val withText = identitySet()
    /** Texts an alert toast already showed, they need no bubble of their own */
    private val toasted = HashSet<String>()

    fun alreadyToasted(texts: List<String>) {
        toasted.addAll(texts)
        if (announcing.removeAll { it.text in toasted }) worldScreen.shouldUpdate = true
    }

    /** A bubble the player opened doesn't outlive a visit to another screen */
    fun closeOpened() {
        if (opened == null) return
        opened = null
        worldScreen.shouldUpdate = true
    }
    private val iconButtons = HashSet<Actor>()
    private val announcedAt = IdentityHashMap<Notification, Long>()
    // A Timer, not an Action: actions would keep the screen rendering while they wait
    private val countdown = ScreenTimer({ worldScreen.game.screen === worldScreen }, ::countDown)
    private val clock = AnnouncementClock((secondsAnnounced * 1000).toLong())

    init {
        touchable = Touchable.childrenOnly // the map stays usable between the icons
    }

    /**
     *  Rebuilds if needed and places the column into the free strip between [bottom] and [top].
     *  Without [roomForText] (the tutorial banner is open) new entries wait to be announced.
     */
    fun update(notifications: List<Notification>, right: Float, bottom: Float, top: Float, roomForText: Boolean) {
        // An entry reopened from the history in the overview
        worldScreen.notificationsScroll.oneTimeNotification?.let {
            reopened = it
            opened = it
            worldScreen.notificationsScroll.oneTimeNotification = null
        }

        val gameInfo = worldScreen.gameInfo
        memory.startTurn("${gameInfo.gameId}/${gameInfo.turns}/${gameInfo.currentPlayer}")
        keys = memory.keysOf(notifications)
        for ((notification, key) in keys) if (notification.text in toasted) memory.seen.add(key)
        if (opened !== reopened) reopened = null // closed again
        keys[reopened]?.let { memory.dismissed.remove(it) }
        val visible = notifications.filter { keys[it] !in memory.dismissed } +
            listOfNotNull(reopened?.takeIf { it !in keys })
        if (roomForText) {
            val new = visible.filter { it in keys && keys[it] !in memory.seen }
            for (notification in byGravity(new).take(announced).asReversed()) announce(notification)
            for (notification in new) memory.seen.add(keys[notification]!!)
        } else {
            for (notification in announcing) keys[notification]?.let { memory.seen.remove(it) }
            announcing.clear()
        }

        val rows = ((top - bottom) / rowHeight).toInt().coerceAtLeast(1)
        val state = listOf(visible.map { System.identityHashCode(it) }, announcing.map { System.identityHashCode(it) }.sorted(),
            System.identityHashCode(opened), rows, holding)
        if (state != shownState) {
            shownState = state
            rebuild(visible, rows)
        }
        setPosition(right - width, top - height)
        // Asked for, so it may cover the tutorial banner. Never a card: its close button has to stay free.
        if (opened != null) moveJustBelow(worldScreen.battleTable)
    }

    private fun announce(notification: Notification) {
        announcing.add(notification)
        announcedAt[notification] = TimeUtils.millis()
        countdown.schedule(secondsAnnounced)
    }

    /** Closes the texts whose time is up. @return seconds until the next one is due */
    private fun countDown(): Float? {
        val now = TimeUtils.millis()
        clock.observe(isCovered(), now)
        for (notification in announcing.toList())
            if (clock.millisLeft(announcedAt[notification] ?: 0L, now) <= 0) collapse(notification)
        return nextDue(now)
    }

    private fun nextDue(now: Long): Float? =
        announcing.minOfOrNull { clock.millisLeft(announcedAt[it] ?: 0L, now) }
            ?.let { it.coerceAtLeast(100L) / 1000f }

    /** The screen was replaced */
    fun dispose() {
        countdown.dispose()
        announcing.clear()
        announcedAt.clear()
    }

    /** Icons that sit on a city's banner turn translucent, so the banner can be read */
    override fun draw(batch: Batch, parentAlpha: Float) {
        val banners = worldScreen.getCityBannerRects()
        for (child in children) {
            if (child !in iconButtons) continue
            val corner = child.localToStageCoordinates(Vector2())
            val area = Rectangle(corner.x, corner.y, child.width, child.height)
            child.color.a = overBannerAlpha(area, banners)
        }
        super.draw(batch, parentAlpha)
    }

    /** By a popup or moment card, or by another screen. Short messages at the top don't count. */
    private fun isCovered() = holding || worldScreen.game.screen !== worldScreen
        || worldScreen.stage.actors.any { it is Popup && it !is ToastPopup }

    /** Runs on the frames that show a popup coming and going */
    override fun act(delta: Float) {
        super.act(delta)
        // The map draws frames for as long as it has something to show
        val isHolding = worldScreen.isHoldingMessages()
        if (isHolding != holding) {
            holding = isHolding
            worldScreen.shouldUpdate = true
        }
        val now = TimeUtils.millis()
        clock.observe(isCovered(), now)
        // Back from another screen, where the wait ended
        if (!countdown.isScheduled) nextDue(now)?.let { countdown.schedule(it) }
    }

    private fun collapse(notification: Notification) {
        if (announcing.remove(notification)) worldScreen.shouldUpdate = true
    }

    private fun isExpanded(notification: Notification) =
        notification === opened || (notification in announcing && !holding)

    /** Closes all texts - the player went on to do something else */
    fun collapseAll() {
        if (opened == null && announcing.isEmpty()) return
        opened = null
        announcing.clear()
        worldScreen.shouldUpdate = true
    }

    private fun rebuild(notifications: List<Notification>, rows: Int) {
        clearChildren()
        iconButtons.clear()
        // The gravest first, then the newest; one row is kept for "more" if they don't all fit
        val newestFirst = byGravity(notifications)
        val shown = if (newestFirst.size > rows) rows - 1 else newestFirst.size
        for (notification in newestFirst.take(shown)) {
            if (isExpanded(notification)) {
                val text = getText(notification)
                add(text).right().padRight(6f)
                if (notification !in withText) Appear.play(text)
            } else add()
            val button = getIconButton(notification)
            iconButtons.add(button)
            add(button).size(rowHeight).right().row()
        }
        if (newestFirst.size > shown) {
            add()
            val more = "+${(newestFirst.size - shown).tr()}".toLabel(fontSize = 18, alignment = Align.center)
                .surroundWithCircle(circleSize, false, BaseScreen.skinStrings.skinConfig.baseColor)
            more.touchable = Touchable.enabled
            more.onClick { worldScreen.openEmpireOverview(EmpireOverviewCategories.Notifications) }
            add(more).size(rowHeight).right().row()
        }
        withText.clear()
        for (notification in newestFirst.take(shown)) if (isExpanded(notification)) withText.add(notification)
        pack()
    }

    private fun getText(notification: Notification): Table {
        val bubble = Table()
        bubble.background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/Notification", BaseScreen.skinStrings.roundedEdgeRectangleShape)
        val label = notification.text.toLabel(ImageGetter.CHARCOAL, 18, hideIcons = true)
        val width = minOf(textWidth, label.prefWidth + 1f) // measure first: wrapping labels have no pref width
        label.wrap = true
        label.setAlignment(Align.center)
        bubble.add(label).width(width).minHeight(circleSize - 16f).pad(8f)
        bubble.touchable = Touchable.enabled
        bubble.onClick { notification.execute(worldScreen) }
        return bubble
    }

    private fun getIconButton(notification: Notification): Actor {
        val icons = Table()
        notification.addNotificationIconsTo(icons, worldScreen.gameInfo.ruleset, iconSize)
        val icon = icons.cells.firstOrNull()?.actor
            ?: ImageGetter.getImage("OtherIcons/Notifications").apply { setSize(iconSize, iconSize) }
        icon.setSize(iconSize, iconSize) // plain images keep their own size outside the table
        // Unit icons come tinted for the light discs of the classic list, not for this dark one
        if (icon is Image && icon.color == ImageGetter.CHARCOAL) icon.color = Color.WHITE
        val button = Table()
        button.add(icon.surroundWithCircle(circleSize, false, BaseScreen.skinStrings.skinConfig.baseColor))
        button.touchable = Touchable.enabled
        button.addListener(object : ActorGestureListener() {
            private var dragged = 0f
            override fun touchDown(event: InputEvent?, x: Float, y: Float, pointer: Int, button: Int) {
                dragged = 0f
            }
            override fun pan(event: InputEvent?, x: Float, y: Float, deltaX: Float, deltaY: Float) {
                dragged += deltaX
            }
            override fun tap(event: InputEvent?, x: Float, y: Float, count: Int, button: Int) {
                if (isExpanded(notification)) {
                    announcing.remove(notification)
                    if (opened === notification) opened = null
                } else opened = notification
                worldScreen.shouldUpdate = true
            }
            override fun touchUp(event: InputEvent?, x: Float, y: Float, pointer: Int, button: Int) {
                if (kotlin.math.abs(dragged) < swipeDistance) return
                keys[notification]?.let { memory.dismissed.add(it) }
                if (reopened === notification) reopened = null
                collapse(notification)
                worldScreen.shouldUpdate = true
            }
        })
        return button
    }
}

/** A city lost before a war declared before everything else, and among equals the newest first */
fun byGravity(notifications: List<Notification>): List<Notification> = notifications.asReversed().sortedByDescending {
    when {
        it.category != Notification.NotificationCategory.War && it.category != Notification.NotificationCategory.Diplomacy -> 0
        "has conquered our city" in it.text -> 2
        "declared war on us" in it.text || "war against us" in it.text -> 1
        else -> 0
    }
}

/** Draws and taps this under [other], wherever it had moved to. Both have to be in the same group. */
fun Actor.moveJustBelow(other: Actor) {
    val group = other.parent ?: return
    if (parent !== group || zIndex == other.zIndex - 1) return
    // Not addActorBefore: it leaves an actor where it is when the group already holds it
    zIndex = if (zIndex < other.zIndex) other.zIndex - 1 else other.zIndex
}

/**
 *  The one rule for the buttons and icons that lie on the map: they stay where they are and keep their taps,
 *  and turn faint where they hide a fair part of a city's name plate, so that the name is what is read.
 *  A sliver of overlap leaves them as they are.
 */
fun overBannerAlpha(button: Rectangle, banners: List<Rectangle>): Float {
    val common = Rectangle()
    val isHiding = banners.any {
        Intersector.intersectRectangles(button, it, common) && common.width * common.height > 0.15f * it.width * it.height
    }
    return if (isHiding) 0.3f else 1f
}
