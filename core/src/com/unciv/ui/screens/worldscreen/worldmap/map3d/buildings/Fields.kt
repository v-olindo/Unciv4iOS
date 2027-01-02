package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min

/**
 *  Farms and pastures: what is done with the plots of [Countryside] that belong to a tile, by who owns it and when.
 *  docs/ios-port/3D-improvements.md says what each era and culture shows, and where that is known from.
 */
internal class Fields(private val site: Site, private val works: Works, private val ground: GroundBatch, private val country: Countryside) {
    private val tile get() = site.tile
    private val culture get() = works.culture
    private val era get() = works.era

    /** What grows on a plot. [stand] is a model of what is set up on it now and then */
    private class Crop(val material: String, val paint: Paint, val stand: String? = null)

    /** [parts]: strips a plot is ploughed in. [rest]: share of the plots lying fallow. [gap]: between plots */
    private class Husbandry(val crops: List<Crop>, val parts: Int, val rest: Float, val gap: Float, val border: String?, val borderShare: Float)

    //region Farms

    private fun husbandry(resource: String?, isDesert: Boolean): Husbandry {
        val crops = when {
            resource in PADDY_CROPS || resource != "Wheat" && !isDesert && (culture == "EastAsia" || culture == "SouthAsia" || culture == "Oceania") -> RICE
            resource == "Wheat" -> listOf(RIPE, RIPE, RIPE, PALE, GREEN, SOIL)
            culture == "Mesoamerica" || culture == "NorthAmerica" -> listOf(MAIZE, MAIZE, MAIZE, BEANS, SOIL)
            culture == "Andes" -> listOf(MAIZE, ROOTS, ROOTS, PALE, SOIL)
            culture == "SubSaharan" -> listOf(MILLET, MILLET, BEANS, SOIL, MILLET)
            isDesert -> listOf(GREEN, PALE, GREEN, BEANS, SOIL)
            era >= 5 -> listOf(RIPE, GREEN, PALE, SOIL, LEAFY, BEANS, RAPE, GREEN)
            era >= 3 -> listOf(RIPE, GREEN, PALE, ROOTS, SOIL, BEANS)
            else -> listOf(RIPE, PALE, GREEN, SOIL, BEANS)
        }
        if (crops === RICE) return Husbandry(crops, if (era >= 6) 1 else if (era == 0) 2 else 3, if (era == 0) 0.25f else 0f, 0.018f, "bund", 1f)
        val stones = culture in STONY
        return when {
            era == 0 -> Husbandry(crops, 2, 0.42f, 0.035f, "hurdle", 0.22f)
            era == 1 -> Husbandry(crops, 2, 0.18f, 0.022f, if (stones) "drystone" else null, 0.55f)
            // Open fields: long strips of many owners, the third field at rest
            era == 2 && !stones -> Husbandry(crops, 5, 0.20f, 0.016f, null, 0f)
            era <= 4 -> Husbandry(crops, if (era == 4) 1 else 2, 0.06f, 0.026f, if (stones) "drystone" else if (culture == "America" || culture == "NorthAmerica") "worm" else if (isDesert || culture !in HEDGED) null else "hedge", 0.88f)
            era == 5 -> Husbandry(crops, 1, 0.04f, 0.022f, if (culture in HEDGED) "hedge" else "wire", 0.5f)
            // Hedges grubbed up for the machines
            else -> Husbandry(crops, 1, 0f, 0.008f, if (culture in HEDGED) "hedge" else null, 0.16f)
        }
    }

    fun farm(resource: String?, isDesert: Boolean, isPillaged: Boolean) {
        isWatered = era < 5 && (isDesert || culture == "Egypt" || culture == "NearEast")
        val plots = country.plotsOf(tile)
        val yard = yardOf(plots)
        val way = husbandry(resource, isDesert)
        val worked = ArrayList<Pair<Countryside.Plot, Crop>>()
        for (plot in plots) {
            if (isYard(plot, yard)) continue
            val fit = fitting(plot) ?: continue
            if (works.progress < 1f && isLeftForLater(plot)) continue
            // Nobody sent here by the city: more of it is left to the weeds
            if (country.chance(plot, 1) < way.rest + (if (works.isWorked || era == 0) 0f else IDLE)) {
                // Fallow: weeds, grazed
                if (era > 0) patch(fit, 0f, 1f, 0f, 1f, false, "garden", Paint(1.0f, 0.90f, 0.76f), 0.02f, 0.50f)
                borders(plot, way, isPillaged)
                continue
            }
            // Blocks of plots under one crop, once fields are as wide as the machines want them
            // Before, some neighbours sow the same, or the land would look like a chessboard
            val roll = if (era >= 6 || country.chance(plot, 8) < 0.45f) country.chanceOfBlock(plot, 2) else country.chance(plot, 2)
            // Neighbours flood and harvest together
            val crop = if (works.progress < 1f) SOIL else if (way.crops === RICE) way.crops[((0.25f * roll + 0.75f * country.chanceOfBlock(plot, 3)) * way.crops.size).toInt()] else way.crops[(roll * way.crops.size).toInt()]
            val isAcross = if (era >= 6) country.chanceOfBlock(plot, 4) < 0.4f else country.chance(plot, 4) < 0.4f
            for (i in 0 until way.parts) {
                // In strips every owner decides for himself
                val own = if (way.parts < 3 || way.crops === RICE || country.chance(plot, 10 + i) < 0.55f) crop else way.crops[(country.chance(plot, 20 + i) * way.crops.size).toInt()]
                val shade = 0.84f + 0.16f * country.chance(plot, 30 + i)
                val from = i / way.parts.toFloat()
                val to = (i + 1f) / way.parts
                // Burnt over in patches, trampled elsewhere: never one black square
                val isBurnt = isPillaged && country.chance(plot, 40 + i) < 0.55f
                val paint = if (isPillaged) (if (isBurnt) SCORCHED else TRAMPLED).shade(shade) else own.paint.shade(shade)
                val material = if (isPillaged) (if (isBurnt) "soil" else "garden") else own.material
                if (isAcross) patch(fit, from, to, 0f, 1f, true, material, paint, way.gap) else patch(fit, 0f, 1f, from, to, false, material, paint, way.gap)
            }
            if (era >= 6 && !isPillaged) tramlines(fit, isAcross)
            worked.add(fit to crop)
            if (works.progress > 0.6f) borders(plot, way, isPillaged)
        }
        if (isWatered && works.progress >= 1f) dig()
        farmyard(yard, resource, isDesert)
        if (!isPillaged && works.progress >= 1f) work(worked, isDesert)
        shadeTrees(plots, way)
    }

    /** Somebody at work, and what is left standing after the harvest */
    private fun work(worked: List<Pair<Countryside.Plot, Crop>>, isDesert: Boolean) {
        var isPloughed = false
        var stands = 0
        for ((plot, crop) in worked) {
            if (!works.isBusy) return
            val turn = turnOf(plot)
            val x = localX(plot.middleX)
            val z = localZ(plot.middleZ)
            if (crop.material == "soil" && !isPloughed || era >= 5 && !isPloughed && crop.stand != null && country.chance(plot, 40) < 0.3f) {
                isPloughed = true
                works.team("plough", SCALE) { s, t -> floatArrayOf(localX(plot.xAt(s, t)), localZ(plot.zAt(s, t))) }
            } else if (crop.stand != null && stands < (if (works.isSparing) 1 else 2) && country.chance(plot, 41) < 0.45f) {
                stands++
                for (row in intArrayOf(-1, 1)) works.put(crop.stand, x, z + row * 0.10f, SCALE, turn, isSmall = true)
            } else if (era >= 6 && isDesert && country.chance(plot, 42) < 0.4f) works.put("lateral", x, z, 1f, turn, isSmall = true)
        }
    }

