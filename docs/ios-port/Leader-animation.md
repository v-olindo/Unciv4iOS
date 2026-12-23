# Living leader portraits

The paintings of `tools/portraits` blink, breathe, move their head and eyes a little, and change expression with the state of diplomacy.
Screenshots: `screenshots/portraits/`. Where the paintings come from: `Diplomacy.md`, "Art slots".

## Technique, and why

The painting stays one 640 x 640 picture. The game lays a net of 128 x 128 cells over it and moves the crossings of the net
(a mesh warp); where warping is not enough, because something new comes into view (a closed lid, a different mouth), a small piece of
another painting of the same sitter is laid on top while the net morphs from one to the other.

- **Motion fields.** `tools/portraits/anim.py` knows the sitter in 3D. For each kind of motion it works out how far every point of the
  picture moves: the head turning on the neck (`yaw`, `pitch`, `roll`, 2 degrees each), the chest rising (`breath`), the lids closing
  (`blink`) and each mood (`pleased`, `angry`, `defeated`). The game adds the fields up, each times its weight of the moment.
- **Pieces.** For each mood the face is rendered again with that expression, and the eyes once more shut and glancing aside.
  The pieces are painted as part of the whole picture (the painter repeats every stroke outside the changed part exactly), cut out,
  and stored together in one sheet. A piece is drawn on the same net, so a half-way mood is a true morph: both paintings are bent to
  the same half-way shape and cross-faded.

Considered and dropped: whole frames (34 leaders x 12 frames x 100 KB is 40 MB); parts cut loose and moved as sprites (eyes and mouth
do not move as rigid parts, and every part would need painting behind it); warp only (a lid cannot close over an eye by stretching
skin without smearing, and shading does not change with the expression).

## Files, per leader, in `ExtraImages/LeaderAnim/`

`<leader>.jpg`: the sheet of pieces, each at the scale of the painting with 6 pixels of margin.
`<leader>.anim`: big-endian binary:

```
"ULA1"
u16 size (640)   u8 nodes (128)   u8 coarse (32)   u16 sheet width   u16 sheet height
u8 number of fields, then for each:
    text name                       (u8 length, ASCII)
    u8 wide                         1: on the coarse net, all (coarse+1)^2 crossings. 0: on the fine net, a rectangle of crossings
    u8 x0, y0, columns, rows        the rectangle, in crossings
    f32 scale                       pixels of the painting per unit
    i8 [rows][columns][2]           (dx, dy) per crossing, y downwards; times scale
u8 number of pieces, then for each:
    text name                       "pleased", "angry", "defeated", "blink", "<mood>-blink", "glance-a", "glance-b"
    u8 x0, y0, columns, rows        the crossings it covers
    u16 sheet x, y                  where crossing (x0, y0) is in the sheet
    u8 number of fields, text each  the fields that lead from the painting to this piece
```

A crossing (i, j) rests at pixel (i, j) * size / nodes of the painting, from the top left. Wide fields are spread over the fine net
by linear interpolation when loaded.

## Drawing

With weights w for the fields, a crossing that rests at p is drawn at `p + sum(w[f] * field[f](p))`. The painting is sampled at p.
A piece is drawn on the same crossings, sampled in the sheet at `sheet xy + (p - p0) + sum(field[f](p) for its fields)`, with the
weight of its mood (or of the blink) as opacity, fading out over three crossings at its edge.
`anim.py preview` does the same arithmetic in Python, to check the game against.

In the game the crossings on the border of the painting stay where they are, and the next three take part in a quarter, a half and
three quarters of the motion, so that the painting always fills its frame. Larger pieces are drawn first, so that closed lids lie on
the face they belong to. That is one draw call for the painting and one for each piece that shows (at most three), with 129 x 129
corners computed and sent again for each frame of the animation; see `LeaderAnimMesh`, and `LivingPortrait` for who asks for frames.

## Behaviour

| | |
| --- | --- |
| Blink | every 2.5 to 6.5 s, 0.09 s down, 0.05 s shut, 0.17 s up; now and then twice |
| Breath | a slow sine, 4.4 s, 1.8 pixels at the shoulders |
| Head | yaw, pitch and roll wander within about 1.5 degrees, each with its own period of 7 to 13 s |
| Glance | every 6 to 14 s the eyes go aside for about a second; only when calm, and never across a blink |
| Mood | from the state of diplomacy, 0.6 s from one to the next |

