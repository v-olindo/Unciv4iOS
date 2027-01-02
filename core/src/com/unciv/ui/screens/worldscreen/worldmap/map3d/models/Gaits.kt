package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.g3d.model.Animation
import com.badlogic.gdx.graphics.g3d.model.NodePart
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.atan2
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt
import kotlin.math.tanh

/** How people of a kind get along. Everything else about their gait follows from their speed and the land. See `docs/ios-port/Unit-locomotion.md`. */
enum class Bearing(
    /** Seconds from one tile to the next at the usual zoom */
    val secondsPerTile: Float,
    /** Furthest anyone of the group lags behind the first, in seconds */
    val straggling: Float,
    /** Degrees the trunk leans forward at full speed */
    val lean: Float,
    /** Of the leg's length, how far the hips are lowered */
    val crouch: Float,
    /** Degrees the arms swing. What is in the hands holds them back. */
    val swing: Float,
    /** Longest stride, both steps together, in lengths of the leg */
    val longest: Float
) {
    /** Loose order, everybody at their own pace: warriors, marauders */
    Warband(0.76f, 0.20f, 13f, 0.05f, 30f, 3.9f),
    /** Shields and armour, still a company */
    Heavy(0.80f, 0.09f, 9f, 0.03f, 20f, 3.3f),
    /** Shoulder to shoulder and in step */
    Drilled(0.82f, 0f, 3f, 0f, 20f, 2.7f),
    /** Archers and scouts: bent low, light on their feet */
    Skirmisher(0.73f, 0.22f, 17f, 0.08f, 26f, 3.8f),
    /** Riflemen since the World Wars: low, rifle across the chest */
    Modern(0.74f, 0.16f, 19f, 0.09f, 10f, 3.6f),
    Skier(0.66f, 0.12f, 16f, 0.10f, 12f, 4.4f),
    /** Settlers and workers under their loads */
    Burdened(0.84f, 0f, 12f, 0.04f, 20f, 2.8f),
    /** Great people do not run, they stride */
    Dignified(0.86f, 0f, 3f, 0f, 24f, 2.7f),
    Robot(0.92f, 0f, 4f, 0.04f, 14f, 2.9f),
    Rider(0.58f, 0.13f, 0f, 0f, 0f, 4.2f),
    Camel(0.66f, 0.14f, 0f, 0f, 0f, 3.2f),
    Elephant(0.95f, 0f, 0f, 0f, 0f, 2.3f),
    Chariot(0.62f, 0f, 0f, 0f, 0f, 4.0f),
    /** People who push a siege engine or a gun */
    Crew(1.10f, 0f, 20f, 0.06f, 0f, 2.1f),
    Tracked(0.70f, 0f, 0f, 0f, 0f, 1f),
    Ship(0.80f, 0f, 0f, 0f, 0f, 1f),
    Aircraft(0f, 0f, 0f, 0f, 0f, 1f);

    val isOnFoot get() = ordinal <= Robot.ordinal
    val isRidden get() = this == Rider || this == Camel || this == Elephant || this == Chariot
    /** Lies along the slope as a whole */
    val isLong get() = isRidden || this == Crew || this == Tracked
}

/** One person, or one machine, at one moment of its way. Written by the map for each before it is posed. Lengths are those of the model. */
class Step {
    /** Of the cycle in which every foot takes one step, 0 to 1 */
    var phase = 0f
    /** Way covered in one cycle */
    var stride = 0f
    /** In lengths of the leg per second. About 1.5 is a walk, 4 a run. */
    var speed = 0f
    /** How far the ground rises over a way of 1, ahead */
    var grade = 0f
    /** 0 on a meadow, 1 on a steep slope or in deep snow */
    var strain = 0f
    /** Degrees a second to the left, or negative */
    var turning = 0f
    /** Lengths of the leg per second, per second */
    var acceleration = 0f
    /** All the way since it began, for wheels */
    var travelled = 0f
    /** Seconds since it has stopped, or negative */
    var halted = -1f
    /** 0 to 1, what the way has taken out of them */
    var weariness = 0f
    /** Between 0 and 1, another one for each */
    var chance = 0f
    /** Which of a group */
    var index = 0
    /** Which of the three outfits it wears: what is in the hands depends on it */
    var outfit = 0
    var time = 0f
    var bearing = Bearing.Warband
}

/**
 *  Works out how the bones of one model stand while it moves.
 *
 *  Feet are put on the ground first, and the legs reach for them: a foot that is down moves back exactly as fast as the body moves forward, so it stays where it is on the map.
 *  Wheels and tracks turn by the way covered. Hips, trunk, arms, heads and tails follow from that.
 */