    /** While a farm is being laid out, one plot after the other. Those that wait are pegged out. */
    private fun isLeftForLater(plot: Countryside.Plot): Boolean {
        if (country.chance(plot, 90) < works.progress) return false
        if (country.chance(plot, 91) < 0.5f) works.put("stakes", localX(plot.middleX), localZ(plot.middleZ), 1.9f, turnOf(plot), isPlaced = false, isSmall = false)
        return true
    }

    /** The buildings of a farm that is not finished, or what they will be made of
     *  @return whether that is all there is */
    private fun prepare(x: Float, z: Float, turn: Float): Boolean {
        if (works.progress >= 1f) return false
        works.put("material", x + 0.16f, z + 0.14f, 1.4f, turn, isSmall = false)
        works.walk(x, z + 0.10f, x + 0.24f, z + 0.20f)
        if (works.progress >= Works.BEGUN) return false
        works.yard(x, z, 0.24f, "dirt", TRODDEN)
        works.put("stakes", x, z, 1.7f, turn, isSmall = false)
        return true
    }

    /** From the yard into the fields and back */
    private fun goToWork(x: Float, z: Float) {
        if (!works.isBusy) return
        val away = kotlin.math.atan2(-z, -x) + site.between(-0.5f, 0.5f)
        works.walk(x + kotlin.math.cos(away) * 0.12f, z + kotlin.math.sin(away) * 0.12f, x + kotlin.math.cos(away) * 0.55f, z + kotlin.math.sin(away) * 0.55f)
        if (!isOutlying) works.walk(x - 0.06f, z + 0.13f, x + kotlin.math.cos(away + 0.9f) * 0.50f, z + kotlin.math.sin(away + 0.9f) * 0.50f)
    }

    private fun farmyard(yard: Countryside.Plot, resource: String?, isDesert: Boolean) {
        val turn = turnOf(yard)
        val x = localX(yard.middleX)
        val z = localZ(yard.middleZ)
        // Huts and pens of the first eras would be lost beside their fields
        val grow = if (works.isEarly) 1.24f else 1f
        fun u(a: Float, b: Float) = x + grow * (a * kotlin.math.cos(turn) + b * kotlin.math.sin(turn))
        fun v(a: Float, b: Float) = z + grow * (b * kotlin.math.cos(turn) - a * kotlin.math.sin(turn))
        if (prepare(x, z, turn)) return
        goToWork(x, z)
        if (isOutlying) {
            works.yard(x, z, 0.20f * grow, "dirt", if (isDesert) SANDY else TRODDEN)
            if (site.chance(0.5f)) works.put("barn", x, z - 0.03f, 1.15f * grow, turn + site.between(-0.1f, 0.1f))
            else works.house("cottage", x, z - 0.03f, turn + site.between(-0.1f, 0.1f), 1.25f * grow)
            if (era <= 4) works.put("haystack", u(0.12f, 0.10f), v(0.12f, 0.10f), 1.1f * grow, turn, isSmall = true)
            works.track(x, z)
            return
        }
        works.yard(x, z, 0.29f * grow, "dirt", if (isDesert) SANDY else TRODDEN)
        val side = if (site.chance(0.5f)) 1f else -1f
        if (culture == "Steppe" || era > 0) works.house(if (era < 2) "cottage" else "house", u(-0.13f * side, -0.05f), v(-0.13f * side, -0.05f), turn + site.between(-0.12f, 0.12f), (if (era < 2) 1.4f else 1.2f) * grow)
        else works.house("cottage", u(-0.14f * side, -0.04f), v(-0.14f * side, -0.04f), turn, 1.3f * grow)
        works.put("barn", u(0.12f * side, -0.07f), v(0.12f * side, -0.07f), 1.25f * grow, turn + site.between(-0.1f, 0.1f))
        val isThreshed = era <= 4 && culture in THRESHING
        if (isThreshed) works.put("threshing", u(0.02f, 0.15f), v(0.02f, 0.15f), 1.1f * grow, turn, isSmall = false)
        else if (era <= 4) works.put("haystack", u(0.04f, 0.10f), v(0.04f, 0.10f), 1.2f * grow, turn, isSmall = true)
        if (culture == "Egypt" || culture == "NearEast" || isDesert) works.put("shaduf", u(-0.17f * side, 0.14f), v(-0.17f * side, 0.14f), 1.4f * grow, turn)
        else if (era <= 5) works.put("well", u(-0.10f * side, 0.12f), v(-0.10f * side, 0.12f), 1.2f * grow, isSmall = true)
        if (era in 2..4 && (culture in MILLERS) && (resource == "Wheat" || site.chance(0.25f))) works.put("windmill-body", u(0.27f * side, 0.10f), v(0.27f * side, 0.10f), 1.35f * grow, 0.2f)
        // A row of trees against the wind
        if (era >= 5 && !isDesert) for (i in 0..2) works.tree(u(-0.24f + i * 0.17f, -0.21f), v(-0.24f + i * 0.17f, -0.21f), site.between(0.17f, 0.22f))
        works.track(x, z)
    }

    private fun shadeTrees(plots: List<Countryside.Plot>, way: Husbandry) {
        if (way.crops === RICE && era > 0) {
            for (plot in plots) if (country.chance(plot, 50) < 0.12f) works.tree(localX(plot.x[0]), localZ(plot.z[0]), 0.13f)
            return
        }
        val share = if (era >= 6) 0.08f else if (way.border == "hedge") 0.22f else 0.13f
        for (plot in plots) if (country.chance(plot, 50) < share) works.tree(localX(plot.x[0]), localZ(plot.z[0]), 0.15f + 0.07f * country.chance(plot, 51))
    }

    /** Land won from the water: long strips, a straight ditch along every plot, pumps on the dyke */
    fun polder(isPillaged: Boolean) {
        val plots = country.plotsOf(tile)
        val yard = yardOf(plots)
        val crops = listOf(GREEN, TULIPS, RIPE, BEANS, WHITE_TULIPS, GREEN)
        for (plot in plots) {
            val fit = fitting(plot) ?: continue
            if (!isYard(plot, yard)) for (i in 0..2) {
                val crop = crops[(country.chance(plot, 20 + i) * crops.size).toInt()]
                patch(fit, 0f, 1f, i / 3f, (i + 1) / 3f, false, crop.material, crop.paint.shade(if (isPillaged) 0.4f else 0.95f), 0.012f)
            }
            for (side in intArrayOf(0, 3)) {
                val next = (side + 1) % 4
                bank(plot.x[side], plot.z[side], plot.x[next], plot.z[next], 0.026f, "garden", Paint(0.70f, 0.74f, 0.56f))
                bank(plot.x[side], plot.z[side], plot.x[next], plot.z[next], 0.017f, "pool", Paint(0.74f, 0.84f, 0.86f))
            }
        }
        val x = localX(yard.middleX)
        val z = localZ(yard.middleZ)
        works.yard(x, z, 0.25f, "dirt", TRODDEN)
        works.house("house", x - 0.12f, z - 0.04f, 0.1f, 1.2f)
        works.put("barn", x + 0.13f, z - 0.06f, 1.1f, -0.1f)
        // Kept dry by wind, then by steam and motors, and now the wind makes power
        val pumps = plots.filter { !isYard(it, yard) && fitting(it) != null && hypot(localX(it.x[0]), localZ(it.z[0])) > 0.30f }.sortedBy { it.z[0] }.take(3)
        for ((i, plot) in pumps.withIndex()) {
            if (i == 2 && era < 6) break
            works.put(if (era >= 6) "tower" else if (era >= 4 && i == 0) "station" else "windmill-body", localX(plot.x[0]), localZ(plot.z[0]), if (era >= 6) 1.9f else if (era >= 4 && i == 0) 1.35f else 1.6f, site.between(-0.3f, 0.3f))
        }
        works.track(x, z)
    }

