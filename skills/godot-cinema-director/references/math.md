# Math and scene format

Tags: **[math]** comes from geometry; **[standard]** has a public document; **[craft]** is a known rule of film; **[taste]** is a house number, free to change. Every limit lives in `L`, at the top of `scripts/check_scene.py`.

Contents: 1. One shot · Your own characters · 2. Two shots in a row · 3. Time · 4. The scene file · 5. What this math can't see

## 1. One shot

| Test | Input | Math | Passes if | Kind |
|---|---|---|---|---|
| Lens | mm, aspect | `fov = 2·atan(h / 2mm)`, with `h = 36` at 9:16 and `h = 36/aspect` in wide | — | math |
| Height in view | fov, distance | `H = 2·d·tan(fov/2)` | — | math |
| Really that shot | bottom edge, body | height of the body where the edge cuts, as a fraction of stature | within 0.06 of the shot asked for; a WS only can't be tighter than −0.37 | taste |
| Eyes in frame | eyes, camera | projection: `x = 0.5 + X / (2·Z·tan(fov/2)·aspect)` | between 0 and 1, in every frame of the shot | math |
| Camera outside the head | distance to the eyes | smallest in the shot | 0.25 m or more | math |
| Clear of the buttons | x, y of the eyes | free zone of Shorts, Reels and TikTok | x 0.06 to 0.89; y 0.11 to 0.83 | taste, on third-party measurements |
| Air above the head | top of the hair | y of the top | 2 to 18% | taste |
| Whole head | middle of the head ± `half_head` | x of both sides | 0 to 1 | taste |
| Who else shows | the other bodies | x of both sides of the body | whole in frame, or out of it | taste |
| Looking room | middle of the head, heading | share of the frame in front of the face | 50%, with 3 to spare because people breathe | craft |
| Edge away from joints | cut, joints | distance to chin, elbow, wrist, knee, ankle | 0.03 of stature or more; with measured `joints`, the real ones count | craft, number of taste |
| Undistorted face | distance d | `(d + 0.12) / d` | up to 1.15 | taste |
| Nothing in the way | camera, eyes, boxes, other people | does the segment go through the box? | never | math |
| Furniture over someone | camera, each body in the picture (eyes, chest, waist, knee), boxes | does the segment go through the box? | never; `hidden` allows it | taste |
| Camera outside the wall | near, fov | clearance ≥ `near·√(1 + tan²(fov/2)·(1 + aspect²))` | yes | math |
| Tilt | roll | degrees | 4 to 25, with a reason | taste |

**In a narrow vertical frame**, the horizontal rule of thirds crops the back of the head. Use 2/5 (fifths), and only up to the medium close-up. In a close-up the head takes almost the whole width, and `look_x` shrinks the offset until it fits.

### Your own characters

Without `marks`, the math uses average adult proportions. Stylized models are rarely average: on one low-poly set the face landed up to 20% of the frame height out of place in a close-up. Measure each character once and paste the line into `scene.json`:

```json
"june": {"height": 1.72, "marks": {"top": 1.032, "eyes": 0.952, "chin": 0.883, "forward": 0.044, "half_head": 0.057, "elbow": 0.657, "wrist": 0.530, "knee": 0.298, "ankle": 0.061}},
"rose": {"height": 1.52, "marks": {"top": 1.073, "eyes": 0.933, "chin": 0.849, "forward": 0.092, "half_head": 0.084, "elbow": 0.630, "wrist": 0.510, "knee": 0.267, "ankle": 0.061}}
```

| Mark | How to measure, standing still, in Godot or Blender | Average adult |
|---|---|---|
| `height` | meters from sole to the top of the skull; pick one number and use it for everything | — |
| `top` | height of the highest point, hair or hat included ÷ `height` | 1.000 |
| `eyes`, `chin` | their height ÷ `height` | 0.936, 0.870 |
| `forward` | horizontal distance from the ankle to the middle of the head, along the facing direction ÷ `height`. The eyes sit 0.05 further | 0 |
| `half_head` | half the width of the head with hair ÷ `height` | 0.060 |
| `elbow`, `wrist`, `knee`, `ankle` | height of each joint ÷ `height` | 0.630, 0.485, 0.285, 0.039 |