class Gaits(part: NodePart, clips: Array<Animation>,
            /** The bone of its rear axle has the things that lie around it, see [EngineParts] */
            private val hasStores: Boolean = false,
            /** Or else its crew has to carry it */
            private val hasWheels: Boolean = true,
            /** Wheels that are there only on the way */
            private val hasCarriage: Boolean = false,
            /** Where people hold an engine whose arms are of one piece */
            private val gripY: Float = 0f, private val gripZ: Float = 0f,
            /** Something hangs from the left hand, as it does while they stand */
            private val hasBag: Boolean = false) {
    val skeleton = GaitSkeleton(part, clips)
    private fun bone(name: String) = skeleton.find(name)

    private val hips = bone("hips")
    private val torso = bone("torso")
    private val head = bone("head")
    private val armR = bone("armR")
    private val foreR = bone("foreR")
    private val armL = bone("armL")
    private val foreL = bone("foreL")
    private val handR = bone("handR")
    private val handL = bone("handL")
    private val gun = bone("gun")
    private val body = bone("body")
    private val neck = bone("neck")
    private val tail = bone("tail")
    private val trunk = bone("trunk")
    private val trunkTip = bone("trunkTip")
    private val earR = bone("earR")
    private val earL = bone("earL")
    private val car = bone("car")
    private val axle = bone("axle")
    /** What a crew pushes */
    private val frame = max(bone("frame"), bone("shed"))
    private val engine = intArrayOf(bone("axleF"), bone("axleB"))
    private val mate = intArrayOf(bone("b_torso"), bone("b_head"), bone("b_armR"), bone("b_foreR"))
    private val barrel = bone("barrel")
    private val throwingArm = bone("arm")
    private val weight = bone("weight")
    private val log = bone("ram")
    private val hull = bone("hull")
    private val turret = bone("turret")
    private val upperRun = bone("upper")
    private val lowerRun = bone("lower")
    private val wheels = (0..11).map { bone("axle$it") }.filter { it >= 0 }.toIntArray()
    private val oarsR = bone("oarsR")
    private val oarsL = bone("oarsL")
    private val rowers = bone("rowers")
    private val sail = bone("sail")
    private val helm = bone("steer")
    private val plane = bone("plane")
    private val rotor = bone("rotor")
    private val tailRotor = bone("tail")
    private val props = (0..3).map { bone("prop$it") }.filter { it >= 0 }.toIntArray()

    /** Upper and lower part of a leg, where it is at rest */
    private inner class Leg(upperName: String, lowerName: String, footName: String = "") {
        val upper = bone(upperName)
        val lower = bone(lowerName)
        /** Or below 0: shin and foot are one */
        val foot = bone(footName)
        val y = skeleton.y(upper)
        val z = skeleton.z(upper)
        val bendY = skeleton.y(lower)
        val bendZ = skeleton.z(lower)
        val thigh = length(y - bendY, z - bendZ)
        /** Down to the sole */
        val shin = bendY
        val reach = thigh + shin
        /** From the knee to the ankle, and how the shin is turned at rest. Without an ankle the shin goes straight down to the sole. */
        val ankleY = if (foot < 0) 0f else skeleton.y(foot)
        val calf = if (foot < 0) shin else length(bendY - ankleY, skeleton.z(foot) - bendZ)
        val calfTurn = if (foot < 0) 0f else atan2(-(skeleton.z(foot) - bendZ), bendY - ankleY) * MathUtils.radiansToDegrees
        val full = if (foot < 0) reach else thigh + calf
        /** Turn of the thigh at rest against one that hangs straight down */
        val restTurn = atan2(-(bendZ - z), y - bendY) * MathUtils.radiansToDegrees
        /** Where it stands, ahead or behind */
        val standZ = if (foot < 0) bendZ else skeleton.z(foot)
        /** Hocks bend backwards: 1 for knees, -1 for them. Animals without ankles have knees all round. */
        val way = if (foot >= 0 && bendZ < z + (standZ - z) * (y - bendY) / max(0.01f, y - ankleY) - 0.02f) -1f else 1f
        /** Turn of the shin last time: where the sole touches the ground depends on it */
        var lastTurn = 0f
        /** The same of the thigh, in degrees from where it is at rest: forward is less */
        var thighNow = 0f
    }

    private val people = if (bone("legR") >= 0 && bone("shinR") >= 0 && hips >= 0) arrayOf(Leg("legR", "shinR", "footR"), Leg("legL", "shinL", "footL")) else emptyArray()
    /** Fore right, fore left, hind right, hind left */
    private val animal = if (body >= 0 && bone("foreLegR") >= 0) arrayOf(Leg("foreLegR", "foreShinR", "foreFootR"), Leg("foreLegL", "foreShinL", "foreFootL"), Leg("hindLegR", "hindShinR", "hindFootR"), Leg("hindLegL", "hindShinL", "hindFootL")) else emptyArray()

    /** Modelled and animated in Blender, with every joint of a horse: see [mounted] */
    private val isMount = skeleton.isRidden
    private inner class Limb(upper: String, lower: String, cannon: String, hoof: String) {
        val upper = bone(upper)
        val lower = bone(lower)
        val cannon = bone(cannon)
        val hoof = bone(hoof)
        val thigh = if (isMount) length(skeleton.y(this.upper) - skeleton.y(this.lower), skeleton.z(this.upper) - skeleton.z(this.lower)) else 0f
        val calf = if (isMount) length(skeleton.y(this.lower) - skeleton.y(this.cannon), skeleton.z(this.lower) - skeleton.z(this.cannon)) else 0f
        /** Which way stifle or elbow look */
        val bend = if (upper.startsWith("hind")) 1f else -1f
        val isHind = bend > 0f
    }
    private val limbs = if (isMount) arrayOf(Limb("foreLegR", "foreArmR", "foreShinR", "foreHoofR"), Limb("foreLegL", "foreArmL", "foreShinL", "foreHoofL"),
        Limb("hindLegR", "hindGaskinR", "hindShinR", "hindHoofR"), Limb("hindLegL", "hindGaskinL", "hindShinL", "hindHoofL")) else emptyArray()
    private val cloak = bone("cloak")
    private val neck2 = bone("neck2")
    private val poll = bone("poll")
    /** Of the second horse of a team, which shares trunk and legs with the first */
    private val otherNeck = bone("b_neck")
    private val from = Vector3()
    private val to = Vector3()
    private val on = Vector3()

    /** Kind of thing it is, whatever its name. `null`: no idea, its walk clip has to do. */
    val usual: Bearing? = when {
        frame >= 0 && people.isNotEmpty() -> Bearing.Crew
        car >= 0 && animal.isNotEmpty() -> Bearing.Chariot
        trunk >= 0 && animal.isNotEmpty() -> Bearing.Elephant
        isMount -> Bearing.Rider
        // A horse carries its tail higher against its body. Size tells nothing: generals ride larger ones.
        animal.isNotEmpty() -> if (skeleton.y(tail) < 1.13f * skeleton.y(body)) Bearing.Camel else Bearing.Rider
        people.isNotEmpty() -> if (skeleton.y(hips) > 0.9f) Bearing.Robot else if (gun >= 0) Bearing.Modern else Bearing.Warband
        hull >= 0 && lowerRun >= 0 -> Bearing.Tracked
        hull >= 0 -> Bearing.Ship
        plane >= 0 -> Bearing.Aircraft
        else -> null
    }

    /** Of whoever walks, for strides */
    val leg = if (isMount) skeleton.y(bone("foreArmR")) else if (animal.isNotEmpty()) animal[0].reach else if (people.isNotEmpty()) people[0].reach else 1f
    /** From the foremost to the rearmost thing on the ground */
    val wheelbase = when {
        isMount && axle >= 0 -> skeleton.z(bone("foreHoofR")) - skeleton.z(axle)
        animal.isNotEmpty() -> animal[0].bendZ - animal[2].bendZ + if (axle >= 0) 0.35f else 0f
        engine[0] >= 0 -> skeleton.z(engine[0]) - skeleton.z(hips)
        wheels.size > 1 -> wheels.maxOf(skeleton::z) - wheels.minOf(skeleton::z)
        else -> 0.4f
    }

    /** An arm that holds on to what is pushed, wherever the shoulder goes */
    private inner class Arm(val trunk: Int, val upper: Int, val lower: Int) {
        private val upperLength = length(skeleton.y(upper) - skeleton.y(lower), skeleton.x(upper) - skeleton.x(lower))
        private val lowerLength = upperLength * 0.95f
        private val longest = (upperLength + lowerLength) * 0.995f
        private val handY: Float
        private val handZ: Float
        private val straight: Float
        private val pointing: Float
        private val shoulder: Float
        private val elbow: Float
        private val sideways2: Float

        init {
            // Where the hand is in the clip
            val bones = FloatArray(skeleton.count * 16)
            val at = Vector3()
            skeleton.begin(GaitSkeleton.READY)
            skeleton.finish(bones, 1f)
            skeleton.placeOf(lower, skeleton.x(lower), skeleton.y(lower) - lowerLength, skeleton.z(lower) + lowerLength * 0.07f, bones, at)
            handY = at.y
            handZ = at.z
            val handX = at.x
            skeleton.placeOf(upper, skeleton.x(upper), skeleton.y(upper), skeleton.z(upper), bones, at)
            sideways2 = (handX - at.x) * (handX - at.x)
            straight = min(longest, sqrt((handY - at.y) * (handY - at.y) + (handZ - at.z) * (handZ - at.z) + sideways2))
            pointing = atan2(at.z - handZ, at.y - handY) * MathUtils.radiansToDegrees
            shoulder = angle(upperLength, straight, lowerLength)
            elbow = shoulder + angle(lowerLength, straight, upperLength)
        }

        /**
         *  @param lean of the trunk now, in all, and what it is in the clip
         *  @param rootY,rootZ how far the hips have moved
         *  @param dy,dz how far the hand is to be moved
         */
        fun hold(lean: Float, before: Float, rootY: Float, rootZ: Float, dy: Float, dz: Float) {
            val up = skeleton.y(upper) - skeleton.y(trunk)
            val y = skeleton.y(trunk) + rootY + up * MathUtils.cosDeg(lean)
            val z = skeleton.z(trunk) + rootZ + up * MathUtils.sinDeg(lean)
            val toY = handY + dy - y
            val toZ = handZ + dz - z
            val far = min(longest, sqrt(toY * toY + toZ * toZ + sideways2))
            val now = atan2(-toZ, -toY) * MathUtils.radiansToDegrees
            val atShoulder = angle(upperLength, far, lowerLength)
            val atElbow = atShoulder + angle(lowerLength, far, upperLength)
            var turn = (now - pointing) % 360f
            if (turn > 180f) turn -= 360f else if (turn < -180f) turn += 360f
            skeleton.turn(upper, turn - (lean - before) + atShoulder - shoulder)
            skeleton.turn(lower, elbow - atElbow)
        }
    }

    /** Of people at an engine: both arms of all of them as one, see [EngineParts]. They cannot bend, so the shoulders have to stay at arm's length. */
    private val stretched = bone(EngineParts.REACH)
    private var armLength = 0f
    private var armTurn = 0f

    init {
        if (stretched >= 0) {
            val bones = FloatArray(skeleton.count * 16)
            val at = Vector3()
            skeleton.begin(GaitSkeleton.READY)
            skeleton.finish(bones, 1f)
            skeleton.placeOf(stretched, 0f, skeleton.y(stretched) - 0.045f, skeleton.z(stretched) + 0.40f, bones, at)
            val handY = at.y
            val handZ = at.z
            skeleton.placeOf(stretched, 0f, skeleton.y(stretched), skeleton.z(stretched), bones, at)
            armLength = length(handY - at.y, handZ - at.z)
            armTurn = atan2(at.z - handZ, at.y - handY) * MathUtils.radiansToDegrees
        }
    }

    private val pushing = if (frame >= 0 && armR >= 0) arrayOf(Arm(torso, armR, foreR), Arm(torso, armL, foreL), Arm(mate[0], mate[2], mate[3]), Arm(mate[0], bone("b_armL"), bone("b_foreL"))) else emptyArray()

    /** Links of a track look the same again after this */
    private val link: Float = clips.firstOrNull { it.id == "walk" }?.nodeAnimations?.firstOrNull { it.node.id == "upper" }?.translation?.let { keys ->
        if (keys.isEmpty) 0f else (0 until keys.size).maxOf { keys[it].value.z } - (0 until keys.size).minOf { keys[it].value.z }
    } ?: 0f

    fun pose(step: Step, out: FloatArray, share: Float) {
        val bearing = step.bearing
        skeleton.begin(GaitSkeleton.READY)
        when {
            bearing == Bearing.Crew && frame >= 0 -> crew(step)
            bearing == Bearing.Tracked && hull >= 0 -> tracked(step)
            hull >= 0 -> ship(step)
            plane >= 0 -> aircraft(step)
            isMount -> mounted(step)
            animal.isNotEmpty() -> ridden(step)
            people.isNotEmpty() -> onFoot(step)
        }
        skeleton.finish(out, share)
    }

    //region Legs

    /**
     *  Puts the sole of a leg on a place, bending the knee forward as far as needed.
     *  @param hipY,hipZ where it begins now
     *  @param pitch of what it hangs on, in degrees
     *  @param toe,heel how far the sole reaches from under the ankle
     *  @param folds degrees by which it is bent back in the air, as hooves are
     *  @param rolls how much of the foot's own tilt is made up for: all of it on the ground, none in the air
     */
    private fun reachFor(leg: Leg, hipY: Float, hipZ: Float, footY: Float, footZ: Float, pitch: Float, toe: Float, heel: Float, rolls: Float, grade: Float = 0f, folds: Float = 0f) {
        var thighTurn = 0f
        var shinTurn = leg.lastTurn
        // An ankle keeps the sole down, though not all the way: heels come down first and leave first. In the air toes hang.
        val stiff = if (leg.foot < 0) 1f else mix(0.75f, ANKLE, rolls)
        val slope = if (leg.foot < 0) 0f else MathUtils.atanDeg(grade) * rolls
        for (round in 0..1) {
            val tilt = MathUtils.sinDeg((shinTurn - leg.calfTurn) * stiff)
            val lift = max(toe * tilt, -heel * tilt) * rolls
            val dy = hipY - (footY + lift + leg.ankleY)
            val dz = footZ - hipZ
            val away = sqrt(dy * dy + dz * dz)
            var far = min(away, leg.full * 0.9995f)
            // A knee would snap straight and back while a hoof flies past: in the air it is never quite stretched
            if (folds > 0f) far = mix(far, min(away, leg.full * (0.88f + 0.115f * tanh((away / leg.full - 0.88f) / 0.115f))), 1 - rolls)
            val towards = atan2(-dz, dy) * MathUtils.radiansToDegrees
            thighTurn = towards - leg.way * angle(leg.thigh, far, leg.calf)
            shinTurn = towards + leg.way * angle(leg.calf, far, leg.thigh)
        }
        leg.lastTurn = shinTurn
        leg.thighNow = thighTurn - leg.restTurn - pitch
        skeleton.straighten(leg.upper)
        skeleton.straighten(leg.lower)
        skeleton.turn(leg.upper, leg.thighNow)
        skeleton.turn(leg.lower, shinTurn - leg.calfTurn - thighTurn + leg.restTurn)
        if (leg.foot >= 0) {
            skeleton.straighten(leg.foot)
            skeleton.turn(leg.foot, -(shinTurn - leg.calfTurn) * (1 - stiff) - slope + folds * (1 - rolls))
        }
    }

    /** Between the sides [a] and [b] of a triangle, across from [c] */
    private fun angle(a: Float, b: Float, c: Float) = acos(((a * a + b * b - c * c) / (2 * a * b)).coerceIn(-1f, 1f)) * MathUtils.radiansToDegrees

    // Where a foot is, by its own phase
    private var footZ = 0f
    private var footLift = 0f
    /** 1 on the ground, less in the air, without a jump in between */
    private var footRoll = 1f

    /** @param step way the foot is on the ground for @param duty share of the time it is */
    private fun foot(phase: Float, duty: Float, step: Float, lift: Float) {
        val p = phase - floor(phase)
        if (p < duty) {
            footZ = step * (0.5f - p / duty)
            footLift = 0f
            footRoll = 1f
            return
        }
        val k = (p - duty) / (1 - duty)
        footZ = step * (-0.5f + (1 - MathUtils.cos(k * PI_F)) / 2)
        // Up quickly, down gently
        footLift = lift * MathUtils.sin(PI_F * k * (1.35f - 0.35f * k))
        footRoll = 1f - MathUtils.sin(PI_F * k)
    }

    /** How high the hip may be over a foot so far ahead or behind, without quite stretching the leg. More and more while the foot is in the air. */
    private fun reachable(length: Float, z: Float) = sqrt(max(0.05f * length * length, length * length * 0.978f - z * z)) + 0.35f * length * (1f - footRoll)

    //endregion
    //region People on foot

    private val acting = intArrayOf(torso, head, armR, armL, foreR, foreL, handR, handL, bone("hair"))
    /** The four sides of a kilt, hinged at the belt */
    private val skirtF = bone("skirtF")
    private val skirtB = bone("skirtB")
    private val skirtR = bone("skirtR")
    private val skirtL = bone("skirtL")
    private val kilt = intArrayOf(skirtF, skirtB, skirtR, skirtL)

    /** How far a side of a kilt turns to lie on a thigh that is turned by [thigh] degrees: as `lifted` in studio/rig.py */
    private fun lifted(thigh: Float): Float {
        val sin = MathUtils.sinDeg(thigh)
        val cos = MathUtils.cosDeg(thigh)
        return max(0f, atan2(0.26f * sin + 0.145f * cos - 0.125f, 0.10f + 0.26f * cos - 0.145f * sin) * MathUtils.radiansToDegrees)
    }

    /**
     *  People animated in Blender: the run is theirs, only the feet are put where the land is.
     *  Everything that has to do with the way, slopes, turns and getting under way, comes on top of it.
     */
    private fun act(step: Step) {
        val going = smoothStep(0f, 0.7f, step.speed)
        val uphill = max(0f, step.grade).coerceAtMost(0.8f)
        val downhill = max(0f, -step.grade).coerceAtMost(0.8f)
        val running = smoothStep(1.7f, 2.6f, step.stride / leg)
        val lean = 24f * uphill - 11f * downhill + step.acceleration.coerceIn(-9f, 9f) * 0.9f + 6f * step.strain - 9f * (1 - running) * going
        // Legs are worked out from upright hips. That they lean is part of the trunk's turn.
        skeleton.straighten(hips)
        skeleton.shift(hips, 0f, carriedHeight, 0f)
        walk(step, going, running, step.bearing.crouch + 0.10f * uphill + 0.06f * downhill, (lean + step.bearing.lean * going) * 0.0028f, 1f)
        // Its front lies on the foremost thigh, its back on the hindmost: as `ride` in studio/rig.py
        val right = people[0].thighNow
        val left = people[1].thighNow
        for (bone in kilt) skeleton.straighten(bone)
        skeleton.turn(skirtF, -lifted(-min(right, left)))
        skeleton.turn(skirtB, lifted(max(right, left)))
        skeleton.turn(skirtR, right)
        skeleton.turn(skirtL, left)
        for (bone in acting) skeleton.act(step.outfit, step.phase, bone, going)
        val swing = MathUtils.cos(MathUtils.PI2 * step.phase) * going
        skeleton.turn(hips, 0f, -5f * swing)
        skeleton.turn(torso, lean, 5f * swing, -step.turning * 0.018f)
        skeleton.turn(head, -lean * 0.72f)
        rest(step)
    }

    private fun onFoot(step: Step) {
        if (skeleton.isActed) return act(step)
        val bearing = step.bearing
        val isDrilled = bearing == Bearing.Drilled
        // Not everybody carries things in the same way
        val carry = when {
            isDrilled && gun >= 0 -> GaitSkeleton.HANGING // which is over the shoulder with a long gun
            !isDrilled && step.outfit == 1 && skeleton.has(GaitSkeleton.READY_SECOND) -> GaitSkeleton.READY_SECOND
            !isDrilled && step.outfit == 2 && skeleton.has(GaitSkeleton.READY_THIRD) -> GaitSkeleton.READY_THIRD
            (bearing == Bearing.Warband || bearing == Bearing.Skirmisher) && step.index == 1 -> GaitSkeleton.SLOPED
            else -> GaitSkeleton.READY
        }
        if (carry != GaitSkeleton.READY) {
            skeleton.takeFrom(carry, armR)
            skeleton.takeFrom(carry, foreR)
            skeleton.takeFrom(carry, armL)
            skeleton.takeFrom(carry, foreL)
            skeleton.takeFrom(carry, handR)
            skeleton.takeFrom(carry, handL)
            skeleton.takeFrom(carry, gun)
        }
        // Shields are on that arm too, but not with these
        val isBagged = hasBag && (bearing == Bearing.Burdened || bearing == Bearing.Dignified)
        if (isBagged) {
            skeleton.takeFrom(GaitSkeleton.STANDING, armL)
            skeleton.takeFrom(GaitSkeleton.STANDING, foreL)
            skeleton.takeFrom(GaitSkeleton.STANDING, handL)
        }
        val going = smoothStep(0f, 0.7f, step.speed)
        val uphill = max(0f, step.grade).coerceAtMost(0.8f)
        val downhill = max(0f, -step.grade).coerceAtMost(0.8f)
        // Lengths of the leg per cycle: from a walk to a run
        val long = step.stride / leg
        val running = if (isDrilled || bearing == Bearing.Dignified) 0f else smoothStep(1.7f, 2.6f, long)
        val lean = bearing.lean * smoothStep(0.5f, 4.5f, step.speed) + 24f * uphill - 11f * downhill + step.acceleration.coerceIn(-9f, 9f) * 0.9f + 6f * step.strain
        walk(step, going, running, bearing.crouch + 0.10f * uphill + 0.06f * downhill, lean * 0.0028f, if (bearing == Bearing.Skier) 0f else 1f)

        val beat = MathUtils.PI2 * step.phase
        val swing = MathUtils.cos(beat)
        val sway = (0.75f + 0.5f * step.chance)
        skeleton.turn(hips, 0f, -5f * swing * going)
        // The trunk turns against the hips, the head stays with the way
        val twist = (if (isDrilled) 3f else 6f + 4f * running) * swing * going * sway
        val bounce = MathUtils.cos(2 * beat - 0.9f)
        skeleton.turn(torso, lean + (1.5f + 1.5f * running) * bounce * going, twist + 5f * swing * going, (if (isDrilled) 0.6f else 1.8f) * MathUtils.sin(beat) * going * sway - step.turning * 0.018f)
        skeleton.turn(head, -lean * 0.72f - 1.2f * bounce * going, -twist * 0.8f, 0f)

        if (gun >= 0) {
            // It moves with the trunk, and a little on its own
            val heave = if (isDrilled) 0.6f else 2.2f
            skeleton.turn(armR, heave * bounce * going)
            skeleton.turn(armL, heave * bounce * going * 0.8f + if (isDrilled) 13f * swing * going else 0f)
            skeleton.turn(gun, 1.4f * heave * bounce * going, 1.2f * heave * swing * going)
        } else {
            val reach = bearing.swing * mix(0.7f, 1.15f, running) * going * sway
            // Whatever is held upright must not whip about: what the upper arm does the forearm takes back in part
            val isFree = carry == GaitSkeleton.SLOPED || carry == GaitSkeleton.READY_SECOND
            skeleton.turn(armR, reach * swing * (if (isFree) 0.35f else 0.8f) + 3f * bounce * going)
            skeleton.turn(foreR, -(6f + 10f * running) * going - 0.35f * reach * swing)
            skeleton.turn(armL, -reach * swing * (if (isFree) 0.45f else 0.55f))
            if (!isBagged) skeleton.turn(foreL, -(5f + 12f * running) * going + 0.2f * reach * swing)
            else {
                // Close to the hip, and as level as the arm can keep it
                skeleton.turn(armL, 24f * going)
                skeleton.turn(foreL, -(8f + lean * 0.5f) * going + 0.3f * reach * swing)
            }
        }
        rest(step)
    }

    /**
     *  Hips and legs.
     *  @param running 0: one foot is always down, 1: there is a moment without
     *  @param crouch,ahead in lengths of the leg and of the model
     *  @param lifts 0 for skis, which slide
     */
    private fun walk(step: Step, going: Float, running: Float, crouch: Float, ahead: Float, lifts: Float) {
        val length = people[0].reach
        val hipY = people[0].y
        val stride = step.stride
        if (lifts == 0f) return glide(step, going)
        val longestStep = length * mix(1.12f, 1.0f, running)
        val duty = min(mix(0.60f, 0.42f, running), longestStep / max(stride, 0.01f)).coerceAtLeast(0.26f)
        val onGround = duty * stride * going
        // With ankles they reach less far on tiptoe
        val ankle = people[0].ankleY
        val give = if (ankle > 0f) ANKLE else 1f
        val lift = length * (0.10f + 0.20f * running + 0.16f * max(0f, step.grade).coerceAtMost(0.8f) + 0.12f * step.strain) * going
        val toe = 0.150f * hipY
        val heel = 0.055f * hipY
        // In the middle of a step the hips are highest when walking, lowest when running
        val bob = MathUtils.cos(2 * MathUtils.PI2 * (step.phase - duty / 2))
        var y = hipY - length * (crouch + 0.012f) - length * (0.035f * running) * bob * going - 0.03f * length * running * going
        for (i in 0..1) {
            foot(step.phase + 0.5f * i, duty, onGround, lift)
            // The leg that is down has to reach, and the other one soon. At the end of a step it does so with the tip of the foot.
            val z = footZ - ahead
            val tip = if (z < 0f) toe * min(1f, -z / length * 1.3f) else heel * min(1f, z / length)
            y = min(y, step.grade * footZ + footLift + tip * footRoll * give + reachable(length - ankle, z) + ankle)
        }
        val aside = 0.020f * MathUtils.sin(MathUtils.PI2 * step.phase + 0.6f) * going * hipY
        skeleton.shift(hips, -aside, y - hipY - carriedHeight, ahead)
        for (i in 0..1) {
            foot(step.phase + 0.5f * i, duty, onGround, lift)
            val ground = step.grade * footZ
            reachFor(people[i], y, ahead, ground + footLift, footZ, 0f, toe, heel, 0.6f + 0.4f * footRoll, step.grade)
        }
    }

    /** Clips lower the hips a little on the march, which is done here in another way */
    private val carriedHeight by lazy(LazyThreadSafetyMode.NONE) { if (hips < 0) 0f else skeleton.carriedShift(hips, 1) }

    /**
     *  Skis stay flat on the snow. One leg pushes off and the other slides ahead.
     *  As the shins stay upright, both reach equally far down only while the thighs are turned by as much, one forward and one back.
     */
    private fun glide(step: Step, going: Float) {
        val slope = MathUtils.atanDeg(step.grade)
        val turn = 13f * MathUtils.cos(MathUtils.PI2 * step.phase) * going
        for (i in 0..1) {
            val leg = people[i]
            val thigh = if (i == 0) -turn else turn
            skeleton.straighten(leg.upper)
            skeleton.straighten(leg.lower)
            skeleton.turn(leg.upper, thigh)
            skeleton.turn(leg.lower, -thigh - slope)
        }
        skeleton.shift(hips, 0f, -people[0].thigh * (1 - MathUtils.cosDeg(turn)) - carriedHeight, 0f)
    }

    /** What they do once they have arrived: catch their breath, wipe their brow */
    private fun rest(step: Step) {
        if (step.halted < 0f) return
        val t = step.halted
        // The body goes on for a moment when the feet have stopped
        val swayed = 7f * MathUtils.sin(t * 13f) * kotlin.math.exp(-t * 7f)
        skeleton.turn(torso, swayed)
        if (step.weariness < WEARY) return
        val tired = smoothStep(0f, 0.25f, t) * smoothStep(REST_SECONDS, REST_SECONDS - 0.35f, t) * step.weariness
        val breath = MathUtils.sin(t * 9f)
        skeleton.turn(torso, tired * (13f + 3.5f * breath))
        skeleton.turn(head, tired * (4f - 3f * breath))
        if (gun >= 0 || step.chance < 0.4f) return
        wipe(armL, foreL, 1f, tired, t)
    }

    /** The back of the hand along the forehead */
    private fun wipe(arm: Int, fore: Int, side: Float, amount: Float, t: Float) {
        val along = MathUtils.sin(t * 6f)
        skeleton.turn(arm, -78f * amount, 0f, side * 24f * amount)
        skeleton.turn(fore, -58f * amount, 0f, -side * (30f + 16f * along) * amount)
    }

    //endregion
    //region On four legs

    /** The four feet, as in [animal]: when each comes down, as a share of the cycle */
    private val beats = FloatArray(4)

    private fun ridden(step: Step) {
        val going = smoothStep(0f, 0.7f, step.speed)
        val isElephant = trunk >= 0
        val isCamel = step.bearing == Bearing.Camel
        val long = step.stride / leg
        // Walk, trot, canter: one becomes the other as the strides get longer
        val trotting = if (isElephant || isCamel) 0f else smoothStep(1.4f, 2.0f, long)
        val cantering = if (isElephant || isCamel) 0f else smoothStep(2.5f, 3.1f, long)
        if (isCamel) set(0.08f, 0.58f, 0f, 0.50f) // both legs of a side together
        else {
            beats[0] = mix(mix(0.25f, 0.50f, trotting), 0.36f, cantering)
            beats[1] = mix(mix(0.75f, 1.00f, trotting), 0.68f, cantering)
            beats[2] = 0f
            beats[3] = mix(0.50f, 0.36f, cantering)
        }
        val longestStep = leg * (if (isElephant) 0.95f else 1.12f)
        val duty = min(mix(mix(if (isElephant) 0.64f else 0.60f, 0.46f, trotting), 0.36f, cantering), longestStep / max(step.stride, 0.01f)).coerceAtLeast(0.24f)
        val onGround = duty * step.stride * going
        val beat = MathUtils.PI2 * step.phase

        // At a canter the whole animal rocks: up in front as the hind legs push, down as it lands on the leading one
        val rock = (-5.5f * cantering * MathUtils.cos(beat - 0.95f) + (if (isElephant || isCamel) 1.0f else 0.8f) * MathUtils.sin(2 * beat)) * going
        val bounce = leg * (0.045f * trotting * (1 - cantering) * MathUtils.cos(2 * beat - MathUtils.PI2 * duty) * -1f + 0.05f * cantering * MathUtils.sin(beat + 2.4f)) * going
        // Up a slope its weight goes ahead of its feet, or it would tip over backwards
        val along = (step.grade * leg * 0.42f).coerceIn(-0.13f, 0.13f)
        val bodyY = skeleton.y(body)
        val bodyZ = skeleton.z(body)
        val sin = MathUtils.sinDeg(rock)
        val cos = MathUtils.cosDeg(rock)
        var drop = bounce - leg * (0.015f + 0.03f * step.strain)
        for (i in 0..3) {
            foot(step.phase - beats[i], duty, onGround, 0f)
            val leg = animal[i]
            val y = bodyY + (leg.y - bodyY) * cos - (leg.z - bodyZ) * sin
            val z = bodyZ + (leg.y - bodyY) * sin + (leg.z - bodyZ) * cos + along
            val dz = leg.standZ + footZ - z
            drop = min(drop, reachable(leg.reach, dz) - y)
        }
        skeleton.setLoose(body)
        skeleton.straighten(body)
        skeleton.shift(body, (if (isElephant) 0.016f else 0.006f) * MathUtils.sin(beat) * going, drop, along)
        skeleton.turn(body, rock, 0f, (if (isElephant) 2.2f else if (isCamel) 2.6f else 1.0f) * MathUtils.sin(beat + 0.5f) * going - step.turning * 0.02f)
        for (i in 0..3) {
            val leg = animal[i]
            val lift = leg.reach * (if (isElephant) 0.12f else 0.16f + 0.10f * trotting + (if (i < 2) 0.10f else 0.02f) * cantering + 0.10f * step.strain) * going
            // A leg with a fetlock folds there, too, and would fold up altogether if it went as high
            foot(step.phase - beats[i], duty, onGround, if (leg.foot < 0) lift else lift * 0.62f)
            val y = bodyY + (leg.y - bodyY) * cos - (leg.z - bodyZ) * sin + drop
            val z = bodyZ + (leg.y - bodyY) * sin + (leg.z - bodyZ) * cos + along
            reachFor(leg, y, z, footLift, leg.standZ + footZ, rock, 0.035f, 0.02f, footRoll, folds = 42f * going)
        }

        // Neck and tail
        val nod = if (isCamel) 7f * MathUtils.sin(2 * beat + 0.4f) else 3.5f * MathUtils.sin(2 * beat + 0.8f) * (1 - cantering) - 6f * cantering * MathUtils.sin(beat + 0.35f)
        skeleton.straighten(neck)
        skeleton.straighten(tail)
        val toss = toss(step)
        skeleton.turn(neck, -rock * 0.8f + nod * going + (7f * cantering + 12f * step.strain + 14f * max(0f, step.grade)) * going + toss, step.turning * 0.05f, 0f)
        if (poll >= 0) {
            skeleton.straighten(poll)
            skeleton.turn(poll, rock * 0.5f - nod * 0.5f * going - 5f * cantering * going - toss * 0.6f)
        }
        val flying = min(1f, step.speed / 5f)
        skeleton.turn(tail, if (isElephant) 8f * going else 34f * flying + 7f * MathUtils.sin(beat * 2 + 1f) * going, 0f, (if (isElephant) 12f else 9f) * MathUtils.sin(beat + step.chance * 6f) * going + 12f * toss / 16f)
        if (isElephant) {
            skeleton.turn(trunk, -8f * going + 7f * MathUtils.sin(2 * beat) * going, 0f, 9f * MathUtils.sin(beat) * going)
            skeleton.turn(trunkTip, -14f * going + 12f * MathUtils.sin(2 * beat - 1f) * going, 0f, 7f * MathUtils.sin(beat - 0.8f) * going)
            val fan = 13f + 12f * MathUtils.sin(beat)
            skeleton.turn(earR, 0f, fan * going)
            skeleton.turn(earL, 0f, -fan * going)
        }

        var riding = rock
        if (car >= 0) {
            // The horses do not feel the car. It rolls on one axle, and rattles.
            val rattle = MathUtils.sin(step.travelled * 23f) + 0.6f * MathUtils.sin(step.travelled * 41f + 1f)
            riding = (0.7f * rattle - 1.5f * MathUtils.sin(2 * beat)) * going
            skeleton.straighten(car)
            skeleton.shift(car, 0f, 0.004f * abs(rattle) * going, 0f)
            skeleton.turn(car, riding, 0f, 0.7f * MathUtils.sin(step.travelled * 17f) * going - step.turning * 0.015f)
            roll(axle, step.travelled)
        }
        // The rider goes with the saddle, rises at a trot, and keeps upright at a canter
        val rising = max(0f, MathUtils.sin(beat + 0.6f)) * trotting * (1 - cantering) * going
        if (!isElephant && !isCamel && car < 0) skeleton.shift(torso, 0f, 0.045f * rising, 0.018f * rising)
        val uprightness = MathUtils.atanDeg(step.grade) * 0.6f
        val forward = (if (car >= 0) 5f else 3f * trotting + 11f * cantering) * going + uprightness
        skeleton.turn(torso, forward - riding * 0.9f + 4f * rising + (if (isCamel) 5f * MathUtils.sin(2 * beat) else 0f) - (if (step.acceleration < 0f) 1.2f else 0.5f) * step.acceleration.coerceIn(-10f, 10f), 0f, if (isCamel) -3.5f * MathUtils.sin(beat) * going else 0f)
        skeleton.turn(head, -forward * 0.7f, 0f, 0f)
        val jog = MathUtils.sin((if (cantering > 0.5f) 1f else 2f) * beat + 1.4f) * going
        skeleton.turn(armR, 4.5f * jog)
        skeleton.turn(armL, 6f * jog)
        skeleton.turn(foreL, -7f * jog)
    }

    /**
     *  A horse whose walk, trot, canter and gallop were animated, rider and all. Which one it is follows from the length of the stride, as with real horses. Strides in between are made by
     *  reaching farther or less far with the same step: the hoof is moved, the cannon keeps its turn, and the two joints above follow. So a hoof that is down goes back as fast as the ground does.
     */
    private fun mounted(step: Step) {
        val going = smoothStep(0f, 0.7f, step.speed)
        val long = step.stride / leg
        skeleton.begin(GaitSkeleton.STANDING)
        var gait = 0
        while (gait < STRIDES.size - 1 && long > CHANGES[gait] + CHANGE) gait++
        val next = if (gait < STRIDES.size - 1) smoothStep(CHANGES[gait] - CHANGE, CHANGES[gait] + CHANGE, long) else 0f
        skeleton.ride(gait, step.phase, going)
        if (next > 0f) skeleton.ride(gait + 1, step.phase, next * going)
        val usual = mix(STRIDES[gait], STRIDES[min(gait + 1, STRIDES.size - 1)], next)
        val farther = (long / usual).coerceIn(0.35f, 1.30f)
        // Uphill the weight goes ahead of the feet
        val along = (step.grade * leg * 0.35f).coerceIn(-0.10f, 0.10f) * going
        val sunk = leg * 0.025f * step.strain * going
        skeleton.shift(body, 0f, -sunk, along)
        for (limb in limbs) {
            skeleton.jointNow(limb.hoof, on)
            // Joints halfway between two gaits bring a hoof lower than either does
            val under = max(0f, skeleton.y(limb.hoof) - on.y - sunk)
            val middle = skeleton.z(limb.hoof) + leg * (if (limb.isHind) 0.166f else 0.055f)
            val dz = (on.z - along - middle) * (farther - 1f) * going - along
            skeleton.jointNow(limb.upper, from)
            skeleton.jointNow(limb.cannon, to)
            skeleton.jointNow(limb.lower, on)
            bendTo(limb, to.y + sunk + under, to.z + dz)
        }
        val turning = step.turning * 0.02f
        // Two before a car lean on the yoke, not into a turn: one would go up and the other down
        if (car < 0) skeleton.turn(body, 0f, 0f, -turning)
        val toss = toss(step)
        skeleton.turn(neck, 0.6f * toss + 5f * step.strain + 9f * max(0f, step.grade) * going, step.turning * 0.04f, 0f)
        skeleton.turn(neck2, 0.4f * toss, step.turning * 0.03f, 0f)
        skeleton.turn(poll, -0.35f * toss)
        // He keeps upright on a slope and is thrown back and forth by what the horse does
        val jolt = (if (step.acceleration < 0f) 1.2f else 0.5f) * step.acceleration.coerceIn(-10f, 10f)
        val upright = MathUtils.atanDeg(step.grade) * 0.6f - jolt - 0.15f * toss
        skeleton.turn(torso, upright, 0f, turning * 0.5f)
        if (car >= 0) {
            skeleton.turn(otherNeck, toss + 5f * step.strain + 9f * max(0f, step.grade) * going, step.turning * 0.06f, 0f)
            skeleton.turn(mate[0], 1.2f * upright, 0f, turning * 0.5f)
            roll(axle, step.travelled)
        } else {
            skeleton.turn(tail, 0f, 0f, 12f * toss / 16f)
            skeleton.turn(cloak, 1.5f * jolt)
        }
    }

    /** Two joints that bring the lower end of the forearm or the gaskin to a place, whatever they do now: [from], [on] and [to] are where they are. The cannon below keeps its turn. */
    private fun bendTo(limb: Limb, y: Float, z: Float) {
        val upperNow = atan2(-(on.z - from.z), from.y - on.y)
        val lowerNow = atan2(-(to.z - on.z), on.y - to.y)
        val a = length(from.y - on.y, from.z - on.z)
        val b = length(on.y - to.y, on.z - to.z)
        val far = length(from.y - y, from.z - z).coerceIn(abs(a - b) * 1.01f, (a + b) * 0.9995f)
        val towards = atan2(-(z - from.z), from.y - y)
        val open = acos(((a * a + far * far - b * b) / (2 * a * far)).coerceIn(-1f, 1f))
        // The stifle is ahead of the line from hip to hock, the elbow behind that from shoulder to knee
        val upper = towards - limb.bend * open
        val jointY = from.y - a * MathUtils.cos(upper)
        val jointZ = from.z - a * MathUtils.sin(upper)
        val lower = atan2(-(z - jointZ), jointY - y)
        val first = (upper - upperNow) * MathUtils.radiansToDegrees
        val second = (lower - lowerNow) * MathUtils.radiansToDegrees - first
        skeleton.turn(limb.upper, first)
        skeleton.turn(limb.lower, second)
        skeleton.turn(limb.cannon, -first - second)
    }

    private fun set(foreRight: Float, foreLeft: Float, hindRight: Float, hindLeft: Float) {
        beats[0] = foreRight
        beats[1] = foreLeft
        beats[2] = hindRight
        beats[3] = hindLeft
    }

    /** Horses throw up their heads when they are pulled up */
    private fun toss(step: Step): Float {
        if (step.halted < 0f) return 0f
        val t = step.halted - 0.18f * step.chance
        if (t <= 0f || t > 0.95f) return 0f
        return -18f * MathUtils.sin(t / 0.95f * MathUtils.PI2 * 1.5f) * (1 - t / 0.95f)
    }

    //endregion
    //region Wheels and tracks

    /** By the way covered. Wheels stand on the ground, so their axle is as high as they are wide to one side. */
    private fun roll(axle: Int, way: Float) {
        if (axle < 0) return
        skeleton.straighten(axle)
        skeleton.turn(axle, (way / skeleton.y(axle).coerceAtLeast(0.03f) * MathUtils.radiansToDegrees) % 360f)
    }

    /**
     *  People behind an engine on wheels. Their hands stay where they push, so the shoulders hardly move: to lean further into it they step back,
     *  and to hold it back downhill they get their feet ahead of them.
     */
    private fun crew(step: Step) {
        val going = smoothStep(0f, 0.5f, step.speed)
        val uphill = max(0f, step.grade).coerceAtMost(0.7f)
        val downhill = max(0f, -step.grade).coerceAtMost(0.7f)
        val beat = MathUtils.PI2 * step.phase
        // Each push goes through the whole body
        val heave = MathUtils.sin(2 * beat - 0.5f)
        val steep = smoothStep(-0.05f, 0.30f, uphill)
        val falling = smoothStep(0.02f, 0.30f, downhill)
        val canReach = pushing.isNotEmpty() || stretched >= 0
        // On top of what they do in the clip. Those whose arms can follow throw their whole weight into it, or against it.
        val lean = ((if (canReach) 50f else 26f) * steep + 9f * step.strain + 3f * step.acceleration.coerceIn(0f, 4f)) * going - (if (canReach) 30f else 10f) * falling * going +
            heave * (1.5f + 3.5f * step.strain) * going - 13f * smoothStep(0f, 0.3f, step.halted) - (if (hasWheels) 0f else 9f * going)
        val base = skeleton.carriedPitch(GaitSkeleton.READY, torso)
        val trunkLength = 0.88f * (skeleton.y(head) - skeleton.y(torso))
        // Once they stand still they straighten up where they are
        val pushed = if (step.halted >= 0f) 1 - smoothStep(0f, 0.3f, step.halted) else 1f
        // The shoulders stay where they are and the hips go back; downhill it is the other way round, unless the arms can be stretched instead
        val shoulders = (MathUtils.sinDeg(base + lean) - MathUtils.sinDeg(base)) * trunkLength
        val lowered = (MathUtils.cosDeg(base) - MathUtils.cosDeg(base + lean)) * trunkLength
        var ahead = -shoulders * pushed * (if (canReach && shoulders < 0f) 0f else 1f) - (if (canReach) (0.05f * steep + 0.14f * falling) * going else 0f)
        // Holding back they go down on their knees, all the more with arms that cannot bend
        val sunk = (Bearing.Crew.crouch + 0.05f * step.strain + (if (stretched >= 0) 0.12f else 0.10f) * falling) * going
        if (stretched >= 0) {
            val up = skeleton.y(stretched) - skeleton.y(torso)
            val y = skeleton.y(torso) + up * MathUtils.cosDeg(base + lean) + lowered * 0.3f - people[0].reach * (sunk + 0.10f * steep * going) - gripY
            val z = skeleton.z(torso) + up * MathUtils.sinDeg(base + lean)
            // Never so close that they would stand between the wheels
            ahead = (gripZ - max(0.15f + 0.04f * falling, sqrt(max(0f, armLength * armLength - y * y))) - z) * pushed
        }

        skeleton.setLoose(hips)
        skeleton.straighten(hips)
        val leg = people[0]
        val length = leg.reach
        val rootZ = skeleton.z(hips)
        val stride = step.stride
        val duty = min(0.62f, 1.05f * length / max(stride, 0.01f))
        val onGround = duty * stride * going
        // Trailing feet when pushing, feet ahead when holding back
        val bias = length * ((-0.20f - (if (stretched >= 0) 0.24f else 0.42f) * steep - 0.10f * step.strain) * going + (if (canReach && stretched < 0) 0.18f else 0.30f) * falling * going) + if (stretched >= 0) ahead else 0f
        val toe = 0.150f * leg.y
        val heel = 0.055f * leg.y
        val lift = length * (0.10f + 0.10f * uphill) * going
        // The model as a whole lies along the slope
        var y = leg.y - length * sunk + lowered * 0.3f
        for (i in 0..1) {
            foot(step.phase + 0.5f * i, duty, onGround, lift)
            val z = footZ + bias - ahead
            val tip = if (z < 0f) toe * min(1f, -z / length * 1.3f) else heel * min(1f, z / length)
            y = min(y, footLift + tip * footRoll + reachable(length, z))
        }
        skeleton.shift(hips, 0f, y - leg.y, ahead)
        for (i in 0..1) {
            foot(step.phase + 0.5f * i, duty, onGround, lift)
            reachFor(people[i], y, rootZ + ahead, footLift, rootZ + footZ + bias, 0f, toe, heel, 0.6f + 0.4f * footRoll)
        }
        val sway = 3f * MathUtils.sin(beat) * going
        skeleton.turn(torso, lean, 0f, sway)
        skeleton.turn(head, -lean * 0.55f + 14f * uphill * going, 0f, -sway)
        if (mate[0] >= 0) {
            // The other one does the same a little later, and drops his head lower when it gets hard
            skeleton.turn(mate[0], lean + 2f * MathUtils.cos(2 * beat) * going, 0f, -sway)
            skeleton.turn(mate[1], -lean * 0.45f + 12f * step.strain * going, 0f, sway)
        }

        // The engine itself
        val rattle = (MathUtils.sin(step.travelled * 19f) + 0.7f * MathUtils.sin(step.travelled * 37f + 1f)) * going
        skeleton.shift(frame, 0f, 0.0035f * abs(rattle), 0f)
        skeleton.turn(frame, 0.45f * rattle, 0f, 0.6f * MathUtils.sin(step.travelled * 13f) * going)
        for (i in 0..1) {
            val axle = engine[i]
            if (axle < 0) continue
            skeleton.setLoose(axle)
            // Into the ground with it. It is there again when the gun is.
            if (i == 1 && hasStores) skeleton.shift(axle, 0f, -0.30f, 0f)
            else if (hasCarriage) {
                skeleton.straighten(axle)
                skeleton.shift(axle, 0f, EngineParts.DEPTH, 0f)
                skeleton.turn(axle, (step.travelled / EngineParts.RADIUS * MathUtils.radiansToDegrees) % 360f)
            } else roll(axle, step.travelled)
        }
        // A machine gun goes at arm's length between the two, a gun on a stand is up on its carriage
        val isLight = barrel >= 0 && skeleton.y(barrel) < 0.6f
        val carried = if (hasCarriage) 0.075f * going else if (hasWheels) 0f else (0.13f + 0.006f * heave) * going
        if (!hasWheels || hasCarriage) skeleton.shift(frame, 0f, carried, if (isLight) -0.10f * going else 0f)
        val total = base + lean
        if (stretched >= 0) {
            val up = skeleton.y(stretched) - skeleton.y(torso)
            val fromY = skeleton.y(torso) + (y - leg.y) + up * MathUtils.cosDeg(total)
            val fromZ = skeleton.z(torso) + ahead + up * MathUtils.sinDeg(total)
            val now = atan2(fromZ - gripZ, fromY - gripY) * MathUtils.radiansToDegrees
            // Once they have let go they let their arms sink
            skeleton.turn(stretched, mix(35f, now - armTurn, pushed) - lean)
        }
        for (i in pushing.indices) pushing[i].hold(if (i < 2) total else total + 2f * MathUtils.cos(2 * beat) * going - base + skeleton.carriedPitch(GaitSkeleton.READY, mate[0]),
            if (i < 2) base else skeleton.carriedPitch(GaitSkeleton.READY, mate[0]), y - leg.y, ahead, if (!hasWheels && isLight) -0.10f * going else carried * 0.5f, -0.03f * falling * going)
        val swing = (MathUtils.sin(step.travelled * 7f) + 0.5f * rattle) * going - step.acceleration.coerceIn(-5f, 5f) * 0.3f
        skeleton.turn(throwingArm, 0.8f * swing)
        skeleton.turn(weight, -0.8f * swing + 5f * swing)
        if (log >= 0) skeleton.shift(log, 0f, 0f, 0.018f * swing)

        if (step.halted < 0f) return
        val t = step.halted
        val tired = smoothStep(0.1f, 0.4f, t) * smoothStep(REST_SECONDS, REST_SECONDS - 0.35f, t)
        if (step.weariness < WEARY || tired <= 0f) return
        val breath = MathUtils.sin(t * 9f)
        skeleton.turn(torso, tired * step.weariness * (6f + 3f * breath))
        if (mate[0] < 0) return
        skeleton.turn(mate[0], tired * step.weariness * -6f)
        wipe(mate[2], mate[3], -1f, tired * 0.8f, t)
    }

    private fun tracked(step: Step) {
        val going = smoothStep(0f, 0.4f, step.speed)
        // Sits back when it starts, dips when it stops, and once more after that
        val nod = (-step.acceleration * 0.55f).coerceIn(-3.2f, 3.2f) + if (step.halted >= 0f) 2.6f * MathUtils.sin(step.halted * 15f) * kotlin.math.exp(-step.halted * 5.5f) else 0f
        val way = step.travelled
        val jolt = (MathUtils.sin(way * 9f) + 0.6f * MathUtils.sin(way * 21f + 2f)) * going
        // Leans out of a turn
        val tilt = (step.turning * 0.012f).coerceIn(-2.5f, 2.5f) + 0.5f * MathUtils.sin(way * 7f) * going
        val pitch = nod + 0.45f * jolt
        skeleton.straighten(hull)
        skeleton.shift(hull, 0f, 0.003f * jolt, 0f)
        skeleton.turn(hull, pitch, 0f, tilt)
        // The gun is kept steady
        skeleton.turn(turret, -pitch * 0.6f, 0f, -tilt * 0.5f)
        // Springs: wheels and tracks stay on the ground
        for (wheel in wheels) {
            skeleton.setLoose(wheel)
            roll(wheel, way)
        }
        skeleton.setLoose(lowerRun)
        skeleton.setLoose(upperRun)
        skeleton.straighten(lowerRun)
        skeleton.straighten(upperRun)
        if (link <= 0f) return
        val shifted = way - link * floor(way / link)
        skeleton.shift(upperRun, 0f, 0f, shifted)
        skeleton.shift(lowerRun, 0f, 0f, -shifted)
    }

    //endregion
    //region Afloat and in the air

    private fun ship(step: Step) {
        val going = smoothStep(0f, 0.5f, step.speed)
        val t = step.time + step.chance * 20f
        // One long swell and a shorter one across it
        val pitch = 1.3f * MathUtils.sin(t * 2.1f) + 0.5f * MathUtils.sin(t * 3.7f + 1f)
        val rolling = 2.0f * MathUtils.sin(t * 1.5f + 0.7f) + 0.8f * MathUtils.sin(t * 2.9f)
        skeleton.straighten(hull)
        // She lifts her bow when she gets under way, dips it when she loses way, and heels over in a turn
        skeleton.turn(hull, pitch * (0.6f + 0.7f * going) - 1.6f * going - step.acceleration.coerceIn(-4f, 4f) * 0.8f, 0f, rolling + (step.turning * 0.07f).coerceIn(-9f, 9f))
        skeleton.shift(hull, 0f, 0.010f * MathUtils.sin(t * 2.1f + 1f), 0f)
        // A stroke of the oars goes with the way: they are in the water while they go back
        val beat = MathUtils.PI2 * step.phase
        val reach = 0.10f * MathUtils.cos(beat) * going
        val dip = (3f + 11f * MathUtils.sin(beat)) * going
        for (oars in 0..1) {
            val bone = if (oars == 0) oarsR else oarsL
            val side = if (oars == 0) 1f else -1f
            skeleton.straighten(bone)
            skeleton.shift(bone, 0f, 0f, reach)
            skeleton.turn(bone, 0f, 0f, side * (-dip + 2f))
        }
        skeleton.straighten(rowers)
        skeleton.shift(rowers, 0f, 0f, reach * 0.35f)
        skeleton.straighten(sail)
        skeleton.turn(sail, -1.2f * going, 2.5f * MathUtils.sin(t * 1.9f) - step.turning * 0.05f, 0f)
        skeleton.straighten(helm)
        skeleton.turn(helm, 0f, (step.turning * 0.25f).coerceIn(-25f, 25f) + 3f * MathUtils.sin(t * 1.3f), 0f)
        // The people on deck keep upright, more or less
        skeleton.turn(torso, 3f * going - pitch * 0.6f, 0f, -rolling * 0.7f)
        skeleton.turn(armR, 2f * MathUtils.sin(t * 2.4f))
    }

    /** Banking and climbing concern the whole of it, see `poseOne` in Map3DView. What is left is what turns. */
    private fun aircraft(step: Step) {
        skeleton.straighten(plane)
        val t = step.time
        skeleton.turn(plane, 0.8f * MathUtils.sin(t * 2.3f), 0f, 1.4f * MathUtils.sin(t * 1.7f + 1f))
        skeleton.shift(plane, 0f, 0.012f * MathUtils.sin(t * 2.9f), 0f)
        val spin = (t * 1900f) % 360f
        for (i in props.indices) {
            skeleton.straighten(props[i])
            skeleton.turn(props[i], 0f, 0f, if (i % 2 == 0) spin else -spin)
        }
        if (rotor < 0) return
        skeleton.straighten(rotor)
        skeleton.turn(rotor, 0f, (t * 1300f) % 360f, 0f)
        skeleton.straighten(tailRotor)
        skeleton.turn(tailRotor, spin)
    }

    //endregion

    companion object {
        private const val PI_F = PI.toFloat()
        /** Strides of walk, trot, canter and gallop in lengths of the foreleg up to the elbow, as animated: see GAITS in tools/models3d/studio/horse_gaits.py. Where one becomes the next, and within how much. */
        private val STRIDES = floatArrayOf(1.905f, 2.713f, 3.433f, 5.094f)
        private val CHANGES = floatArrayOf(2.28f, 3.06f, 4.15f)
        private const val CHANGE = 0.035f
        /** Until they have got their breath back */
        const val REST_SECONDS = 1.5f
        /** How much of the shin's turn the foot takes part in while it is down */
        const val ANKLE = 0.35f
        const val WEARY = 0.35f

        private fun length(a: Float, b: Float) = sqrt(a * a + b * b)

        /**
         *  Way covered in a cycle of the legs, in lengths of the leg, at a [speed] in lengths of the leg per second: the faster, the longer, and also quicker.
         *  Steps get shorter up a slope and under a [strain].
         */
        fun strideAt(speed: Float, bearing: Bearing, grade: Float, strain: Float): Float {
            val easy = (1.05f + 0.40f * speed).coerceIn(0.9f, bearing.longest)
            val shorter = 1 - 0.42f * (max(0f, grade) / 0.6f).coerceAtMost(1f) - 0.18f * (max(0f, -grade) / 0.6f).coerceAtMost(1f) - 0.15f * strain
            return easy * shorter.coerceAtLeast(0.5f)
        }
    }
}