    /** Gardens of those who live beside a works, on the plots that it leaves free. */
    fun gardens(share: Float) {
        for (plot in country.plotsOf(tile)) {
            if (country.chance(plot, 70) > share || hypot(localX(plot.middleX), localZ(plot.middleZ)) < 0.42f) continue
            if (works.taken.any { it.touches(localX(plot.middleX), localZ(plot.middleZ), 0.20f) } || works.isOnRoad(localX(plot.middleX), localZ(plot.middleZ), 0.25f)) continue
            val fit = fitting(plot) ?: continue
            for (i in 0..1) {
                val crop = listOf(BEANS, GREEN, SOIL, ROOTS)[(country.chance(plot, 71 + i) * 4).toInt()]
                patch(fit, i / 2f, (i + 1) / 2f, 0.1f, 0.9f, country.chance(plot, 4) < 0.5f, crop.material, crop.paint.shade(0.92f), 0.05f)
            }
            if (era in 1..5) for (side in 0 until 4) if (country.chanceOfSide(plot, side, 0) < 0.6f) line(plot, side, if (culture in STONY) "drystone" else "fence")
        }
    }

    //endregion
    //region Pastures

    fun pasture(resource: String?, isDesert: Boolean, isPillaged: Boolean) {
        val plots = country.plotsOf(tile)
        val yard = yardOf(plots)
        val (border, share) = when {
            culture == "Steppe" && era < 5 -> null to 0f
            culture == "SubSaharan" && era < 5 -> "thorn" to 0.28f
            era == 0 -> "hurdle" to 0.40f
            era >= 5 -> (if (culture in HEDGED && era == 5) "hedge" else "wire") to 0.85f
            culture in STONY -> "drystone" to 0.70f
            culture == "NorthEurope" && era >= 3 -> "hedge" to 0.85f
            (culture == "America" || culture == "NorthAmerica") -> "worm" to 0.75f
            else -> "fence" to 0.65f
        }
        val paddocks = ArrayList<Countryside.Plot>()
        for (plot in plots) {
            if (!isYard(plot, yard)) {
                val fit = fitting(plot) ?: continue
                paddocks.add(fit)
                val lush = country.chance(plot, 5)
                // Grazed short, grown long, or mown for hay
                if (!isDesert && !(works.isSparing && lush <= 0.82f)) when {
                    era in 2..7 && lush > 0.82f && culture != "Steppe" -> patch(fit, 0f, 1f, 0f, 1f, lush > 0.91f, "crops", Paint(1.02f, 1.04f, 0.86f), 0.03f, 0.60f)
                    else -> patch(fit, 0f, 1f, 0f, 1f, false, "garden", (if (lush < 0.4f) Paint(0.94f, 0.92f, 0.74f) else Paint(0.74f, 0.84f, 0.66f)).shade(if (isPillaged) 0.5f else 1f), 0.03f, 0.50f)
                }
            }
            if (border != null && !isPillaged && country.chance(plot, 90) < works.progress) borders(plot, border, share, "Pasture")
        }
        if (!isPillaged && works.progress >= 1f) herd(paddocks, resource)
        stockyard(yard, isDesert)
        for (plot in plots) if (country.chance(plot, 50) < if (culture == "Steppe") 0.03f else 0.12f) works.tree(localX(plot.x[0]), localZ(plot.z[0]), 0.17f + 0.08f * country.chance(plot, 51))
    }

    private fun herd(paddocks: List<Countryside.Plot>, resource: String?) {
        val (kind, coats) = when (resource) {
            "Sheep" -> if (culture == "Andes") "llama" to LLAMAS else if (culture == "SubSaharan") "goat" to GOATS else "sheep" to FLEECES
            "Horses" -> "horse" to HORSES
            "Cattle" -> if (culture == "SouthAsia" && era < 6) "buffalo" to BUFFALOES else "cow" to if (era >= 6) DAIRY else COWS
            else -> when (culture) {
                "Andes" -> "llama" to LLAMAS
                "Oceania", "EastAsia" -> "pig" to PIGS
                "NearEast", "Egypt" -> "goat" to GOATS
                else -> "sheep" to FLEECES
            }
        }
        val isFlock = kind == "sheep" || kind == "goat" || kind == "pig"
        // Those of the usual kinds also walk about, see TileDecorator
        val isMoving = kind == "cow" && era < 6 || resource == "Sheep" && kind == "sheep" || kind == "horse"
        var left = if (works.isSparing) 5 else if (isMoving) (if (isFlock) 9 else 5) else if (isFlock) 14 else 9
        for (paddock in paddocks.sortedBy { country.chance(it, 6) }) {
            // They keep together, in some of the paddocks
            val count = min(left, (if (isFlock) 5 else 3) + (country.chance(paddock, 7) * 3).toInt())
            left -= count
            if (isMoving) works.paddocks.add(FloatArray(8) { if (it % 2 == 0) localX(paddock.x[it / 2]) else localZ(paddock.z[it / 2]) })
            val faces = site.angle()
            for (i in 0 until count) {
                // Spread so that they do not stand in each other
                val s = 0.14f + 0.72f * (((i * 0.618f) % 1f) + site.between(-0.08f, 0.08f)).coerceIn(0f, 1f)
                val t = 0.16f + 0.68f * (i + site.random.nextFloat() * 0.7f) / count
                val roll = site.random.nextFloat()
                val pose = if (roll < 0.55f) "graze" else if (roll < 0.72f && kind != "horse" && kind != "pig") "lie" else "stand"
                val coat = coats[site.random.nextInt(coats.size)].shade(site.between(0.9f, 1.08f))
                works.put("$kind-$pose", localX(paddock.xAt(s, t)), localZ(paddock.zAt(s, t)), SCALE, faces + site.between(-0.9f, 0.9f), Tints(coat, coat, coat, coat), isPlaced = false)
            }
            if (left <= 0) break
        }
    }

