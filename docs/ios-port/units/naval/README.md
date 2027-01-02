# Ships and boats from Blender

Every ship, boat and transport of the game is to be modelled anew in Blender by `tools/models3d/studio`, from photographs, plans and museum models. Stage 1: [Trireme](Trireme.md), [Galley](Galley.md), [Work Boats](Work-Boats.md),
[Caravel](Caravel.md), [Frigate](Frigate.md). Each sheet says what was measured, on which pictures, by whom they are and under what licence, and what is not as it was.

| Five together | Before | Now |
|---|---|---|
| Lying, closest zoom of today (3.5) | ![](../../screenshots/units-naval/before-idle-3.5-fleet.gif) | ![](../../screenshots/units-naval/idle-3.5-fleet.gif) |
| Under way, 3.5 | ![](../../screenshots/units-naval/before-move-3.5-fleet.gif) | ![](../../screenshots/units-naval/move-3.5-fleet.gif) |
| Lying, usual zoom (1.2) | ![](../../screenshots/units-naval/before-idle-1.2-fleet.gif) | ![](../../screenshots/units-naval/idle-1.2-fleet.gif) |
| Under way, 1.2 | ![](../../screenshots/units-naval/before-move-1.2-fleet.gif) | ![](../../screenshots/units-naval/move-1.2-fleet.gif) |
| Broadside, 3.5 | ![](../../screenshots/units-naval/before-fight-3.5-broadside.gif) | ![](../../screenshots/units-naval/fight-3.5-broadside.gif) |
| Ramming, 3.5 | ![](../../screenshots/units-naval/before-fight-3.5-ram.gif) | ![](../../screenshots/units-naval/fight-3.5-ram.gif) |
| Caravel and galley, 3.5 | ![](../../screenshots/units-naval/before-fight-3.5-caravel.gif) | ![](../../screenshots/units-naval/fight-3.5-caravel.gif) |
| Broadside, 1.2 | ![](../../screenshots/units-naval/before-fight-1.2-broadside.gif) | ![](../../screenshots/units-naval/fight-1.2-broadside.gif) |
| Ramming, 1.2 | ![](../../screenshots/units-naval/before-fight-1.2-ram.gif) | ![](../../screenshots/units-naval/fight-1.2-ram.gif) |
| Caravel and galley, 1.2 | ![](../../screenshots/units-naval/before-fight-1.2-caravel.gif) | ![](../../screenshots/units-naval/fight-1.2-caravel.gif) |

Parts of the window at the true pixels of an iPhone 16 Pro, filmed in the game on the same map with the same nations. At zoom 7 each ship has its own films, on its sheet.

## How a ship is made

    cd tools/models3d/studio
    python shipyard.py trireme             # builds, bakes and writes the files of the game and blend/trireme.blend: two to four minutes
    python shipyard.py trireme check       # builds without pictures: seconds
    python shipcheck.py trireme "trireme far"   # hands, crossings, every frame of every clip
    python shiplook.py trireme out.jpg low bow,stern,90:3:25:0:0:5   # pictures
    python shipsheet.py trireme folder trireme  # every action from three sides, and every hand from near

`reference.py` fetches pictures, once, with their authors and licences; `measure.py` fits a camera to a photograph, so that lengths can be read off it. `shipwright.py` has hulls (`Lines`: stations read off a plan, between them a smooth surface), strakes with butts and caulking, spars, timbers,
ropes, and `Sail`: cloth sewn from bolts, with seams, hems and reef bands, blown by Blender's cloth simulation in the wind of that ship and once more in hardly any. `crew.py` dresses people and poses them by what they do: row, steer, haul, climb,
point, stand guard, sit, bend. `fittings.py` puts both together for a ship, and `galleys.py`, `sailing.py`, `boats.py` are the ships. `shipyard.py` bakes the tall meshes to one picture a ship and writes what the phone takes.

**Hands** are on what they hold because that is how they are placed: the oar comes first, and the rower sits where his hands meet its handle; his hands then follow the same two bones as the oar does, in the same shares. The rope comes along its
lead and is laid through the palms of those who haul it. The tiller ends in the fist of the helmsman.

