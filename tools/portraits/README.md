# Leader portraits

Every leader is a sitter built by a script: a real head shape, hair strand by strand, clothes and regalia, lit like a studio portrait, rendered, then painted over with a brush filter.
No picture of anyone else's is used. Likeness comes from historical portraits, statues, coins and photos: `REFERENCES.md`.

```bash
git clone --depth 1 https://github.com/makehumancommunity/makehuman      # base head and its shape targets, CC0
python3 -m venv venv && venv/bin/pip install bpy pillow numpy scipy numba       # bpy 5.x is Blender without a window
export MAKEHUMAN=$PWD/makehuman
venv/bin/python build.py --draft --out renders Sejong                     # 600 px, about 40 s with four cores
venv/bin/python build.py --out renders                                   # everyone, 900 px, 1 to 2 min each. Add --shots bust,medal for the relief
venv/bin/python present.py renders                                       # paints them and writes the images of the game, about 4 min
```

Living portraits (the game moves them: `docs/ios-port/Leader-animation.md`) are made by `anim.py` instead of the last two commands:

```bash
venv/bin/python anim.py render --out renders "George Washington"         # the picture, its moods and blinks as pieces, and how it moves: 4 to 6 min each
venv/bin/python anim.py present --out renders                            # paints all of it: LeaderIcons, LeaderFaces and LeaderAnim, 2 min each
venv/bin/python anim.py preview "George Washington" strip.jpg "" blink=1 angry=1 defeated=1,pitch=1     # what the game will show, to look at
```

Likeness is measured, not only judged by eye (`likeness.py`, needs `pip install mediapipe` and its `face_landmarker.task`):

```bash
export FACE_LANDMARKER=face_landmarker.task
venv/bin/python likeness.py fit "Napoleon" david.jpg ingres.jpg          # bones from pictures of the person, into fits.json; a sitter uses them with fit="Napoleon"
venv/bin/python likeness.py check "Napoleon" david.jpg                   # how far our head is from a picture, in hundredths of the width between the eyes
```

| File | What |
| --- | --- |
| `head.py` | The base mesh and its targets: sex, age, ancestry, weight, and named shapes such as `nose-hump`. Finds eyes, mouth, chin. Opens the lids to a natural width (`lids`), and gives the head in any expression (`pose`) |
| `bust.py` | `Bust`: painted skin, lines of age, eyes, brows, beards; `grow`, `hairdo`, `lock`, `braid` for hair; `garment`, `strip`, `ring` to lay clothes and headgear on the body |
| `studio.py` | Blender: meshes, strands, materials, lights, camera, and `medal`, which presses the sitter into a low relief |
| `ornament.py` | Embroidery and inlay, drawn by code |
| `leaders.py` | The sitters, one function each |
| `scenes.py` | The backdrops, one function each |
| `brushwork.py` | The painter: repaints a picture stroke by stroke, large brushes first, small ones in the face |
| `anim.py` | `Rig`: puts a finished sitter into a mood, shuts or turns the eyes, renders those parts, measures the motion; writes the sheet of pieces and the `.anim` file |
| `likeness.py`, `fits.json` | A face detector compares our bare head with pictures of the person in the same pose and solves for MakeHuman's bone targets. `fits.json` holds the result per sitter |
| `present.py` | Palette, backdrop, round crops, and the relief of the medal |

Units are decimetres, the origin is between the eyes, +x is the sitter's left, +y up, +z forward. Directions on the head or body are `(turn, down)` in degrees: turn 0 is the front, down 0 is straight up.

## Faces

- **Pose and eyes.** The camera stands 15° to the side (`leaders.sitter`, `turn`), so the face is almost whole, and at rest the sitter looks at the viewer (`anim.meet_the_eye`, called by `build.py` and `anim.py`):
  a leader on the diplomacy screen meets the player's eyes. Looks aside belong to the idle animation. The standing expressions in `bust.MOODS` never lower the lids far enough to hide the eyes and never part the lips.
- **Light.** `studio.lights`: the key from the upper left of the picture, wide so that the shade begins softly, a weak warm fill and a warm rim. (A key on the far side, with the near cheek in shade, was tried: it lost half of every frontal face.)
  The window is mirrored in the eyes (`studio.eye_material`): that spark is what makes them look alive, and it is drawn by the eye's own material so that it has a size that survives 640 pixels.
- **Lids.** MakeHuman's lids cover half the eye. `Head` turns each lid about the axis of the eyeball until its edge is where `lids=(upper, lower)` says, in radii of the iris.
  Blinks and squints use the same turn, so they are true to the eyeball.
- **Skin.** Colour is painted per vertex (`Bust._paint`): brick-red blood in cheeks, ears and nose, a paler golden brow, a cooler jaw (more so on men, where a shaven beard shows), lips in more than one shade, and the planes a painter would darken. Light wanders under the skin (`studio.skin`), less where it is thin (lids, nostrils), or those would glow.
  `weather` is how worn the skin is and `wrinkles` how deep its lines: set them for the age in the picture, not the age at death. `matte` takes the shine off; a full, pale, smooth face (Napoleon, Elizabeth, Maria Theresa) looks like wax without it.
- **Likeness.** For people with portraits from life, hand-set `shape` holds only what a picture cannot measure (depth of the nose, how fleshy the face is, age); the proportions come from `likeness.py`.
  The detector draws the jaw along the bone, so it cannot be trusted with fat: those targets are kept out of the fit.
  A fit is a starting point, judged beside the pictures: `fit=("Name", .5)` takes it half way where the whole of it overshoots (see the table at the end of `REFERENCES.md`).
- **Moods.** `anim.MOODS` are added to the sitter's own expression, of which most stays: brows, lids and the corners of the mouth, small amounts, closed lips stay closed.
  Defeated is downcast eyes under lids that only follow them, not shut eyes: shut eyes under raised brows read as a wince. `anim.py render --only defeated` renders one mood again into the renders that are there.
- **Mouths.** MakeHuman's `mouth-compression` purses the lips and pushes the lower one out; much of it reads as sulking on a shaven face. Keep it under .2 there and hold the lower lip in with `mouth-lowerlip-volume` and `mouth-scale-depth` instead.
- **Brows and hairline.** A brow never lies on the lid: `Bust.brows` lifts a curve whose lower edge would come within 4 mm of the lashes, because an eye without a visible upper lid and socket looks pinched. Aim for 6 mm or more.
  Brow hairs are thin and scattered wider than the line they follow; hair thins out over a band at the hairline instead of starting at an edge.