    private fun stockyard(yard: Countryside.Plot, isDesert: Boolean) {
        val turn = turnOf(yard)
        val x = localX(yard.middleX)
        val z = localZ(yard.middleZ)
        // Huts and pens of the first eras would be lost beside their fields
        val grow = if (works.isEarly) 1.24f else 1f
        fun u(a: Float, b: Float) = x + grow * (a * kotlin.math.cos(turn) + b * kotlin.math.sin(turn))
        fun v(a: Float, b: Float) = z + grow * (b * kotlin.math.cos(turn) - a * kotlin.math.sin(turn))
        if (prepare(x, z, turn)) return
        works.yard(x, z, 0.27f * grow, "dirt", if (isDesert) SANDY else TRODDEN)
        val side = if (site.chance(0.5f)) 1f else -1f
        if (culture == "Steppe" && era < 5) {
            for ((a, b) in if (works.isEarly) arrayOf(-0.16f to -0.10f, 0.03f to -0.15f) else arrayOf(-0.17f to -0.10f, 0.0f to -0.16f, 0.15f to -0.08f)) works.house("cottage", u(a * side, b), v(a * side, b), site.angle() * 0.1f, 1.25f * grow)
            works.put("barn", u(-0.12f * side, 0.09f), v(-0.12f * side, 0.09f), 1.2f * grow, turn + 0.4f)
            works.put("fold", u(0.11f * side, 0.08f), v(0.11f * side, 0.08f), 1.25f * grow, turn)
        } else {
            works.put("byre", u(-0.10f * side, -0.09f), v(-0.10f * side, -0.09f), 1.3f * grow, turn + site.between(-0.1f, 0.1f))
            works.put("fold", u(0.13f * side, 0.06f), v(0.13f * side, 0.06f), 1.25f * grow, turn)
            if (era in 2..5) works.house("cottage", u(0.15f * side, -0.14f), v(0.15f * side, -0.14f), turn, 1.25f * grow)
            works.put("haystack", u(-0.16f * side, 0.06f), v(-0.16f * side, 0.06f), 1.15f * grow, turn, isSmall = true)
        }
        works.put("trough", u(-0.04f * side, 0.12f), v(-0.04f * side, 0.12f), 1.25f * grow, turn + 0.3f, isSmall = era < 4)
        works.track(x, z)
    }

    //endregion
    //region Plantations

    /** Rows of the plant on tilled soil, and what is needed to press, boil, dye or dry it */
    fun plantation(resource: String?, isDesert: Boolean, isPillaged: Boolean) {
        val plots = country.plotsOf(tile)
        val yard = yardOf(plots)
        val (plant, colour) = Works.PLANTS[resource] ?: ("bushes" to Paint(0.96f, 0.80f, 0.46f))
        val own = Tints(colour, colour, colour, colour)
        val spacing = if (plant == "orchard" || plant == "palms") 0.20f else 0.135f
        val border = if (culture in STONY) "drystone" else if (culture == "NorthEurope" && era in 3..5) "hedge" else null
        works.reserveTracks(localX(yard.middleX), localZ(yard.middleZ))
        for (plot in plots) {
            if (isYard(plot, yard)) continue
            val fit = fitting(plot) ?: continue
            if (works.progress < 1f && isLeftForLater(plot)) continue
            val turn = turnOf(fit)
            patch(fit, 0f, 1f, 0f, 1f, false, "dirt", (if (isDesert) SANDY else Paint(0.74f, 0.64f, 0.52f)).shade(if (isPillaged) 0.5f else 1f), 0.05f, if (plant == "orchard" || plant == "palms") 0.55f else 0.9f)
            val rows = max(1, (fit.depth / spacing).toInt())
            val isCovered = era >= 6 && country.chance(plot, 60) < 0.30f && !isPillaged
            for (i in 0 until rows) {
                if (isPillaged && country.chance(plot, 61 + i) < 0.5f) continue
                val t = (i + 0.5f) / rows
                works.row(if (isCovered) "tunnel" else plant, localX(fit.xAt(0.5f, t)), localZ(fit.zAt(0.5f, t)), turn, fit.width * 0.90f, 1.35f, own)
            }
            if (border != null && !isPillaged) borders(plot, border, 0.7f, "Plantation")
        }
        val turn = turnOf(yard)
        val x = localX(yard.middleX)
        val z = localZ(yard.middleZ)
        fun u(a: Float, b: Float) = x + a * kotlin.math.cos(turn) + b * kotlin.math.sin(turn)
        fun v(a: Float, b: Float) = z - a * kotlin.math.sin(turn) + b * kotlin.math.cos(turn)
        if (prepare(x, z, turn)) return
        goToWork(x, z)
        works.yard(x, z, 0.28f, "dirt", if (isDesert) SANDY else TRODDEN)
        val side = if (site.chance(0.5f)) 1f else -1f
        works.house(if (era in 1..5) "villa" else "cottage", u(-0.13f * side, -0.07f), v(-0.13f * side, -0.07f), turn, 1.2f)
        works.put(if (era >= 6) "press" else WORKSHOPS[resource] ?: "press", u(0.12f * side, -0.05f), v(0.12f * side, -0.05f), 1.3f, turn, own)
        if (era < 6) works.put("wagon", u(0.02f * side, 0.12f), v(0.02f * side, 0.12f), 1.4f, turn + 0.4f, isSmall = true)
        works.track(x, z)
        for (plot in plots) if (country.chance(plot, 50) < 0.12f) works.tree(localX(plot.x[0]), localZ(plot.z[0]), 0.16f)
    }

    //endregion
    //region Plots

    private fun localX(x: Float) = site.grid.wrapNear(x, site.x) - site.x
    private fun localZ(z: Float) = z - site.z

    /** Of its lines from left to right */
    private fun turnOf(plot: Countryside.Plot) = atan2(-(plot.z[1] + plot.z[2] - plot.z[0] - plot.z[3]), plot.x[1] + plot.x[2] - plot.x[0] - plot.x[3])

    /**
     *  Where the buildings go: behind the middle, where units stand, on level ground and off the road.
     *  Every tile gets one, as this is what tells its improvement from that of its neighbours: if no plot will do, on the best spot between them.
     */
    fun yardOf(plots: List<Countryside.Plot>): Countryside.Plot {
        hamlet()?.let { return it }
        val wishX = if (site.chance(0.5f)) 0.28f else -0.28f
        fun badness(x: Float, z: Float) = hypot(x - wishX, z + 0.45f) + 2f * max(steepness(x, z, YARD), steepness(x, z, YARD / 2)).let { if (it > 0.6f) it + 0.5f else it } + (if (works.isOnRoad(x, z, 0.17f)) 2f else 0f) + (if (distanceToDitch(x, z) < 0.24f) 1f else 0f)
        plots.filter { fitting(it) != null && isInside(localX(it.middleX), localZ(it.middleZ), 0.20f) && !works.isOnRoad(localX(it.middleX), localZ(it.middleZ), 0.17f) && steepness(localX(it.middleX), localZ(it.middleZ), YARD) < 0.45f && distanceToDitch(localX(it.middleX), localZ(it.middleZ)) > 0.24f }
            .minByOrNull { badness(localX(it.middleX), localZ(it.middleZ)) }?.let { return it }
        var best = 0f to -0.2f
        var least = Float.MAX_VALUE
        for (row in -3..3) for (column in -3..3) {
            val x = column * 0.20f
            val z = row * 0.20f
            if (hypot(x, z) > 0.68f) continue
            val penalty = if (works.isFree(x, z)) 0f else 5f
            // The way there alone may be too far
            if (hypot(x - wishX, z + 0.45f) + penalty >= least) continue
            val bad = badness(x, z) + penalty
            if (bad < least) {
                least = bad
                best = x to z
            }
        }
        val x = site.x + best.first
        val z = site.z + best.second
        return Countryside.Plot(0, 0, floatArrayOf(x - YARD, x + YARD, x + YARD, x - YARD), floatArrayOf(z - YARD, z - YARD, z + YARD, z + YARD))
    }

