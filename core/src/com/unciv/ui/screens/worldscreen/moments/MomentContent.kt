package com.unciv.ui.screens.worldscreen.moments

import com.unciv.models.ruleset.unique.Unique
import com.unciv.logic.civilization.managers.GoldenAgeManager
import com.unciv.ui.components.extensions.surroundWithCircle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.unciv.logic.civilization.Civilization
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.Policy
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.stats.Stats
import com.unciv.models.translations.tr
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechUnlocks
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderFigure
import com.unciv.ui.theme.LeaderMood
import com.unciv.ui.theme.ThemeStyles

/** What a [MomentCard] shows and plays. All texts are translated already. */
class MomentContent(
    val kicker: String,
    val title: String,
    val art: Actor,
    val lines: List<String> = emptyList(),
    val icons: List<Pair<Actor, String>> = emptyList(),
    val quote: String = "",
    /** Counts up from zero, in front of its unit */
    val count: Pair<Int, String>? = null,
    val button: Pair<String, () -> Unit>? = null,
    val sound: UncivSound = UncivSound.Silent,
    val music: Pair<String, List<String>>? = null,
    val voice: String? = null,
    /** Color of the era. With it the card opens with a wide picture instead of a small icon. */
    val bannerColor: Color? = null,
    /** Fills the banner, if there is such a picture */
    val picture: Drawable? = null,
) {
    companion object {
        const val artSize = 96f
        const val bannerArtSize = 128f
        private const val leaderSize = 140f
        private const val eraEmblemSize = 156f
        private const val iconSize = 38f
        private const val maxIcons = 6

        private fun ink(): Color = ThemeStyles.textColorOn("WorldScreen/Moment/Card", Color.BLACK)

        /** @param color `null` for images with their own colors */
        private fun image(path: String, size: Float = artSize, color: Color? = ink()): Actor =
            StatArt.painted(path)?.apply { setSize(size, size) } ?: ImageGetter.getImage(if (ImageGetter.imageExists(path)) path else "OtherIcons/Star").apply {
                setSize(size, size)
                if (color != null) this.color = color.cpy()
            }

        /** An icon in a brass ring, for what has no picture of its own in the theme */
        private fun emblem(path: String): Actor = image(path, artSize * (if (StatArt.painted(path) != null) 0.8f else 0.55f), BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD))
            .surroundWithCircle(artSize, false, BaseScreen.skinStrings.skinConfig.baseColor)
            .surroundWithCircle(artSize + 8f, false, BaseScreen.skinStrings.getNamedColor("brass-800", Color.BROWN))

        /** World wonders have only black drawings: a brass medal becomes them more than a white disc. A mod's picture stays as it is. */
        private fun wonderEmblem(name: String, size: Float): Actor =
            if (StatArt.isOn && ImageGetter.imageExists("BuildingIcons/$name") && !ImageGetter.imageExists("BuildingPortraits/$name"))
                image("BuildingIcons/$name", size * 0.66f, null)
                    .surroundWithCircle(size * 0.9f, false, BaseScreen.skinStrings.getNamedColor("brass-400", Color.GOLD))
                    .surroundWithCircle(size, false, BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD))
                    .surroundWithCircle(size + 6f, false, BaseScreen.skinStrings.getNamedColor("brass-800", Color.BROWN))
            else ImageGetter.getConstructionPortrait(name, size)

        /** The slot for pictures of wonders, filled by mods with `WonderImages/<name>`. About 3:1, the edges may get cut off. */
        fun wonderPicture(wonder: String): Drawable? =
            if (ImageGetter.wonderImageExists(wonder)) ImageGetter.getWonderImage(wonder).drawable else null

        private fun eraColor(civ: Civilization, era: String = civ.getEra().name): Color =
            civ.gameInfo.ruleset.eras[era]?.getColor() ?: Color.WHITE.cpy()

        /** A Golden Age lasts as long as speed and uniques make it: the card says what the button will */
        internal fun asItWillBe(unique: Unique, civ: Civilization): String =
            if (unique.type != UniqueType.OneTimeEnterGoldenAgeTurns) unique.getDisplayText()
            else unique.getDisplayText().replace("[${unique.params[0]}]", "[${civ.goldenAges.calculateGoldenAgeLength(unique.params[0].toInt())}]")

        /** The message for a toast, untranslated. The same texts as in the notification list, where there is one. */
        fun toastText(moment: Moment, civ: Civilization): String = when (moment.kind) {
            MomentKind.Victory -> "Victory!"
            MomentKind.Defeat -> "You have been defeated"
            MomentKind.WarDeclared ->
                if (moment.others.isEmpty()) "[${moment.subject}] has declared war on us!"
                else if (moment.number == 1) "We are at war with [${moment.others.size + 1}] enemies!"
                else "[${moment.others.size + 1}] enemies have declared war on us!"
            MomentKind.CityCaptured -> "We have conquered the city of [${moment.subject}]!"
            MomentKind.CityLost -> when {
                moment.place.isEmpty() -> "Our city of [${moment.subject}] has been destroyed!"
                moment.number == 1 -> "Our capital [${moment.subject}] has fallen to [${moment.place}]!"
                else -> "Our city of [${moment.subject}] has fallen to [${moment.place}]!"
            }
            MomentKind.CivilianLost ->
                if (moment.number == 1) "An enemy [${moment.place}] has destroyed our [${moment.subject}]"
                else "An enemy [${moment.place}] has captured our [${moment.subject}]"
            MomentKind.CityRazed -> "[${moment.subject}] has been razed to the ground!"
            MomentKind.CityLiberated ->
                if (moment.place.isEmpty() || moment.place == moment.subject) "We have taken back our city of [${moment.subject}]!"
                else "We have freed [${moment.subject}] and returned it to [${moment.place}]!"
            MomentKind.WonderBuilt -> "[${moment.subject}] has been built in [${moment.place}]"
            MomentKind.CityFounded -> "[${moment.subject}] has been founded!"
            MomentKind.NaturalWonderFound -> "We have discovered [${moment.subject}]!"
            MomentKind.GreatPersonBorn -> "A [${moment.subject}] has been born!"
            MomentKind.TechResearched -> "Research of [${moment.subject}] has completed!"
            MomentKind.EraEntered -> "You have entered the [${moment.subject}]!"
            MomentKind.GoldenAgeBegun -> "You have entered a Golden Age!"
            MomentKind.GoldenAgeEnded -> "Our Golden Age has ended"
            MomentKind.PolicyBranchCompleted -> "The [${moment.subject}] branch is complete!"
            MomentKind.PantheonFounded -> "You have founded a pantheon!"
            MomentKind.ReligionFounded -> "You have founded [${civ.religionManager.religion?.getReligionDisplayName() ?: moment.subject}]!"
            MomentKind.ReligionEnhanced -> "You have enhanced [${civ.religionManager.religion?.getReligionDisplayName() ?: moment.subject}]!"
            MomentKind.WonderLost ->
                if (moment.place.isEmpty()) "[${moment.subject}] has been built in a faraway land"
                else "[${moment.subject}] has been built in [${moment.place}]"
        }

        /** Who is against us, and who is with us against them */
        private fun worldWar(moment: Moment, civ: Civilization, button: Pair<String, () -> Unit>?): MomentContent {
            fun names(civs: List<Civilization>) = civs.joinToString(", ") { it.civName.tr(hideIcons = true) }
            val enemies = (listOf(moment.subject) + moment.others).map { civ.gameInfo.getCivilization(it) }
                .sortedBy { it.isCityState }
            val withUs = civ.getKnownCivs().filter { ally ->
                ally.allyCiv == civ && enemies.any { ally.isAtWarWith(it) }
            }.toList()
            val lines = listOfNotNull(
                "{Against us}: ${names(enemies)}".tr(hideIcons = true),
                if (withUs.isEmpty()) null else "{On our side}: ${names(withUs)}".tr(hideIcons = true))
            return MomentContent((if (moment.number == 1) "War" else "Declaration of war").tr(), "[${enemies.size}] enemies".tr(),
                image("OtherIcons/Pillage"), lines, button = button, sound = UncivSound.MomentWar)
        }

        fun of(moment: Moment, civ: Civilization, worldScreen: WorldScreen, closeAll: () -> Unit): MomentContent {
            val ruleset = civ.gameInfo.ruleset
            val name = moment.subject
            val title = name.tr(hideIcons = true)
            // On the 3D map the camera is there already
            val show = moment.location?.takeIf { worldScreen.mapHolder.map3d == null }?.let { location ->
                "Show" to {
                    closeAll()
                    worldScreen.mapHolder.panTo(location, immediately = false)
                    Unit
                }
            }

            return when (moment.kind) {
                MomentKind.Victory, MomentKind.Defeat -> {
                    val victory = ruleset.victories[civ.gameInfo.victoryData?.victoryType]
                    val isWon = moment.kind == MomentKind.Victory
                    MomentContent(
                        if (isWon) "[${victory?.name ?: ""}] Victory".tr() else "The end".tr(),
                        (if (isWon) "Victory!" else "Defeat").tr(),
                        ImageGetter.getNationPortrait(civ.nation, bannerArtSize),
                        listOfNotNull((if (isWon) victory?.victoryString else victory?.defeatString)?.tr()),
                        bannerColor = if (isWon) eraColor(civ) else Color.DARK_GRAY.cpy(),
                        sound = if (isWon) UncivSound.MomentVictory else UncivSound.MomentDefeat)
                }
                MomentKind.WarDeclared -> if (moment.others.isNotEmpty()) worldWar(moment, civ, show) else {
                    val enemy = civ.gameInfo.getCivilization(name)
                    MomentContent("Declaration of war".tr(), enemy.getLeaderDisplayName().tr(hideIcons = true),
                        LeaderFigure(enemy.nation, leaderSize).apply { mood = LeaderMood.Angry },
                        listOf(toastText(moment, civ).tr()), quote = enemy.nation.declaringWar.tr(), sound = UncivSound.MomentWar,
                        music = enemy.civName to listOf(MusicMood.War), voice = "${enemy.civName}.declaringWar")
                }
                MomentKind.CityLost -> MomentContent((if (moment.number == 1) "Capital lost" else "City lost").tr(), title,
                    image("OtherIcons/Pillage"), listOf(toastText(moment, civ).tr()), button = show, sound = UncivSound.MomentWar)
                MomentKind.CivilianLost -> MomentContent((if (moment.number == 1) "[$name] destroyed" else "[$name] captured").tr(), title,
                    ImageGetter.getConstructionPortrait(name, artSize), listOf(toastText(moment, civ).tr()), button = show, sound = UncivSound.MomentWonderLost)
                MomentKind.CityRazed -> MomentContent("City razed".tr(), title,
                    image("OtherIcons/Fire"), listOf(toastText(moment, civ).tr()), button = show, sound = UncivSound.Notification1)
                MomentKind.CityLiberated -> MomentContent("City liberated".tr(), title,
                    image("OtherIcons/Cities"), listOf(toastText(moment, civ).tr()), button = show, sound = UncivSound.MomentCityCaptured)
                MomentKind.CityCaptured -> MomentContent("City captured".tr(), title,
                    image("OtherIcons/Cities"), listOf(toastText(moment, civ).tr()), button = show, sound = UncivSound.MomentCityCaptured)
                MomentKind.WonderBuilt -> {
                    val wonder = ruleset.buildings[name]
                    MomentContent("Wonder completed in [${moment.place}]".tr(hideIcons = true), title,
                        wonderEmblem(name, bannerArtSize),
                        listOfNotNull(wonder?.getShortDescription()?.tr()), quote = wonder?.quote.orEmpty().tr(), button = show,
                        sound = UncivSound.MomentWonder, music = name to listOf(MusicMood.Wonder),
                        bannerColor = eraColor(civ), picture = wonderPicture(name))
                }
                MomentKind.CityFounded -> MomentContent("City founded".tr(), title, ImageGetter.getNationPortrait(civ.nation, artSize),
                    count = if (moment.number > 1) moment.number to "cities".tr() else null, sound = UncivSound.MomentCityFounded)
                MomentKind.NaturalWonderFound -> {
                    val terrain = ruleset.terrains[name]
                    MomentContent("Natural wonder discovered".tr(), title, LandmarkMedal.of(name, artSize + 24f) ?: emblem("OtherIcons/Terrains"),
                        listOfNotNull(terrain?.let { Stats().apply { add(it) }.toString() }?.takeIf { it.isNotBlank() }) +
                            terrain?.uniqueObjects.orEmpty().filterNot { it.isHiddenToUsers() }.take(3).map { it.getDisplayText().tr() },
                        button = show, sound = UncivSound.Chimes)
                }
                MomentKind.GreatPersonBorn -> {
                    val unit = ruleset.units[name]
                    MomentContent("A [$name] has been born!".tr(hideIcons = true), moment.place.ifEmpty { name }.tr(hideIcons = true),
                        ImageGetter.getConstructionPortrait(name, artSize),
                        unit?.uniqueObjects.orEmpty().filterNot { it.isHiddenToUsers() || it.type == UniqueType.GreatPerson || it.type == UniqueType.GPPointPool || it.type == UniqueType.Unbuildable }
                            .take(3).map { asItWillBe(it, civ).tr() },
                        button = show, sound = UncivSound.Choir)
                }
                MomentKind.TechResearched -> technology(moment, civ, worldScreen, closeAll)
                MomentKind.EraEntered -> MomentContent("New era".tr(), title,
                    image(if (ImageGetter.imageExists("EraIcons/$name")) "EraIcons/$name" else "EraIcons/Era", eraEmblemSize, null),
                    listOf("Our civilization enters a new age.".tr()),
                    ruleset.policyBranches.values.filter { it.era == name }.map { icon("PolicyBranchIcons/" + it.name) to it.name.tr(hideIcons = true) },
                    sound = UncivSound.MomentEra, bannerColor = eraColor(civ, name))
                MomentKind.GoldenAgeBegun -> MomentContent("The people rejoice".tr(), "Golden Age".tr(), ImageGetter.getNationPortrait(civ.nation, bannerArtSize),
                    listOf((if (name == GoldenAgeManager.EARNED) GoldenAgeManager.EARNED_TEXT else GoldenAgeManager.BROUGHT_TEXT).tr()),
                    count = moment.number to "turns".tr() + " " + Fonts.turn, sound = UncivSound.MomentGoldenAge,
                    music = civ.civName to listOf(MusicMood.Golden), bannerColor = Color(1f, 0.72f, 0.2f, 1f))
                MomentKind.GoldenAgeEnded -> MomentContent("The celebrations fade".tr(), "Our Golden Age has ended".tr(),
                    ImageGetter.getNationPortrait(civ.nation, artSize).apply { color.a = 0.6f }, sound = UncivSound.MomentGoldenAgeEnd)
                MomentKind.PolicyBranchCompleted -> {
                    val bonus = ruleset.policies[name + Policy.branchCompleteSuffix]
                    MomentContent("Policy branch completed".tr(), title, image("PolicyBranchIcons/$name"),
                        bonus?.uniqueObjects.orEmpty().filterNot { it.isHiddenToUsers() }.map { it.getDisplayText().tr() },
                        sound = UncivSound.Policy)
                }
                MomentKind.PantheonFounded, MomentKind.ReligionFounded, MomentKind.ReligionEnhanced -> {
                    val religion = civ.religionManager.religion
                    val kicker = when (moment.kind) {
                        MomentKind.PantheonFounded -> "Pantheon founded".tr()
                        MomentKind.ReligionFounded -> "Religion founded".tr()
                        else -> "Religion enhanced".tr()
                    }
                    val beliefs = religion?.getAllBeliefsOrdered().orEmpty().toList()
                    val religionName = if (moment.kind == MomentKind.PantheonFounded) beliefs.firstOrNull()?.name ?: name
                        else religion?.getReligionDisplayName() ?: name
                    MomentContent(kicker, religionName.tr(hideIcons = true),
                        if (religion == null) image("StatIcons/Faith", color = null) else ImageGetter.getReligionPortrait(religion.getIconName(), artSize),
                        // The latest are at the end
                        beliefs.takeLast(2).map { belief -> belief.uniqueObjects.filterNot { it.isHiddenToUsers() }.joinToString("; ") { it.getDisplayText().tr() } },
                        sound = UncivSound.Choir)
                }
                MomentKind.WonderLost -> MomentContent("Wonder lost".tr(), title, wonderEmblem(name, artSize),
                    listOf(toastText(moment, civ).tr(), "Our unfinished work has been turned into gold.".tr()), sound = UncivSound.MomentWonderLost)
            }
        }

        private fun icon(path: String): Actor =
            ImageGetter.getImage(if (ImageGetter.imageExists(path)) path else "OtherIcons/Star").apply {
                setSize(iconSize, iconSize)
                color = ink().cpy()
            }

        private fun technology(moment: Moment, civ: Civilization, worldScreen: WorldScreen, closeAll: () -> Unit): MomentContent {
            val name = moment.subject
            val unlocks = TechUnlocks(civ)[name]
            val shown = if (unlocks.size > maxIcons) unlocks.take(maxIcons - 1) else unlocks
            val icons = shown.map { it.createIcon(iconSize) to it.name.tr(hideIcons = true) }.toMutableList()
            if (shown.size < unlocks.size) icons += icon("OtherIcons/Star") to "[${unlocks.size - shown.size}] more".tr()
            val next = civ.tech.currentTechnologyName()
            val canChoose = next == null && civ.gameInfo.ruleset.technologies.keys.any { civ.tech.canBeResearched(it) }
            return MomentContent("Technology researched".tr(), name.tr(hideIcons = true), ImageGetter.getTechIconPortrait(name, artSize),
                if (next == null) emptyList() else listOf("Next: [$next]".tr(hideIcons = true) + ", " + civ.tech.turnsToTech(next) + Fonts.turn),
                icons, civ.gameInfo.ruleset.technologies[name]?.quote.orEmpty().tr(),
                button = if (!canChoose) null else "Choose research" to {
                    closeAll()
                    worldScreen.game.pushScreen { TechTreeScreen.create(civ) }
                },
                sound = UncivSound.Chimes, music = name to listOf(MusicMood.Researched))
        }
    }
}
