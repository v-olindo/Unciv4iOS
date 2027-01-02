package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector2
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 *  An attack by a land unit over the water's edge. All distances are from the middle of the attacker's tile towards the target.
 *  @param shore Where it is
 *  @param isFromBoat Or else from the land against somebody on the water
 *  @param shoots Those with firearms stay in the boat for it, others have to come to blows
 */
class Landing(private val shore: Float, private val isFromBoat: Boolean, private val shoots: Boolean) {
    /** Where the boat stops: afloat, with its bow at the sand */
    val mooring = max(0f, shore - if (isFromBoat) BOW else FEET)

    /** Whether they get out for the blow. Not if the others stand right at the water. */
    fun lands(usual: Float, closest: Float) = isFromBoat && !shoots && max(usual, shore + ASHORE) <= closest

    /** Where they are when they strike */
    fun contact(usual: Float, closest: Float) = if (lands(usual, closest)) max(usual, shore + ASHORE) else min(usual, mooring)

    fun isAshore(reach: Float) = isFromBoat && reach > mooring + STEP

    private companion object {
        const val BOW = 0.36f
        const val FEET = 0.12f
        const val ASHORE = 0.14f
        const val STEP = 0.10f
    }
}

object Shore {
    /** So near to the middle of a water tile, in steps, everybody is in a boat, even if there is an island in it */
    const val ALWAYS_AFLOAT = 0.22f
    /** Steps from the middle of the nearest tile of a way to [progress] on it */
    fun awayFrom(progress: Float) = abs(progress - (progress + 0.5f).toInt())
}

/** The tile somebody stands on who has gone [progress] steps along [tiles]: it changes at the edge between two of them */
fun tileOnWay(tiles: IntArray, progress: Float) = tiles[(progress + 0.5f).toInt().coerceIn(0, tiles.size - 1)]

/**
 *  One attack as it is shown on the 3D map.
 *
 *  The game settles a fight at once, before anything is drawn. So the view keeps the figures as they were before ([Figure]s taken at the time of
 *  `Map3DView.prepareFight`) and shows the fight with them: closing in, blow or shot, reaction, answer, death, return. Only then do the real ones take over.
 *
 *  Times are in seconds. Everything is a function of [time], so frames can be dropped without anything going missing.
 */