    /** Whether another farm of the same hamlet has the large yard, and only a shed or a cottage stands here */
    private var isOutlying = false

    /** Where three tiles meet, the farms on them stand together. All land is divided into such groups of three. */
    private fun hamlet(): Countryside.Plot? {
        isOutlying = false
        val corner = when (site.grid.tileMap.tileList[tile].position.let { it.x + it.y }.mod(3)) { 0 -> 0; 1 -> 4; else -> 2 }
        val others = intArrayOf(site.grid.neighbors[tile * 6 + (corner + 5) % 6], site.grid.neighbors[tile * 6 + corner])
        if (others.none(::isWorked)) return null
        val localX = HexGrid3D.CORNER_X[corner] * TO_CORNER
        val localZ = HexGrid3D.CORNER_Z[corner] * TO_CORNER
        if (!works.isFree(localX, localZ) || works.isOnRoad(localX, localZ, 0.20f) || distanceToDitch(localX, localZ) < 0.20f || steepness(localX, localZ, YARD) > 0.35f) return null
        isOutlying = others.any { isWorked(it) && Noise3D.hash(it, 0, 287) > Noise3D.hash(tile, 0, 287) }
        val x = site.x + localX
        val z = site.z + localZ
        // In line with the fields
        val turn = country.turnAt(x, z)
        val c = kotlin.math.cos(turn) * YARD
        val s = kotlin.math.sin(turn) * YARD
        return Countryside.Plot(0, 0, floatArrayOf(x - c - s, x + c - s, x + c + s, x - c + s), floatArrayOf(z + s - c, z - s - c, z - s + c, z + s + c))
    }

    private fun isWorked(tile: Int) = tile >= 0 && works.improvementOf(tile).let { it == "Farm" || it == "Pasture" || it == "Plantation" }

    /** Whether the farmyard takes this plot */
    private fun isYard(plot: Countryside.Plot, yard: Countryside.Plot) = plot === yard || hypot(plot.middleX - yard.middleX, plot.middleZ - yard.middleZ) < 0.28f

    /** Greatest rise per length around a place */
    private fun steepness(x: Float, z: Float, reach: Float): Float {
        val height = works.ground(x, z)
        return max(max(abs(works.ground(x - reach, z) - height), abs(works.ground(x + reach, z) - height)), max(abs(works.ground(x, z - reach) - height), abs(works.ground(x, z + reach) - height))) / reach
    }

    /** How far a place is inside the tile it belongs to, or with a negative [margin], at most that far outside */
    private fun isInside(x: Float, z: Float, margin: Float) = (0 until 6).all { k ->
        val awayX = HexGrid3D.NEIGHBOR_X[k]
        val awayZ = HexGrid3D.NEIGHBOR_Z[k]
        (x * awayX + z * awayZ) / HexGrid3D.SQRT3 < HexGrid3D.SQRT3 / 2 - margin
    }

    /** Whether nobody would take land for worked that is not: crops reach only a little over the edge of the tile there */
    private fun isOurs(x: Float, z: Float): Boolean {
        if (isInside(x, z, -OVERHANG)) return true
        val there = country.tileAt(site.x + x, site.z + z)
        return there < 0 || there == tile || works.improvementOf(there) != null
    }

    private val fits = HashMap<Countryside.Plot, Countryside.Plot?>()
    private val heights = FloatArray(9)

    /** The plot, or as much of it as lies on dry and level enough land where nobody else has built */
    fun fitting(plot: Countryside.Plot): Countryside.Plot? {
        // Asked for more than once, and dear on hills
        if (plot in fits) return fits[plot]
        var whole: Countryside.Plot? = plot
        for (ditch in ditches) whole = whole?.let { beside(it, ditch) }
        whole = whole?.let { works.clearing.fit(it, site.x, site.z) }
        val fit = whole?.let { if (isTillable(it)) it else PARTS.firstNotNullOfOrNull { (s0, s1, t0, t1) -> it.part(s0, t0, s1, t0, s1, t1, s0, t1).takeIf(::isTillable) } }
        fits[plot] = fit
        return fit
    }

    private fun isTillable(plot: Countryside.Plot): Boolean {
        // Also half way along each side: a river is narrower than a field, and so is a cliff
        for (i in 0 until 9) {
            val x = localX(plot.xAt(i % 3 / 2f, i / 3 / 2f))
            val z = localZ(plot.zAt(i % 3 / 2f, i / 3 / 2f))
            if (!isOurs(x, z)) return false
            heights[i] = works.heightIfFree(x, z)
            if (heights[i].isNaN()) return false
        }
        // Opposite sides need not be of the same length
        fun length(s0: Float, t0: Float, s1: Float, t1: Float) = hypot(plot.xAt(s1, t1) - plot.xAt(s0, t0), plot.zAt(s1, t1) - plot.zAt(s0, t0))
        for (i in 0 until 3) {
            val at = i / 2f
            if (!isEven(heights[i * 3], heights[i * 3 + 1], heights[i * 3 + 2], length(0f, at, 1f, at) / 2)) return false
            if (!isEven(heights[i], heights[i + 3], heights[i + 6], length(at, 0f, at, 1f) / 2)) return false
        }
        return true
    }

    /** Three heights in a row, [step] apart: neither too steep for a plough nor over an edge */
    private fun isEven(a: Float, b: Float, c: Float, step: Float) = abs(a - b) < STEEP * step && abs(b - c) < STEEP * step && abs(a - 2 * b + c) < BENT * step

    private fun borders(plot: Countryside.Plot, way: Husbandry, isPillaged: Boolean) {
        if (way.border != null && !isPillaged) borders(plot, way.border, way.borderShare, "Farm")
    }

    /** Along the plot's own sides, and the shared ones if nobody else puts something there. Always the same ones have gaps. */
    private fun borders(plot: Countryside.Plot, border: String, share: Float, improvement: String) {
        for (side in 0 until 4) {
            val beside = country.tileBeside(plot, side)
            val isShared = beside >= 0 && works.improvementOf(beside).let { it == "Farm" || it == "Pasture" || it == "Plantation" || it == "Polder" }
            if (isShared && side in 1..2) continue // drawn by the other, as its left or back
            val isOutside = beside < 0 || works.improvementOf(beside) != improvement
            // Several plots make one paddock
            if (!isOutside && improvement == "Pasture" && isWithinBlock(plot, side)) continue
            // Beasts must be kept in. Between crops of the same people often nothing is needed, or people walk there.
            val isLoose = improvement != "Pasture" && (border == "drystone" || border == "worm")
            val wanted = if (isOutside && improvement == "Pasture") max(share, 0.8f) else if (isLoose && isWithinBlock(plot, side)) share * 0.22f else if (isLoose) share * 0.66f else if (border == "hedge" && improvement != "Pasture" && isWithinBlock(plot, side)) share * 0.55f else share
            if (country.chanceOfSide(plot, side, 0) <= wanted) line(plot, side, border)
            else if ((isLoose || border == "hedge" && !isOutside && improvement != "Pasture") && country.chanceOfSide(plot, side, 1) < 0.30f) line(plot, side, "path")
        }
    }

