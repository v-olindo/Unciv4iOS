package com.unciv.ui.theme

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.utils.TextureRegionDrawable
import com.unciv.models.ruleset.nation.Nation
import com.unciv.ui.images.ImageGetter

/** Keeps the last [capacity] values that were asked for, and hands the others to [discard] */
class RecentlyUsed<K, V : Any>(private val capacity: Int, private val discard: (V) -> Unit) {
    // In order of use: the first is the one to go
    private val entries = LinkedHashMap<K, V>()
    val size get() = entries.size

    /** Does not count as use */
    fun peek(key: K): V? = entries[key]

    /** Counts as use. @return `false` if there is no such entry */
    fun touch(key: K): Boolean {
        val value = entries.remove(key) ?: return false
        entries[key] = value
        return true
    }

    fun put(key: K, value: V) {
        entries.remove(key)?.let(discard)
        entries[key] = value
        while (entries.size > capacity) {
            val oldest = entries.keys.first()
            discard(entries.remove(oldest)!!)
        }
    }
}

/**
 *  The paintings of leaders: `ExtraImages/LeaderIcons/<leader>.jpg`, which is also where upstream's Civilopedia looks, and their
 *  faces for lists, `ExtraImages/LeaderFaces/<leader>.png`. Mods can bring both, or override a leader with `LeaderIcons/<leader>` in an atlas.
 *  A leader without a painting is represented by an envoy in the nation's color.
 *
 *  Paintings are large, so only the last few stay loaded. **Load only while acting, never while drawing:** the batch of the UI keeps several
 *  textures bound, and loading another one takes the place of one of them.
 */
object LeaderPortraits {
    private const val paintings = "LeaderIcons"
    private const val faces = "LeaderFaces"
    const val envoy = "Envoy"

    /** Two can be on screen at once: the diplomacy screen, and a popup above it */
    private val loaded = RecentlyUsed<String, Texture>(3) { it.dispose() }
    private val smallLoaded = HashMap<String, Texture>()

    /** The name of the painting for a [nation]. City-states have one for each type: a place instead of a person. */
    fun getName(nation: Nation): String? = when {
        nation.leaderName.isNotEmpty() && hasPainting(nation.leaderName) -> nation.leaderName
        nation.isCityState -> "City-${nation.cityStateType}".takeIf { hasPainting(it) }
        nation.leaderName.isEmpty() -> null
        else -> envoy
    }

    private fun hasPainting(name: String) = ImageGetter.findExternalImage("$paintings/$name") != null

    /** The envoy is painted in greys */
    fun getTint(name: String, nation: Nation): Color =
        if (name != envoy) Color.WHITE else Color(nation.getOuterColor()).lerp(Color.WHITE, 0.45f)

    /** @return `null` if it must be [loaded][load] first */
    fun peek(name: String): Texture? = loaded.peek(name)

    /** Cheap to call every frame if it is loaded already */
    fun load(name: String) {
        if (loaded.touch(name)) return
        val file = ImageGetter.findExternalImage("$paintings/$name") ?: return
        loaded.put(name, smooth(Texture(file, true)))
    }

    /** Small enough to keep them all. Falls back to the painting for mods without faces. */
    fun getFace(name: String): Texture? {
        smallLoaded[name]?.let { return it }
        val file = ImageGetter.findExternalImage("$faces/$name") ?: return null
        return smooth(Texture(file, true)).also { smallLoaded[name] = it }
    }

    private fun smooth(texture: Texture) = texture.apply {
        setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
    }
}

/** A painting that is loaded when it is first shown, and again if it had to make room for others */
class LeaderPainting(private val leaderName: String) : Image() {
    private var shown: Texture? = null

    init {
        setSize(640f, 640f)
    }

    override fun act(delta: Float) {
        super.act(delta)
        LeaderPortraits.load(leaderName)
        val texture = LeaderPortraits.peek(leaderName) ?: return
        if (texture === shown) return
        shown = texture
        drawable = TextureRegionDrawable(TextureRegion(texture))
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        if (shown != null && LeaderPortraits.peek(leaderName) === shown) super.draw(batch, parentAlpha)
    }
}