class Fight3D(
    /** `null` for a city */
    var attacker: Figure?,
    /** `null` for a city */
    val defender: Figure?,
    val attackFrom: Int,
    val target: Int,
    /** Before the attack, if the target is a city */
    val cityHealth: Int? = null,
    /** Other players' fights are over sooner: there may be many, and the player is waiting */
    private val speed: Float = 1f,
    /** Whether it is the player's city that is attacked. Asked beforehand, as it may have fallen since. */
    val isOwnCity: Boolean = false
) {
    /** Two aircraft look for each other. [damage]: of the one that was found */
    class Sweep(val damage: Int, val dies: Boolean)

    class Outcome(
        val damageToAttacker: Int, val damageToDefender: Int,
        val attackerDies: Boolean, val defenderDies: Boolean,
        val isRanged: Boolean,
        /** Whether the attacker ends up on the target's tile */
        val advances: Boolean,
        /** Shots fly fast and straight instead of in an arc */
        val isGunpowder: Boolean,
        /** Spent in the attack, like a missile */
        val isExpended: Boolean = false,
        val weapon: Weapon = Weapon.Blade,
        /** What the defender strikes back with */
        val answer: Weapon = Weapon.Blade,
        /** Of [damageToAttacker], what an aircraft suffered on the way */
        val interceptDamage: Int = 0,
        /** The defender slipped away before it came to blows, see [refuge]. Said in words, as there is no damage to tell. */
        val isWithdrawal: Boolean = false,
        val sweep: Sweep? = null
    ) {
        /** What the target itself did to the attacker */
        val answeredDamage get() = damageToAttacker - interceptDamage
    }

    /** Size of the people, which are smaller in a close view */
    var unitScale = 1f
    /** Stands before a city that is attacked. It suffers nothing in the game, but would not look on. */
    var garrison: Figure? = null
    /** Aircraft that attacks the attacker on its way, if any. Those who shoot from the ground stay there. */
    var interceptor: Figure? = null
    /** Where a defender that withdraws goes, as seen from the target. To be set before [begin]. */
    var refuge: Vector2? = null
    /** It is lost from sight on the way there */
    var isRefugeHidden = false
    private var slipStart = 0f
    private var slipFrom = Float.NaN
    /** Whether the defender is turning away or on its way */
    val isSlippingAway get() = outcome?.isWithdrawal == true && time > slipStart && time < slipStart + SLIP_SECONDS * 0.85f
    /** The blow that finds nobody there any more */
    var isMissed = false
    val hasMissed get() = outcome?.isWithdrawal == true && time >= impact
    /** Where the garrison meets those who storm the city, from the middle of it. `null` if it stays at its post. */
    private var sally: Vector2? = null
    /** How near to the middle of a city its attackers get */
    private var cityFront = 0f
    /** `null` until the game has settled the fight */
    var outcome: Outcome? = null
        private set
    /** Seconds since the attacker started from where it attacks. Negative while it is still on its way there. */
    var time = 0f
        private set
    private var waiting = 0f

    // Where things happen. Set by [begin].
    private var wayThere: Route? = null
    private lateinit var wayX: FloatArray
    private lateinit var wayZ: FloatArray
    private var targetX = 0f
    private var targetZ = 0f
    private var distance = 1f
    private val towards = Vector2()

    private var strikeStart = 0f
    /** Seconds an aircraft takes to its target, 0 for everyone else */
    private var flight = 0f
    val isAirRaid get() = flight > 0f
    var shotStart = 0f
        private set
    var impact = 0f
        private set
    private var answerStart = Float.MAX_VALUE
    private var answerImpact = Float.MAX_VALUE
    private var returnStart = 0f
    /** Until the dead are gone */
    private var deathSeconds = DEATH_SECONDS
    private var end = 0f

    /** What the view has already announced: damage numbers and new health bars appear once each */
    var isDefenderHit = false
    var isFired = false
    var isAttackerHit = false
    var isAnswered = false
    var isIntercepted = false
    var isInterceptorHit = false
    private var counterAt = Float.MAX_VALUE
    /** In a sweep the attacker hits back */
    val hasInterceptorBeenHit get() = time >= counterAt
    val isAttackerFiring get() = time > counterAt - BURST_BEFORE && time < counterAt
    val counterTime get() = time - (counterAt - BURST_BEFORE)
    /** Over the ground where they meet, above what a bomber would do. 0 to 1. */
    var sweepHeight = 0f
        private set
    private var interceptAt = Float.MAX_VALUE
    val hasBeenIntercepted get() = time >= interceptAt
    /** Shot down before it could do anything */
    private var isStopped = false
    /** Whether the interceptor is firing */
    val isInterceptorFiring get() = time > interceptAt - BURST_BEFORE && time < interceptAt
    /** Seconds of the interceptor's burst that have passed */
    val burstTime get() = time - (interceptAt - BURST_BEFORE)

    fun isFighting(unitId: Int) = attacker?.unit?.id == unitId || defender?.unit?.id == unitId || garrison?.unit?.id == unitId || interceptor?.unit?.id == unitId

    /** Everyone who takes part */
    val fighters get() = listOfNotNull(attacker, defender, garrison, interceptor)

    /**
     *  Call before [begin] if a city is attacked by those who come close, with its [garrison] set.
     *  @param edge Of the town, from its middle
     *  @param canMeet Whether people can stand at a place, given from the middle of the city
     */
    fun defendCity(edge: Float, attackerX: Float, attackerZ: Float, canMeet: (x: Float, z: Float) -> Boolean) {
        cityFront = edge
        if (garrison?.unit?.getBaseUnit()?.isRanged() != false) return
        val place = Vector2(attackerX, attackerZ).nor()
        if (!canMeet(place.x * MEETING_PLACE, place.y * MEETING_PLACE)) return
        sally = place.scl(MEETING_PLACE)
        cityFront = MEETING_PLACE + CITY_CONTACT
    }

    /**
     *  @param wayX,wayZ Path of the attacker to [attackFrom], in the same copy of the world as the target
     *  @param approach When it is where on that path. Without one it goes there as if over a meadow.
     */
    fun begin(outcome: Outcome, wayX: FloatArray, wayZ: FloatArray, targetX: Float, targetZ: Float, approach: Route? = null) {
        val wayThere = approach ?: if (wayX.size < 2) null else Route(wayX, wayZ, 0.3f, Route.secondsFor(wayX.size - 1, 0.6f, 0.8f), Route.LONGEST, goesOn = true)
        this.wayThere = wayThere
        this.outcome = outcome
        this.wayX = wayX
        this.wayZ = wayZ
        this.targetX = targetX
        this.targetZ = targetZ
        towards.set(targetX - wayX.last(), targetZ - wayZ.last())
        distance = max(0.01f, towards.len())
        towards.scl(1 / distance)

        time = -(wayThere?.seconds ?: 0f)
        reach = 0f
        // Out of the boat and up the beach
        val lands = !outcome.isRanged && landing?.lands(usualContact(outcome), closest) == true
        val isMounted = attacker?.bearing?.isRidden == true
        chargeSeconds = if (lands) LANDING_SECONDS else if (isMounted) MOUNTED_CHARGE_SECONDS else CHARGE_SECONDS
        returnSeconds = if (lands) LANDING_SECONDS else RETURN_SECONDS
        if (attacker?.isAircraft == true) {
            // A missile is small and comes only once: time to follow it
            flight = if (outcome.isExpended) (distance * 0.30f).coerceIn(1.4f, 2.4f) else (distance * 0.20f).coerceIn(0.9f, 1.8f)
            if (outcome.sweep != null) return beginSweep(outcome, outcome.sweep)
            if (outcome.interceptDamage > 0) {
                // Time to see both of them
                flight = max(flight * 1.4f, 2.4f)
                interceptAt = flight * 0.46f
                isStopped = outcome.attackerDies && outcome.answeredDamage <= 0 && outcome.damageToDefender == 0
            }
            strikeStart = flight - STRIKE_AT
            impact = flight
        } else if (outcome.isRanged) {
            shotStart = if (attacker == null) 0.15f else LOOSE_AT
            impact = shotStart + if (isTorpedo) (0.36f * distance).coerceIn(1.1f, 2.2f) else (if (outcome.weapon == Weapon.Shell) 0.22f else if (outcome.isGunpowder) 0.07f else 0.12f) * distance
        } else {
            // Ships need a moment to turn their side to the enemy
            strikeStart = if (isNaval) 0.6f else chargeSeconds * 0.7f
            impact = strikeStart + STRIKE_AT
            ramming = if (isNaval && outcome.weapon == Weapon.Blade) Ramming.of(attacker, defender, towards) else null
            if (ramming != null) chargeSeconds = impact
            if (outcome.weapon == Weapon.Shell) shotStart = impact - POINT_BLANK_SECONDS
        }
        if (outcome.answeredDamage > 0) {
            if (outcome.defenderDies || defender == null) answerImpact = impact + if (hasBigGuns(outcome.answer)) 0.4f else 0.12f // they struck at the same time
            else {
                answerStart = impact + if (hasBigGuns(outcome.answer)) 0.55f else 0.28f
                answerImpact = answerStart + STRIKE_AT
            }
        }
        // Those who bring an aircraft down do so over the target. Otherwise its damage is told on the way home, not on top of that of the target.
        if (isAirRaid && answerImpact < Float.MAX_VALUE && !outcome.attackerDies && !outcome.isExpended) answerImpact = flight + TURN_SECONDS + flight * min(0.6f, PAST_TARGET / distance)
        if (isStopped) answerImpact = interceptAt
        val lastBlow = if (isStopped) interceptAt else if (answerImpact < Float.MAX_VALUE) answerImpact else impact
        // Nobody walks over those who are still falling
        deathSeconds = deathSecondsOf(defender ?: garrison, outcome.advances)
        returnStart = if (outcome.advances) max(lastBlow + 0.4f, impact + DEATH_DELAY + deathSeconds - 0.1f) else lastBlow + 0.5f
        end = when {
            outcome.attackerDies || outcome.isRanged -> lastBlow + 0.5f
            else -> returnStart + returnSeconds
        }
        if (isAirRaid && !outcome.attackerDies && !outcome.isExpended) end = 2 * flight + TURN_SECONDS
        if (isAirRaid && outcome.isExpended) end = max(end, impact + TRAIL_SECONDS)
        if (interceptor?.isAircraft == true) end = max(end, interceptAt + AWAY_SECONDS)
        if (outcome.defenderDies && defender != null) end = max(end, impact + DEATH_DELAY + deathSeconds)
        // Those who fall are seen to the end
        if (defender?.wouldLose(outcome.damageToDefender) == true) end = max(end, impact + DEATH_DELAY + QUICK_DEATH_SECONDS)
        if (attacker?.wouldLose(outcome.damageToAttacker) == true) end = max(end, answerImpact + DEATH_DELAY + QUICK_DEATH_SECONDS)
        if (outcome.advances && garrison != null) end = max(end, impact + DEATH_DELAY + deathSeconds)
        if (outcome.attackerDies) end = max(end, answerImpact + DEATH_DELAY + deathSecondsOf(attacker, isQuick = false))
        if (outcome.isWithdrawal) {
            // It has seen them coming, and is under way when the blow lands
            slipStart = max(0.05f, impact - 0.75f)
            slipFrom = Float.NaN
            end = max(end, slipStart + SLIP_SECONDS)
        }
    }

    private fun deathSecondsOf(figure: Figure?, isQuick: Boolean) =
        if (figure?.isAfloat == true) Sinking.seconds(isQuick, speed) else if (isQuick) QUICK_DEATH_SECONDS else DEATH_SECONDS

    /** Of the one that goes down, for what is seen around it. [isAttacker]: or else the defender. */
    fun sinkingSeconds(isAttacker: Boolean) = if (isAttacker) deathSecondsOf(attacker, isQuick = false) else deathSeconds
    val pace get() = speed

    /** Of a sweep that nobody came to meet: it is over the target */
    val hasFoundNobody get() = outcome?.sweep != null && dogfight == 0f && time >= flight
    var isToldNobody = false

    private fun beginSweep(outcome: Outcome, sweep: Sweep) {
        strikeStart = Float.MAX_VALUE
        impact = Float.MAX_VALUE
        if (interceptor?.isAircraft != true && outcome.damageToAttacker == 0) { // nobody came
            dogfight = 0f
            end = 2 * flight + TURN_SECONDS
            return
        }
        dogfight = DOGFIGHT_SECONDS
        // Whoever falls does so last, or the other would shoot at nothing
        val first = flight + 0.42f * dogfight
        val second = flight + 0.86f * dogfight
        interceptAt = if (outcome.attackerDies) second else first
        counterAt = if (interceptor?.isAircraft != true) Float.MAX_VALUE else if (outcome.attackerDies) first else second
        answerImpact = if (outcome.attackerDies) interceptAt else Float.MAX_VALUE
        end = 2 * flight + dogfight
        if (outcome.attackerDies || sweep.dies) end = max(end, second + DEATH_DELAY + DEATH_SECONDS)
    }

    /** Seconds two aircraft circle each other */
    private var dogfight = 0f
    private val isSweep get() = outcome?.sweep != null && dogfight > 0f

    /** Both come to where they meet, chase each other round and go home. [side]: 0 for the attacker, 1 for the other. */
    private fun placeInSweep(time: Float, from: Vector2, side: Int, into: Vector2) {
        val start = MathUtils.atan2(home.x - targetX, home.y - targetZ) + side * PI.toFloat()
        val turned = ((time - flight) / dogfight).coerceIn(0f, 1f)
        val angle = start + turned * 2.6f * PI.toFloat()
        // Closing in on each other
        val radius = DOGFIGHT_RADIUS * (1f - 0.25f * sin(turned * PI.toFloat() * 3f))
        val there = smoothStep(0f, flight, time) * smoothStep(2 * flight + dogfight, flight + dogfight, time)
        into.set(mix(from.x, targetX + MathUtils.sin(angle) * radius, there), mix(from.y, targetZ + MathUtils.cos(angle) * radius * 0.8f, there))
    }

    private fun placeSweeping(figure: Figure, from: Vector2, side: Int, dies: Boolean, hitAt: Float) {
        // The dead go on for a little while and come down where they are
        val moment = if (dies) min(time, hitAt + 0.5f) else time
        placeInSweep(moment + 0.03f, from, side, ahead)
        placeInSweep(moment - 0.03f, from, side, air)
        figure.x = (ahead.x + air.x) / 2
        figure.z = (ahead.y + air.y) / 2
        if (Vector2.len(ahead.x - air.x, ahead.y - air.y) > 0.002f) figure.heading = MathUtils.atan2(ahead.x - air.x, ahead.y - air.y) * MathUtils.radiansToDegrees
        figure.clip = "walk"
        if (time >= hitAt) figure.react(time - hitAt, dies, 0f, 0f, DEATH_SECONDS)
        sweepHeight = smoothStep(0f, flight, time) * smoothStep(2 * flight + dogfight, flight + dogfight, time)
    }

    /** @return whether there is more to show */
    fun advance(delta: Float): Boolean {
        if (outcome == null) {
            waiting += delta
            return waiting < MAX_WAIT
        }
        time += delta * speed
        return time < end
    }

    val shotProgress get() = shotProgress(0f)
    /** Of a shot fired [later] seconds after the first */
    fun shotProgress(later: Float) = (time - shotStart - later) / (impact - shotStart)
    /** Whether anything is seen to fly from one side to the other */
    val isShooting get() = outcome?.let { it.isRanged || it.weapon == Weapon.Shell } == true && !isAirRaid
    val hasFired get() = isShooting && time >= shotStart
    /** A submarine against a ship: it runs through the water, slower than a shell */
    val isTorpedo get() = outcome?.weapon == Weapon.Shell && attacker?.unit?.getBaseUnit()?.unitType == "Submarine" && defender?.isAfloat == true
    private val isNaval get() = attacker?.unit?.getBaseUnit()?.isWaterUnit == true
    private fun hasBigGuns(weapon: Weapon) = weapon == Weapon.Shell && outcome?.isRanged == false && !isAirRaid
    /** Whether the other side fires back with big guns */
    val isAnswering get() = answerImpact < Float.MAX_VALUE && outcome?.let { hasBigGuns(it.answer) } == true
    fun answerProgress(later: Float) = (time - answerImpact - later) / POINT_BLANK_SECONDS + 1f
    val hasDefenderBeenHit get() = outcome != null && time >= impact && !isStopped
    val hasAttackerBeenHit get() = time >= answerImpact

    /** Of a land unit that attacks from a boat, or over the water's edge. To be set before [begin]. */
    var landing: Landing? = null
    /** Waits at the shore for those who have got out of it */
    var boat: Figure? = null
    /** How far the attacker is from the middle of its own tile */
    private var reach = 0f
    /** Whether those who came in a boat are out of it */
    val isAshore get() = landing?.isAshore(reach) == true
    private var chargeSeconds = CHARGE_SECONDS
    /** Of two ships without guns. `null` in all other fights. */
    private var ramming: Ramming? = null
    private var returnSeconds = RETURN_SECONDS

    /** The tiles the attacker crosses on its way to where it attacks, both included */
    var way = IntArray(0)
    /** Steps it has gone along [way] */
    val wayProgress: Float get() {
        val approach = wayThere ?: return max(0f, way.size - 1f)
        approach.at(time + approach.seconds)
        return approach.atProgress
    }
    /** The one under the attacker, -1 as long as nothing has begun */
    val attackerTile: Int get() {
        val outcome = outcome
        if (outcome == null || way.isEmpty()) return -1
        if (time < 0f) return tileOnWay(way, wayProgress)
        return if (outcome.advances && time > returnStart + RETURN_SECONDS / 2) target else way.last()
    }

    /** Puts both sides where they are now, except for the height of the ground */
    fun place() {
        val outcome = outcome ?: return
        val heading = MathUtils.atan2(towards.x, towards.y) * MathUtils.radiansToDegrees
        attacker?.let { placeAttacker(it, outcome, heading) }
        defender?.let { placeDefender(it, outcome, heading) }
        garrison?.let { placeGarrison(it, outcome, heading) }
        interceptor?.takeIf { it.isAircraft }?.let(::placeInterceptor)
    }

    private fun placeAttacker(figure: Figure, outcome: Outcome, heading: Float) {
        figure.stand()
        figure.heading = heading
        if (isAirRaid) return placeAircraft(figure, outcome)
        if (time < 0f) { // on the way
            val approach = wayThere!!
            approach.at(time + approach.seconds)
            figure.x = approach.atX
            figure.z = approach.atZ
            figure.heading = MathUtils.atan2(approach.alongX, approach.alongZ) * MathUtils.radiansToDegrees
            figure.clip = "walk"
            return
        }
        if (isNaval && outcome.isGunpowder && !isTorpedo) figure.heading = heading + BROADSIDE
        reach = 0f
        if (!outcome.isRanged) {
            val usual = ramming?.let { distance - it.apart(unitScale) } ?: usualContact(outcome)
            val contact = landing?.contact(usual, closest) ?: usual
            val charge = (time / chargeSeconds).coerceIn(0f, 1f)
            // Those who come running do not stop first
            reach = contact * if (ramming != null) charge * charge // fastest at the end
                else if (wayThere == null) smoothStep(0f, 1f, charge) else mix(charge, charge * (2f - charge), 0.7f)
            if (time < chargeSeconds) figure.clip = "walk"
            if (!outcome.attackerDies) {
                val t = smoothStep(returnStart, returnStart + returnSeconds, time)
                reach = mix(reach, if (outcome.advances) distance else 0f, t)
                if (time > returnStart && t < 1f) figure.clip = "walk"
            }
        }
        if (time >= strikeStart && time < strikeStart + STRIKE_SECONDS) {
            figure.clip = "attack"
            figure.clipTime = time - strikeStart
        }
        figure.x = wayX.last() + towards.x * reach
        figure.z = wayZ.last() + towards.y * reach
        boat?.let {
            val out = min(reach, landing?.mooring ?: reach)
            it.stand()
            it.heading = heading
            it.x = wayX.last() + towards.x * out
            it.z = wayZ.last() + towards.y * out
        }
        if (hasAttackerBeenHit) {
            figure.lose(outcome.damageToAttacker, time - answerImpact)
            figure.react(time - answerImpact, outcome.attackerDies, -towards.x, -towards.y, deathSecondsOf(figure, isQuick = false))
        }
    }

    /** How far from the middle of its own tile an attacker goes for the blow */
    private fun usualContact(outcome: Outcome) = distance -
        if (isNaval && outcome.isGunpowder) min(distance, BROADSIDE_DISTANCE) else if (cityFront > 0f) cityFront else if (outcome.isGunpowder) FIRE_DISTANCE else CONTACT_DISTANCE * unitScale
    /** No further than this, or they would stand among the others */
    private val closest get() = distance - if (cityFront > 0f) cityFront else CLOSEST_DISTANCE * unitScale

    /** Where an aircraft would be now without the fight. It sets off from there and returns to it. */
    val home = Vector2()
    /** How near an aircraft is to its target, 0 to 1 */
    var approach = 0f
        private set

    /** There, over the target, round in a turn and home */
    private fun placeAircraft(figure: Figure, outcome: Outcome) {
        if (isSweep) {
            placeSweeping(figure, home, 0, outcome.attackerDies, interceptAt)
            approach = sweepHeight
            return
        }
        figure.clip = "walk"
        if (!isStopped && time >= strikeStart && time < strikeStart + STRIKE_SECONDS) {
            figure.clip = "attack"
            figure.clipTime = time - strikeStart
        }
        val wayX = targetX - home.x
        val wayZ = targetZ - home.y
        val far = max(0.01f, Vector2.len(wayX, wayZ))
        val turn = smoothStep(flight + 0.1f, flight + TURN_SECONDS, time)
        figure.heading = MathUtils.atan2(wayX, wayZ) * MathUtils.radiansToDegrees + 180f * turn
        val out = (time / flight).coerceIn(0f, 1f)
        val back = ((time - flight - TURN_SECONDS) / flight).coerceIn(0f, 1f)
        approach = smoothStep(0f, 1f, out - back)
        if (interceptAt < Float.MAX_VALUE) approach = max(approach, smoothStep(0f, 0.4f, out - back)) // to be seen before it comes to that
        placeInAir(time, air)
        figure.x = air.x
        figure.z = air.y
        if (hasBeenIntercepted && !isStopped && time < interceptAt + 0.5f) figure.flash = smoothStep(0.5f, 0f, time - interceptAt) * 0.5f
        if (outcome.isExpended && time >= impact) figure.alpha = 0f
        else if (hasAttackerBeenHit) figure.react(time - answerImpact, outcome.attackerDies, 0f, 0f, DEATH_SECONDS)
    }

    val isMissile get() = isAirRaid && !isSweep && outcome?.isExpended == true
    /** Share of its way that a missile has behind it */
    val missileProgress get() = (time / flight).coerceIn(0f, 1f)
    /** How much is left of the smoke it left at a [share] of its way, 0 to 1 */
    fun trailAt(share: Float) = smoothStep(TRAIL_SECONDS, 0.2f, time - share * flight)

    private val air = Vector2()
    /** Where the attacking aircraft is at a moment */
    private fun placeInAir(time: Float, into: Vector2) {
        val wayX = targetX - home.x
        val wayZ = targetZ - home.y
        val far = max(0.01f, Vector2.len(wayX, wayZ))
        val out = (time / flight).coerceIn(0f, 1f)
        val back = ((time - flight - TURN_SECONDS) / flight).coerceIn(0f, 1f)
        // The turn bulges out beyond the target and to one side
        val bulge = sin(smoothStep(flight + 0.1f, flight + TURN_SECONDS, time) * PI.toFloat())
        into.set(
            home.x + wayX * (out - back) + (wayX * 0.7f - wayZ * 0.6f) / far * bulge,
            home.y + wayZ * (out - back) + (wayZ * 0.7f + wayX * 0.6f) / far * bulge
        )
    }

    /** Like [home], of the interceptor */
    val interceptorHome = Vector2()
    /** How far the interceptor is with its attack: 0 at its base, 1 at the enemy */
    var pursuit = 0f
        private set
    /** Its height over the enemy, from 1 to 0, as it comes down on it */
    var dive = 1f
        private set
    private val ahead = Vector2()

    private fun placeInterceptor(figure: Figure) {
        val sweep = outcome?.sweep
        if (sweep != null) {
            placeSweeping(figure, interceptorHome, 1, sweep.dies, counterAt)
            pursuit = sweepHeight
            dive = 0f
            return
        }
        figure.clip = if (isInterceptorFiring) "attack" else "walk"
        figure.clipTime = STRIKE_AT * (burstTime / BURST_BEFORE)
        placeChase(time + 0.04f, ahead)
        placeChase(time, air)
        figure.x = air.x
        figure.z = air.y
        if (Vector2.len(ahead.x - air.x, ahead.y - air.y) > 0.002f) figure.heading = MathUtils.atan2(ahead.x - air.x, ahead.y - air.y) * MathUtils.radiansToDegrees
        pursuit = smoothStep(0f, interceptAt * 0.45f, time) * smoothStep(interceptAt + AWAY_SECONDS, interceptAt + 0.7f * AWAY_SECONDS, time)
        dive = max(smoothStep(interceptAt - 0.1f, interceptAt - 1.1f, time), smoothStep(interceptAt + 0.1f, interceptAt + 0.7f, time) * 0.6f)
    }

    /** From its base in behind the enemy, past it once it has fired, and home in a wide turn */
    private fun placeChase(time: Float, into: Vector2) {
        placeInAir(time, into)
        val far = max(0.01f, Vector2.len(targetX - home.x, targetZ - home.y))
        val alongX = (targetX - home.x) / far
        val alongZ = (targetZ - home.y) / far
        // To the side it comes from
        val side = if ((interceptorHome.x - home.x) * -alongZ + (interceptorHome.y - home.y) * alongX >= 0f) 1f else -1f
        val passed = smoothStep(interceptAt - 0.05f, interceptAt + 0.9f, time)
        val behind = mix(-1.15f, 1.3f, passed)
        val aside = side * (0.45f + 1.5f * passed * passed)
        val near = smoothStep(0f, interceptAt - BURST_BEFORE, time) * smoothStep(interceptAt + AWAY_SECONDS, interceptAt + 0.35f, time)
        into.set(
            mix(interceptorHome.x, into.x + alongX * behind - alongZ * aside, near),
            mix(interceptorHome.y, into.y + alongZ * behind + alongX * aside, near)
        )
    }

    private fun placeDefender(figure: Figure, outcome: Outcome, heading: Float) {
        figure.stand()
        figure.x = targetX + figure.offsetX
        figure.z = targetZ + figure.offsetZ
        // Turns round when it sees them coming
        if (time < 0f) return
        if (outcome.isWithdrawal) return slipAway(figure)
        ramming?.let { ramming ->
            // She tries to get away and is caught in the after part of her side
            val gone = ramming.flight(unitScale) * smoothStep(0f, impact, time) * if (outcome.defenderDies) 1f else 1f - smoothStep(returnStart, returnStart + returnSeconds, time)
            figure.heading = ramming.heading
            figure.x += MathUtils.sinDeg(ramming.heading) * gone
            figure.z += MathUtils.cosDeg(ramming.heading) * gone
            if (time < impact) figure.clip = "walk"
            if (hasDefenderBeenHit && outcome.damageToDefender > 0) {
                figure.lose(outcome.damageToDefender, time - impact)
                figure.react(time - impact, outcome.defenderDies, towards.x, towards.y, deathSeconds)
            }
            return
        }
        figure.heading = heading + 180f + if (outcome.answer == Weapon.Shell && figure.unit.getBaseUnit().isWaterUnit) BROADSIDE else 0f
        if (time >= answerStart && time < answerStart + STRIKE_SECONDS) {
            figure.clip = "attack"
            figure.clipTime = time - answerStart
        }
        if (hasDefenderBeenHit && outcome.damageToDefender > 0) {
            figure.lose(outcome.damageToDefender, time - impact)
            figure.react(time - impact, outcome.defenderDies, towards.x, towards.y, deathSeconds)
        }
    }

    /** Puts the helm over, then makes off */
    private fun slipAway(figure: Figure) {
        val refuge = refuge ?: return
        val t = ((time - slipStart) / SLIP_SECONDS).coerceIn(0f, 1f)
        if (slipFrom.isNaN()) slipFrom = figure.facing
        var turn = (MathUtils.atan2(refuge.x, refuge.y) * MathUtils.radiansToDegrees - slipFrom).mod(360f)
        if (turn > 180f) turn -= 360f
        figure.heading = slipFrom + turn * smoothStep(0f, 0.5f, t)
        val way = smoothStep(0.10f, 1f, t)
        figure.x += (refuge.x - figure.offsetX) * way
        figure.z += (refuge.y - figure.offsetZ) * way
        if (t > 0f && t < 1f) figure.clip = "walk"
        if (isRefugeHidden) figure.alpha = 1f - smoothStep(0.6f, 0.95f, t)
    }

    /** Runs to the side of the town that is attacked, strikes back and returns. Archers do so from where they are. */
    private fun placeGarrison(figure: Figure, outcome: Outcome, heading: Float) {
        figure.stand()
        val sally = sally
        val isCaptured = outcome.advances
        val out = if (sally == null) 0f else smoothStep(0f, CHARGE_SECONDS, time)
        val back = if (sally == null || isCaptured) 0f else smoothStep(returnStart, returnStart + RETURN_SECONDS, time)
        val share = out * (1f - back)
        figure.x = targetX + mix(figure.offsetX, sally?.x ?: 0f, share)
        figure.z = targetZ + mix(figure.offsetZ, sally?.y ?: 0f, share)
        if (time < 0f) return
        if (back < 1f) figure.heading = heading + 180f
        if (sally != null) {
            val wayBack = MathUtils.atan2(figure.offsetX - sally.x, figure.offsetZ - sally.y) * MathUtils.radiansToDegrees
            if (out < 1f) figure.heading = wayBack + 180f else if (back > 0f && back < 1f) figure.heading = wayBack
            if (out < 1f || back > 0f && back < 1f) figure.clip = "walk"
        }
        val strike = (if (answerImpact < Float.MAX_VALUE) answerImpact else impact + 0.12f) - STRIKE_AT
        if (time >= strike && time < strike + STRIKE_SECONDS && back == 0f) {
            figure.clip = "attack"
            figure.clipTime = time - strike
        }
        if (hasDefenderBeenHit) figure.react(time - impact, isCaptured, towards.x, towards.y, deathSeconds)
    }

    companion object {
        /** From the middle of a city to where its garrison meets the attackers, and from there to them */
        private const val MEETING_PLACE = 0.86f
        private const val CITY_CONTACT = 0.58f
        /** When a blow lands in the models' `attack` clips, and how long these are */
        const val STRIKE_AT = 0.42f
        const val LOOSE_AT = 0.5f
        const val STRIKE_SECONDS = 0.9f
        /** Of the `die` clip, whose last moment is held, and with the time to lie there and sink away */
        const val DIE_CLIP_SECONDS = 1.2f
        const val DEATH_SECONDS = 1.9f
        const val QUICK_DEATH_SECONDS = 1.35f
        private const val HIT_CLIP_SECONDS = 0.5f
        private const val DEATH_DELAY = 0.1f
        /** For a defender that withdraws to turn and get to the next tile */
        const val SLIP_SECONDS = 1.7f
        /** Of an aircraft, over its target */
        private const val TURN_SECONDS = 0.7f
        private const val CHARGE_SECONDS = 0.50f
        private const val MOUNTED_CHARGE_SECONDS = 0.38f
        /** How long the smoke behind a missile can be seen */
        const val TRAIL_SECONDS = 1.6f
        private const val RETURN_SECONDS = 0.60f
        private const val LANDING_SECONDS = 0.9f
        private const val CLOSEST_DISTANCE = 0.70f
        /** Between the middles of two units of full size in close combat */
        private const val CONTACT_DISTANCE = 1.15f
        /** Those with firearms only come a little closer */
        private const val FIRE_DISTANCE = 1.40f
        /** Degrees ships turn away from their target for all their guns to bear */
        private const val BROADSIDE = 62f
        /** Between two ships, or a ship and a town, that fire at each other */
        private const val BROADSIDE_DISTANCE = 1.62f
        /** Of a shell between those who have come that close */
        private const val POINT_BLANK_SECONDS = 0.30f
        /** Seconds an interceptor fires before the enemy is hit, and takes to get home afterwards */
        private const val BURST_BEFORE = 0.55f
        private const val DOGFIGHT_SECONDS = 3.2f
        private const val DOGFIGHT_RADIUS = 1.45f
        private const val AWAY_SECONDS = 2.2f
        /** How far on its way home an aircraft is when its own damage is told */
        private const val PAST_TARGET = 4.5f
        private const val SPEED_OF_OTHERS = 1.5f
        /** The more there is to see in one go, the faster, so that a great battle does not keep the player waiting */
        fun speedOfOthers(count: Int) = SPEED_OF_OTHERS * (count / 3f).coerceIn(1f, 1.8f)
        /** Of a fight involving the player in the replay: the first two at full length, later ones brisker, the loss of a city never
         *  @param before How many such fights the turn's replay has before this one */
        fun speedOfOurs(before: Int, isLoss: Boolean) = if (before < 2 || isLoss) 1f else 1.5f
        private const val MAX_WAIT = 1f

        /** Staggers back from a blow, or falls, lies there for a moment and sinks away */
        private fun Figure.react(since: Float, dies: Boolean, pushX: Float, pushZ: Float, deathSeconds: Float) {
            flash = smoothStep(0.30f, 0f, since) * 0.4f
            if (dies) {
                deathTime = max(0f, since - DEATH_DELAY)
                clip = "die"
                sinkSeconds = deathSeconds
                // The sea closes over ships
                alpha = if (isAfloat) smoothStep(deathSeconds, deathSeconds - 0.08f, deathTime) else smoothStep(deathSeconds, deathSeconds - 0.45f, deathTime)
                return
            }
            // Unless it is striking back already
            if (since < HIT_CLIP_SECONDS && clip != "attack") {
                clip = "hit"
                clipTime = since
            }
            val jolt = if (since < 0.45f) sin(since / 0.45f * PI.toFloat()) else 0f
            x += pushX * jolt * 0.12f
            z += pushZ * jolt * 0.12f
        }

        /** The moment of the `die` clip for figure number [index] of a dying unit. They do not all drop at once. */
        fun dieClipTime(deathTime: Float, index: Int) = (deathTime - index * 0.11f).coerceIn(0f, DIE_CLIP_SECONDS - 0.01f)
    }
}