    /** Whether the plot beyond belongs to the same two by two */
    private fun isWithinBlock(plot: Countryside.Plot, side: Int) = when (side) {
        0 -> plot.row and 1 == 1
        1 -> plot.column and 1 == 0
        2 -> plot.row and 1 == 0
        else -> plot.column and 1 == 1
    }

    /** Along one side of a plot. Walls and fences have fallen down in places and are nowhere of the same height. */
    private fun line(plot: Countryside.Plot, side: Int, border: String) {
        val fromX = plot.x[side]
        val fromZ = plot.z[side]
        val toX = plot.x[(side + 1) % 4]
        val toZ = plot.z[(side + 1) % 4]
        if (border == "bund") return bank(fromX, fromZ, toX, toZ, 0.018f, "garden", Paint(0.72f, 0.70f, 0.58f))
        if (border == "path") return bank(fromX, fromZ, toX, toZ, 0.012f, "dirt", Paint(0.74f, 0.66f, 0.50f))
        val gaps = when (border) { "drystone" -> 0.24f; "worm", "fence" -> 0.10f; "hedge" -> 0.07f; else -> 0f }
        val pieces = max(1, (hypot(toX - fromX, toZ - fromZ) / (if (gaps > 0.2f) 0.18f else 0.27f) + 0.5f).toInt())
        for (i in 0 until pieces) {
            val state = country.chanceOfSide(plot, side, 2 + i)
            if (state < gaps) continue
            if (distanceToDitch(localX(mix(fromX, toX, (i + 0.5f) / pieces)), localZ(mix(fromZ, toZ, (i + 0.5f) / pieces))) < 0.09f) continue
            if (!isPassable(mix(fromX, toX, i / pieces.toFloat()), mix(fromZ, toZ, i / pieces.toFloat()), mix(fromX, toX, (i + 1f) / pieces), mix(fromZ, toZ, (i + 1f) / pieces))) continue
            works.piece(
                border, localX(mix(fromX, toX, i / pieces.toFloat())), localZ(mix(fromZ, toZ, i / pieces.toFloat())),
                localX(mix(fromX, toX, (i + 1f) / pieces)), localZ(mix(fromZ, toZ, (i + 1f) / pieces)),
                if (border == "hedge") 1.15f else if (border == "drystone") 0.85f + 0.45f * state else 1.3f, isSmall = border != "hedge" && border != "drystone"
            )
        }
    }

    /** Whether a line can be laid here without going over an edge */
    private fun isPassable(fromX: Float, fromZ: Float, toX: Float, toZ: Float): Boolean {
        val step = hypot(toX - fromX, toZ - fromZ) / 2
        return isEven(works.ground(localX(fromX), localZ(fromZ)), works.ground(localX((fromX + toX) / 2), localZ((fromZ + toZ) / 2)), works.ground(localX(toX), localZ(toZ)), step)
    }

    /** What is dug on this tile and on farms around it, relative to the middle of this one */
    private val ditches by lazy(LazyThreadSafetyMode.NONE) {
        val found = ArrayList<Irrigation.Ditch>()
        if (isWatered) country.irrigation?.let { irrigation ->
            for (k in -1 until 6) {
                val there = if (k < 0) tile else site.grid.neighbors[tile * 6 + k]
                if (there < 0 || k >= 0 && works.improvementOf(there) != "Farm") continue
                val x = if (k < 0) 0f else HexGrid3D.NEIGHBOR_X[k]
                val z = if (k < 0) 0f else HexGrid3D.NEIGHBOR_Z[k]
                for (it in irrigation.ditches(there, ::isFarm)) found.add(it.moved(x, z))
            }
        }
        found
    }
    private var isWatered = false
    private fun isFarm(tile: Int) = tile >= 0 && works.improvementOf(tile) == "Farm"

    private fun distanceToDitch(x: Float, z: Float) = ditches.minOfOrNull {
        val dx = it.x1 - it.x0
        val dz = it.z1 - it.z0
        val t = (((x - it.x0) * dx + (z - it.z0) * dz) / (dx * dx + dz * dz)).coerceIn(0f, 1f)
        hypot(x - it.x0 - t * dx, z - it.z0 - t * dz)
    } ?: Float.MAX_VALUE

    /** Water between pale banks, nowhere quite as wide as before */
    private fun dig() {
        val own = country.irrigation?.ditches(tile, ::isFarm) ?: return
        // Beside the river it may go on where nothing else can be built
        val isAtShore = own.any { it.kind == Irrigation.Kind.Mouth }
        for (isWater in booleanArrayOf(false, true)) for (it in own) {
            val material = if (isWater) "pool" else "dirt"
            val paint = if (isWater) Paint(0.50f, 0.68f, 0.68f) else Paint(1.20f, 1.08f, 0.82f)
            if (it.kind == Irrigation.Kind.Pond) {
                pond((it.x0 + it.x1) / 2, it.z0, if (isWater) it.half else it.half + 0.024f, material, paint)
                continue
            }
            val isMouth = it.kind == Irrigation.Kind.Mouth
            val length = hypot(it.x1 - it.x0, it.z1 - it.z0)
            val pieces = max(1, (length / 0.13f + 0.5f).toInt())
            val dx = (it.x1 - it.x0) / length
            val dz = (it.z1 - it.z0) / length
            // A little further at both ends, or there would be a notch where it turns
            fun at(i: Int) = if (i == 0) -it.half else if (i == pieces) length + it.half else length * i / pieces
            fun half(i: Int): Float {
                val a = at(i)
                val size = it.half * (0.80f + 0.45f * Noise3D.hash(((site.x + it.x0 + a * dx) * 16).toInt(), ((site.z + it.z0 + a * dz) * 16).toInt(), 288))
                // Its mouth is wide
                return (if (isMouth) size * (1 + 0.9f * i / pieces) else size) + if (isWater) 0f else 0.024f
            }
            for (i in 0 until pieces) {
                val x0 = it.x0 + at(i) * dx
                val z0 = it.z0 + at(i) * dz
                val x1 = it.x0 + at(i + 1) * dx
                val z1 = it.z0 + at(i + 1) * dz
                val isAllowed = isAtShore || works.isFree(x0, z0) && works.isFree(x1, z1)
                if (!isAllowed || !isMouth && !isPassable(site.x + x0, site.z + z0, site.x + x1, site.z + z1)) continue
                val from = half(i)
                val to = half(i + 1)
                val piece = Countryside.Plot(0, 0, floatArrayOf(site.x + x0 + dz * from, site.x + x1 + dz * to, site.x + x1 - dz * to, site.x + x0 - dz * from), floatArrayOf(site.z + z0 - dx * from, site.z + z1 - dx * to, site.z + z1 + dx * to, site.z + z0 + dx * from))
                patch(piece, 0f, 1f, 0f, 1f, false, material, paint, 0f)
            }
        }
    }