Moods: at war with the player, or having denounced or been denounced: angry. Declared friends, allies: pleased. Defeated: defeated,
with the head lowered. Otherwise calm. That is `LeaderMoods.of`, and what the diplomacy screen shows; there the figure stays while
the same leader is on, so that a declaration of war changes the face before the player's eyes. A popup shows the mood of what is said,
from its first frame: angry for a declaration of war, a denunciation, troops at the border, stolen land, a broken promise and
anything said in the hostile wording; pleased for an offer of friendship and thanks for a trade; defeated for last words; and the
mood of the relation for everything else.
The last words are the only place the defeated face is seen in play (a destroyed civilization leaves the diplomacy list), so the defeat of a
major civilization is a popup again rather than a toast (`RoutineAlerts`, audit item 1); city-states still go with a toast.
At rest every leader looks at the player; the looks aside are part of the idle movement.

The game normally draws only when something changes. An animated portrait asks for frames itself: 15 a second while idle, 30 during a
blink, a change of mood or while the eyes move aside and back, and none at all once it has left the screen. The frame in which a
blink begins comes on time, not up to a fifteenth of a second late. With continuous rendering it asks for nothing, and moves at the
same 15 or 30 steps a second. Options > Display > "Animated leader portraits" turns it off;
then the paintings are still, as before.

A leader without these files (mods, or a mod's own `LeaderIcons` art) is shown still, exactly as before.

For screenshots: started with `-Dunciv.leaderAnimPose=<file>`, the desktop game shows every living portrait frozen with the weights in
that file (`blink=0.5`, `yaw=3,breath=1`, `mood=angry`; read again whenever it changes, moving as usual while there is no such file).
For films, the file says `live=pleased` (or `calm`, `angry`, `defeated`) instead: nothing stands still, every living portrait takes
that mood at its own pace, and `<file>.events` lists when each blink and look aside began and ended. The GIFs in
`docs/ios-port/screenshots/portraits/gif/` were filmed that way from the diplomacy screen in the simulator. The four pilots (Washington,
Napoleon, Wu Zetian, Montezuma) are whole: the painting's own 400 pixels, 15 frames a second, seven seconds of idle movement chosen to hold a
blink and a look aside, then calm, pleased, calm, angry, calm, defeated. The others are short: 300 pixels, 10 frames a second, ten seconds,
an idle stretch with a blink, then pleased, angry and defeated with the ways back to calm cut short; each under 700 KB.
They show the game's own timing; their few colours and their dither are the GIF's, not the game's.

## What it costs

Measured on the final files of all 35 sitters (34 leaders and the envoy).

| | Before | After | |
| --- | --- | --- | --- |
| Download, these portraits | 5.52 MB (paintings 3.07, small faces 2.45) | 5.91 MB (paintings 3.04, small faces 0.69, moving parts 2.19) | +0.40 MB, 7 %. The moving parts are 50 to 75 KB a leader, 63 KB on average (sheet of pieces and motion file). The small round faces went from 70 KB to 20 KB each through `pngquant`, with no difference to see |
| Graphics memory, worst case | about 14 MB | about 17 MB | A sheet is 1.1 to 1.7 MB with its smaller copies (1.4 on average; the largest is 681 x 461 pixels); at most two are loaded (the diplomacy screen and a popup over it), and only while a figure that uses them is on screen. Usually +1.4 MB |
| Vertices | 4 a painting | 16,641, and up to 4,400 more while a mood or a blink shows | 333 KB sent anew for each of the 15 or 30 steps a second; 1 to 3 draw calls |
| Processor | none | 0.07 ms a step on the desktop | not measured on a phone |

"Modest" was taken to mean: under a tenth more to download (the whole game's assets are 85 MB), and no more graphics memory than one more painting.

Only a device can tell: whether the shader compiles under MetalANGLE (it is ten lines of GLSL ES 1.0, and the game falls back to still
paintings and logs once if it does not), how evenly the frames come from the timer on iOS, and what 15 frames a second of the diplomacy
screen cost in battery.