- **`top` changes with the hairstyle or the hat.** Barefoot instead of shoes lowers every height by the sole.
- **Tall hair:** with a measured `top`, from the medium close-up out the eyes go down in the frame only until the hair fits, at most to just past the middle. If even that isn't enough (camera very high, lens very wide), the math stops and says so. In a close-up the hair is cropped, as in film.
- **Creatures** with a low, animal head don't fit these shots, which cut the body of someone standing. Give their camera as `pos` and `target`.

## 2. Two shots in a row

| Test | Math | Passes if | Kind |
|---|---|---|---|
| 180 degrees | sign of the camera's angle to the line A–B, seen from above | same sign, or one of the two less than 10 degrees from the line (neutral camera) | craft |
| One looks, the other answers | heading of the look projected on the screen's horizontal | opposite signs | craft |
| 30 degrees | angle between the cameras seen from the subject, and size ratio | 30 degrees or more, **or** a size 1.4 times different | craft; the 1.4 is taste |
| The eye doesn't hunt | screen distance between the face that leaves and the one that enters | up to 0.35 of the height | taste |
| Volume at the cut | `20·log10(d1/d2)` from the sound to the camera | up to 6 dB | taste |
| Side of the sound | sign of the sound's position on the camera's horizontal | doesn't flip | math |

## 3. Time

| Test | Math | Passes if | Kind |
|---|---|---|---|
| Whole frame | `t·fps` | integer | math |
| No jerk | largest change of speed between two frames ÷ peak speed | up to 0.35 | taste |
| Pan | degrees per second | up to `horizontal fov ÷ (168/fps)` | craft (7 s per picture at 24 fps) |
| Hold | length of the shot | 1.8 times the median of the other shots | taste |
| Peak and picture | moment of the sound minus moment of the picture | −45 to +125 ms | standard |
| Flickering light | flashes in any 1 s | up to 3 | standard |
| J-cut and L-cut | how long the voice comes early or stays late | up to 1.5 s and 2.5 s | taste |
| Reply | start of a line minus the end of the last one, by someone else | 0.1 to 0.5 s, or `pause` on the line | taste |
| Camera hit | length of the move in a shot with `shock` | 0.1 to 0.4 s | taste |

**Linear movement isn't forbidden.** A camera that enters moving and cuts moving has constant speed, and passes. What fails is a dry start or stop in the middle of a shot. Curves: `smooth` (peak 1.5 times the mean), `smoother` (1.875, no jerk at the ends), `proportional` (the face grows at the same rate from start to end: use it for every slow push in).

**Growth per second** (`growth`), by taste: up to 2% is barely noticed and tightens the chest; 5 to 15% is noticed; above 100% is a scare.

**Shake.** `shake = trauma²`. Trauma adds up with each hit, stops at 1 and falls in a straight line. The square is what gives the curve. The amplitude is a fraction of the screen, converted through the lens: `degrees = atan(2·fraction·tan(fov/2))`. Without that, the same shake is almost five times stronger on a 135 mm lens than on a 28. No frequency above half the fps.

**Dolly zoom.** `tan(fov/2) · depth` stays constant. Depth is along the camera axis, `(target − camera)·forward`, not the straight distance. The background, `a` meters behind, changes size by `z1·(z0 + a) / (z0·(z1 + a))`: below 0.7 or above 1.4 the effect is noticed (taste). Don't hold the fov with `clamp`, because the subject changes size without warning: shorten the path.

**Pace.** `pace(total, first, last)` returns lengths that speed up by a constant ratio and add up to the total. Twelve seconds from 3 to 0.8: 3.0 · 2.4 · 1.9 · 1.6 · 1.25 · 1.0 · 0.8.

## 4. The scene file

Meters, seconds, degrees. Y up. `faces: 0` is turned toward +Z and a positive angle turns to the person's left (+X).