    /** Eight-sided, in line with the fields: three strips */
    private fun pond(x: Float, z: Float, radius: Float, material: String, paint: Paint) {
        if (!works.isFree(x, z)) return
        val turn = country.turnAt(site.x + x, site.z + z)
        val c = kotlin.math.cos(turn) * radius
        val s = kotlin.math.sin(turn) * radius
        val rows = floatArrayOf(-0.95f, -0.42f, 0.38f, 1f)
        val widths = floatArrayOf(0.50f, 1.15f, 1.05f, 0.42f)
        for (i in 0 until 3) {
            val xs = floatArrayOf(-widths[i], widths[i], widths[i + 1], -widths[i + 1])
            val zs = floatArrayOf(rows[i], rows[i], rows[i + 1], rows[i + 1])
            patch(Countryside.Plot(0, 0, FloatArray(4) { site.x + x + xs[it] * c + zs[it] * s }, FloatArray(4) { site.z + z - xs[it] * s + zs[it] * c }), 0f, 1f, 0f, 1f, false, material, paint, 0f)
        }
    }

    /** The larger part of a plot beside a ditch that crosses it; null if there is not much left */
    private fun beside(plot: Countryside.Plot, ditch: Irrigation.Ditch): Countryside.Plot? {
        // As if it were a rectangle
        val x = localX(plot.xAt(0f, 0.5f))
        val z = localZ(plot.zAt(0f, 0.5f))
        val x0 = localX(plot.xAt(0.5f, 0f))
        val z0 = localZ(plot.zAt(0.5f, 0f))
        val acrossX = (localX(plot.xAt(1f, 0.5f)) - x) / (plot.width * plot.width)
        val acrossZ = (localZ(plot.zAt(1f, 0.5f)) - z) / (plot.width * plot.width)
        val alongX = (localX(plot.xAt(0.5f, 1f)) - x0) / (plot.depth * plot.depth)
        val alongZ = (localZ(plot.zAt(0.5f, 1f)) - z0) / (plot.depth * plot.depth)
        fun s(px: Float, pz: Float) = (px - x) * acrossX + (pz - z) * acrossZ
        fun t(px: Float, pz: Float) = (px - x0) * alongX + (pz - z0) * alongZ
        val sFrom = s(ditch.x0, ditch.z0)
        val tFrom = t(ditch.x0, ditch.z0)
        val ds = s(ditch.x1, ditch.z1) - sFrom
        val dt = t(ditch.x1, ditch.z1) - tFrom
        val marginS = (ditch.half + 0.02f) / plot.width
        val marginT = (ditch.half + 0.02f) / plot.depth
        // Does it get inside at all, or do its banks?
        var isCrossed = false
        for (i in 0..12) {
            val a = i / 12f
            if (sFrom + a * ds > 0.02f - marginS && sFrom + a * ds < 0.98f + marginS && tFrom + a * dt > 0.02f - marginT && tFrom + a * dt < 0.98f + marginT) isCrossed = true
        }
        if (!isCrossed) return plot
        var best: Countryside.Plot? = null
        var most = 0.28f
        fun offer(size: Float, part: () -> Countryside.Plot) {
            if (size <= most) return
            most = size
            best = part()
        }
        if (abs(dt) > 0.01f) {
            val back = sFrom - tFrom / dt * ds
            val front = sFrom + (1 - tFrom) / dt * ds
            val slant = marginS * hypot(1f, (front - back) * plot.width / plot.depth)
            if (min(back, front) - slant > 0f) min(back - slant, 1f).let { b -> min(front - slant, 1f).let { f -> offer((b + f) / 2) { plot.part(0f, 0f, b, 0f, f, 1f, 0f, 1f) } } }
            if (max(back, front) + slant < 1f) max(back + slant, 0f).let { b -> max(front + slant, 0f).let { f -> offer(1 - (b + f) / 2) { plot.part(b, 0f, 1f, 0f, 1f, 1f, f, 1f) } } }
        }
        if (abs(ds) > 0.01f) {
            val left = tFrom - sFrom / ds * dt
            val right = tFrom + (1 - sFrom) / ds * dt
            val slant = marginT * hypot(1f, (right - left) * plot.depth / plot.width)
            if (min(left, right) - slant > 0f) min(left - slant, 1f).let { l -> min(right - slant, 1f).let { r -> offer((l + r) / 2) { plot.part(0f, 0f, 1f, 0f, 1f, r, 0f, l) } } }
            if (max(left, right) + slant < 1f) max(left + slant, 0f).let { l -> max(right + slant, 0f).let { r -> offer(1 - (l + r) / 2) { plot.part(0f, l, 1f, r, 1f, 1f, 0f, 1f) } } }
        }
        return best
    }

    /** Wheels always take the same lines through the crop. As one line for both, as narrower ones would be dashes from the usual distance. */
    private fun tramlines(plot: Countryside.Plot, isAcross: Boolean) {
        for (at in floatArrayOf(0.32f, 0.70f)) {
            if (isAcross) bank(plot.xAt(at, 0f), plot.zAt(at, 0f), plot.xAt(at, 1f), plot.zAt(at, 1f), 0.011f, "dirt", Paint(0.80f, 0.74f, 0.50f), isSmall = true, alpha = 0.55f)
            else bank(plot.xAt(0f, at), plot.zAt(0f, at), plot.xAt(1f, at), plot.zAt(1f, at), 0.011f, "dirt", Paint(0.80f, 0.74f, 0.50f), isSmall = true, alpha = 0.55f)
        }
    }

    private fun bank(fromX: Float, fromZ: Float, toX: Float, toZ: Float, half: Float, material: String, paint: Paint, isSmall: Boolean = false, alpha: Float = 1f) {
        val length = hypot(toX - fromX, toZ - fromZ).coerceAtLeast(0.001f)
        val x = -(toZ - fromZ) / length * half
        val z = (toX - fromX) / length * half
        if (!works.isFree(localX(fromX), localZ(fromZ)) || !works.isFree(localX(toX), localZ(toZ)) || !isPassable(fromX, fromZ, toX, toZ)) return
        val strip = Countryside.Plot(0, 0, floatArrayOf(fromX - x, toX - x, toX + x, fromX + x), floatArrayOf(fromZ - z, toZ - z, toZ + z, fromZ + z))
        patch(strip, 0f, 1f, 0f, 1f, false, material, paint, 0f, alpha, isSmall)
    }