**Oars** of one side hang on two bones, one at the handle and one at the blade, which only move about. Between them every point counts both by its distance, which is exactly the movement of a stiff pole around its thole, for 85 oars at once.

**Sails** are two meshes of the same cloth, blown and hanging, on one bone for each mast. The game blends them by the way she makes ([3D-architecture.md](../../3D-architecture.md), *Ships from Blender*).

## Checked

`shipcheck.py` looks at every frame of every clip, of the mesh for near and of the one for afar:

| | People | Hands on oar, rope, tiller, wheel, net, shroud or gun: worst distance | What goes through people, weapons and sails | From afar |
|---|---|---|---|---|
| Trireme | 75 | 0.05 m | nothing | passes, 0.09 m |
| Galley | 51 | 0.05 m | nothing | passes, 0.09 m |
| Work Boats | 6 | 0.06 m | nothing | passes, 0.12 m |
| Caravel | 8 | 0.01 m | nothing | passes, 0.03 m; ropes are left out |
| Frigate | 23 | 0.07 m | nothing | passes, 0.03 m; ropes are left out |

Distances are from the middle of the fist to the skin of what it holds. Limits: 0.08 m near, 0.35 m from afar, where a man has thirty to ninety triangles; people and things may touch in three triangles, sails in none. What is meant to touch
(seats, decks, the net against the chest) is listed in the script. A hand for which the ship has nothing to hold is a fault. Not looked at: the clip in which a ship goes down. In the game `ShipsTest` checks that she lies in the water, that both meshes lie in the same place and that shots leave the mouths of her guns.

Every action from ahead, from the side and from above, and every hand from near:
[trireme](../../screenshots/units-naval/trireme-actions.jpg), [hands](../../screenshots/units-naval/trireme-hands.jpg) ·
[galley](../../screenshots/units-naval/galley-actions.jpg), [hands](../../screenshots/units-naval/galley-hands.jpg) ·
[work boats](../../screenshots/units-naval/workboats-actions.jpg), [hands](../../screenshots/units-naval/workboats-hands.jpg) ·
[caravel](../../screenshots/units-naval/caravel-actions.jpg), [hands](../../screenshots/units-naval/caravel-hands.jpg) ·
[frigate](../../screenshots/units-naval/frigate-actions.jpg), [hands](../../screenshots/units-naval/frigate-hands.jpg).

COSTS

## What is weak

- **People are small and simple.** A man has some 300 triangles and 30 pixels of height at zoom 7. Closer than that one sees flat faces and mittens for hands.
- **A turn on the spot.** Ships turn as all units do, about their middle and at the corner of a tile. The wake follows the stern now, but a real ship of 47 m goes round in a wide arc.
- **The crew does not serve the guns,** neither on the frigate (they are below deck there) nor at the swivels of the caravel. Nobody reloads.
- **Masts and sails stay up in a fight** under oars, which no captain would have allowed.
- **Oars go at the speed of the map.** To cross a tile in less than a second the trireme rows 90 strokes a minute, twice what people can.
- **One Work Boats for all.** Canoe, sampan and dhow come with the transports.
- **Half the upper rowers are left out from afar** on the trireme. Every oar is there.

## Pictures that were out of reach

Refused by the network when asked: `collections.rmg.co.uk` and `www.rmg.co.uk` (ship models and plans of Greenwich), `www.rijksmuseum.nl` (ship models), `images2.metmuseum.org`, `archive.org` (Chapman, *Architectura Navalis*; Paris, *Souvenirs de marine*),
`www.loc.gov`, `www.si.edu` and `api.si.edu`, `www.flickr.com`, `www.history.navy.mil`, `ussconstitutionmuseum.org`, `dome.mit.edu` (Hart plans), `www.gutenberg.org`, `whalesite.org`, `naval-encyclopedia.com`, `warfarehistorynetwork.com`, `arxiv.org`.
Found in searches as the page that would have it, not asked: `www.ancientportsantiques.com`, `modelshipworld.com`, `www.cambridge.org`, `oaktrust.library.tamu.edu`, `www.themua.org`, `nauticalarch.org`, `www.britishmuseum.org`.