```json
{"aspect": "9:16", "fps": 30, "near": 0.05, "floor": 0,
 "people": {"june": {"height": 1.72, "foot": [0,0,0], "faces": 90}, "theo": {"height": 1.78, "foot": [1.4,0,0], "faces": -90}},
 "axis": ["june", "theo"],
 "boxes": [{"name": "table", "min": [0,0,1], "max": [1,0.8,2]}],
 "listener": {"pos": [0,1.6,3], "target": [0,1.5,0]},
 "sounds": [{"name": "knocking", "pos": [2,2.6,0], "start": 4, "end": 7}],
 "dialogue": [{"who": "june", "start": 1.0, "end": 2.6}, {"who": "theo", "start": 4.0, "end": 5.1, "pause": "he swallows hard"}],
 "peaks": [6.0], "hits": [[6.0, 0.8]], "flickers": [3.0, 3.4],
 "shots": []}
```

`start` and `end` of a line are those of the voice, without the silence at the ends of the audio file. `listener: "camera"` turns on the tests of volume and side at the cut. `hits` is `[moment, strength 0 to 1]`, in time order.

Each shot:

| Field | What it is |
|---|---|
| `id`, `start`, `end` | name and moments; the end of one is the start of the next. Use text with only letters, numbers, `-` and `_`, never repeated, so it can name a file |
| `subject`, `shot` | who, and what size; with nobody, `subject: null` |
| `camera` | `{"frame": {"azimuth": 40, "elevation": 0, "lens": 85, "x": 0.4, "y": 0.32}}` or `{"pos": [], "target": [], "roll": 0, "fov": 24}` (`lens` works in place of `fov`). To tilt, `roll` goes beside `frame`; `lens` goes inside it |
| `camera` for two people | `{"two": {"people": ["june", "theo"], "side": 1, "azimuth": 45, "elevation": 0, "lens": 35, "room": 0.07}}`: both whole in the frame, as near as they fit. Angles up to 75 either way |
| `to`, `curve`, `shot_to` | where the camera ends, `constant`, `smooth`, `smoother` or `proportional`, and which shot it becomes. `to` also takes `{"zoom": {"shot": "BCU"}}`: the camera stays and only the lens changes. And `{"closer": 1.1}`: the lens stays and the camera moves until the person is 10% bigger, on the same spot of the screen |
| `move` | `[from, to]`, in seconds of the scene: the camera only moves between these two moments. People move for the whole shot |
| `lock_size: true` | dolly zoom: `to` only changes the position, the fov is computed |
| `people`, `people_to` | position and heading for this shot only, at the start and at the end. Turns take the short side |
| `axis` | another line from this shot on; the 180 test starts over |
| `intent`, `why` | a declared break |
| `samples` | camera and people measured in Godot, frame by frame; replaces `camera` and `to`. See `godot.md` |

`two` and `closer` are worked out in Python. **Before Godot, run `check_scene.py scene.json --bake scene_godot.json`**: the same scene with those two turned into plain cameras. Keep editing the first file.

**Shots touch; lines don't have to.** The end of a shot is the start of the next, even when there's a gap between two lines. The gap belongs to whoever we want to see take it in, usually the one about to answer: cut at the end of the first line, not at the start of the second.

An unknown name in a shot, camera, curve or person stops the math and is named on screen. Your own notes start with `_`.

Intents: `cross_axis`, `jump_cut`, `reversed_lead`, `distort`, `dutch`, `shock`, `whip`, `hidden`, `hold`, `free_frame`, `sound_jump`. `shock` and `whip` release the jerk tests; `hold` turns on the length test.

## 5. What this math can't see

- In the file, a person is a stick figure, straight and standing. Seated, walking or with the head turned, the right position comes from Godot: `samples`. An outstretched arm, only in a still.
- **Seated**, count `foot` down from the eyes, by the `eyes` mark: it lands about 40 cm below the floor. Send along `floor` (how far the sole is above `foot`, as a fraction of height) and, if you have them, `joints` and `feet`. CS, FS and WS then end at the right floor.
- A box is straight and solid. An open door, a railing or a bed becomes several boxes.
- Obstacles are tested against the eyes of the subject in every frame, and against a few points of each body at the start and end. For a hand, an important object or an edge that only touches someone, look at the sheet and the still.
- Light, color, silhouette against the background, beauty: that's your eye.