    /**
     *  Part of a plot with one material, following the ground.
     *  @param isAcross Furrows run from back to front instead of from left to right
     *  @param gap Left free on all sides
     */
    private fun patch(plot: Countryside.Plot, s0: Float, s1: Float, t0: Float, t1: Float, isAcross: Boolean, material: String, paint: Paint, gap: Float, alpha: Float = 1f, isSmall: Boolean = false) {
        val strip = Prefabs.strip(material)
        val width = plot.width * (s1 - s0)
        val depth = plot.depth * (t1 - t0)
        val gapS = min(0.3f, gap / 2 / width) * (s1 - s0)
        val gapT = min(0.3f, gap / 2 / depth) * (t1 - t0)
        val along = if (isAcross) depth else width
        val across = if (isAcross) width else depth
        val stripDepth = (strip.bottom - strip.top) * ATLAS_HEIGHT * UNITS_PER_PIXEL
        // Flat land needs fewer points to be followed
        val columns = max(1, (along / (if (site.field.isHill(tile)) 0.17f else 0.27f) + 0.6f).toInt())
        val rows = max(1, (across / stripDepth + 0.4f).toInt())
        if (!ground.hasRoomFor((columns + 1) * rows * 2)) return
        val repeats = GroundBatch.repeatsPerUnit(0.24f)
        val shift = abs(plot.middleX * 0.37f + plot.middleZ * 0.61f + t0 * 0.3f + s0 * 0.7f) % 1f
        fun corner(a: Float, b: Float, v: Float): Int {
            // a along the furrows, b across them from front to back
            val s = if (isAcross) mix(s0 + gapS, s1 - gapS, b) else mix(s0 + gapS, s1 - gapS, a)
            val t = if (isAcross) mix(t0 + gapT, t1 - gapT, a) else mix(t1 - gapT, t0 + gapT, b)
            return ground.vertexAnywhere(tile, localX(plot.xAt(s, t)), localZ(plot.zAt(s, t)), strip, shift + a * along * repeats, v, paint, alpha, isLevel = true)
        }
        var first = -1
        for (row in 0 until rows) {
            var before = -1
            for (column in 0..columns) {
                val near = corner(column / columns.toFloat(), row / rows.toFloat(), 0f)
                if (first < 0) first = near
                corner(column / columns.toFloat(), (row + 1f) / rows, 1f)
                if (before >= 0) {
                    ground.nearTriangle(before, near, before + 1)
                    ground.nearTriangle(near, near + 1, before + 1)
                }
                before = near
            }
        }
        // From high above one large strip will do, on level land as a single rectangle
        if (!isSmall) ground.farStrip(first, columns, rows, if (site.field.isHill(tile)) 1 else columns)
    }

    //endregion

    companion object {
        /** Share of the plots that lie fallow on top of the usual ones where nobody works */
        private const val IDLE = 0.40f
        /** Of what is made in the size of houses */
        private const val SCALE = 1.4f
        private const val ATLAS_HEIGHT = 2048
        /** Rise per length, and change of it, that crops can follow. Beyond, they would hang down a cliff like a cloth. */
        private const val STEEP = 0.78f
        private const val BENT = 0.60f
        /** What is used of a plot that does not fit as a whole, the largest first: left, right, back, front */
        private val PARTS = listOf(
            listOf(0.11f, 0.89f, 0.11f, 0.89f), listOf(0f, 0.62f, 0f, 1f), listOf(0.38f, 1f, 0f, 1f), listOf(0f, 1f, 0f, 0.60f), listOf(0f, 1f, 0.40f, 1f),
            listOf(0.21f, 0.79f, 0.21f, 0.79f), listOf(0f, 0.55f, 0f, 0.55f), listOf(0.45f, 1f, 0f, 0.55f), listOf(0f, 0.55f, 0.45f, 1f), listOf(0.45f, 1f, 0.45f, 1f)
        )
        /** Of the crops of one tile into another where nothing is worked */
        private const val OVERHANG = 0.12f
        /** Half the size of a farmyard */
        private const val YARD = 0.22f
        /** Where the farm of a hamlet stands, on the way from the middle of the tile to the corner */
        private const val TO_CORNER = 0.70f
        /** A strip of 48 pixels is laid out 0.24 wide */
        private const val UNITS_PER_PIXEL = 0.24f / 48

        private val TRODDEN = Paint(0.92f, 0.84f, 0.72f)
        private val SANDY = Paint(1.10f, 1.0f, 0.84f)

        private val STONY = setOf("Mediterranean", "NearEast", "Andes")
        private val HEDGED = setOf("NorthEurope")
        private val THRESHING = setOf("Mediterranean", "NearEast", "Egypt", "SouthAsia", "EastAsia", "SubSaharan")
        private val MILLERS = setOf("NorthEurope", "Mediterranean", "EastEurope", "America")
        /** From mods */
        private val PADDY_CROPS = setOf("Rice", "Taro")

        private val RIPE = Crop("wheat", Paint(0.98f, 0.87f, 0.84f), "stooks")
        private val PALE = Crop("wheat", Paint(1.02f, 0.99f, 1.14f), "stooks")
        private val GREEN = Crop("crops", Paint(0.90f, 0.95f, 0.88f))
        private val SOIL = Crop("soil", Paint(1f, 1f, 1f))
        private val BEANS = Crop("garden", Paint(0.82f, 0.92f, 0.76f))
        private val ROOTS = Crop("crops", Paint(0.86f, 0.98f, 1.04f))
        private val RAPE = Crop("wheat", Paint(1.0f, 1.04f, 0.80f))
        /** Beet, potatoes, clover */
        private val LEAFY = Crop("crops", Paint(0.74f, 0.88f, 0.80f))
        private val SCORCHED = Paint(0.52f, 0.50f, 0.50f)
        private val TRAMPLED = Paint(0.80f, 0.68f, 0.52f)
        private val TULIPS = Crop("crops", Paint(1.22f, 0.62f, 0.72f))
        private val WHITE_TULIPS = Crop("crops", Paint(1.22f, 1.12f, 0.80f))
        private val MAIZE = Crop("crops", Paint(1.02f, 1.02f, 0.80f))
        private val MILLET = Crop("wheat", Paint(0.96f, 0.80f, 0.66f), "stooks")
        /** Flooded, planted, green, ripening */
        private val RICE = listOf(Crop("paddy", Paint(1f, 1f, 1f)), Crop("paddy", Paint(0.92f, 1.0f, 0.90f)), Crop("crops", Paint(0.80f, 0.96f, 0.72f)), Crop("crops", Paint(0.92f, 1.02f, 0.72f)), Crop("wheat", Paint(0.94f, 0.98f, 0.76f), "stooks"))

        /** Where the harvest is worked up, until everything goes into steel tanks */
        private val WORKSHOPS = mapOf("Sugar" to "sugar", "Dyes" to "dyes", "Cotton" to "dyes", "Silk" to "drying", "Spices" to "drying", "Incense" to "drying", "Cocoa" to "drying")

        private val COWS = listOf(Paint(0.62f, 0.40f, 0.26f), Paint(0.46f, 0.30f, 0.21f), Paint(0.86f, 0.76f, 0.62f), Paint(0.28f, 0.23f, 0.21f))
        private val DAIRY = listOf(Paint(0.96f, 0.95f, 0.92f), Paint(0.20f, 0.19f, 0.19f), Paint(0.90f, 0.88f, 0.86f), Paint(0.60f, 0.36f, 0.24f))
        private val BUFFALOES = listOf(Paint(0.30f, 0.27f, 0.26f), Paint(0.38f, 0.33f, 0.30f))
        private val FLEECES = listOf(Paint(1.02f, 0.99f, 0.91f), Paint(0.96f, 0.92f, 0.82f), Paint(1.02f, 0.99f, 0.91f), Paint(0.42f, 0.34f, 0.28f))
        private val GOATS = listOf(Paint(0.30f, 0.25f, 0.22f), Paint(0.70f, 0.50f, 0.34f), Paint(0.90f, 0.86f, 0.78f))
        private val LLAMAS = listOf(Paint(0.96f, 0.90f, 0.78f), Paint(0.60f, 0.42f, 0.29f), Paint(0.84f, 0.70f, 0.52f))
        private val HORSES = listOf(Paint(0.50f, 0.30f, 0.19f), Paint(0.34f, 0.22f, 0.16f), Paint(0.78f, 0.62f, 0.44f), Paint(0.76f, 0.74f, 0.71f))
        private val PIGS = listOf(Paint(0.32f, 0.28f, 0.27f), Paint(0.90f, 0.68f, 0.60f))
    }
}
