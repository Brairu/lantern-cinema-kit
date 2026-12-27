---
name: godot-cinema-director
description: Camera direction and editing for scenes recorded in Godot 4, such as short films, cutscenes and animated series of any genre. Use when creating, planning or fixing a scene, cutscene, shot, framing, lens, fov, angle, cut, filmed dialogue, zoom, dolly zoom, camera shake, handheld camera, fisheye, rack focus, scene lighting, contrast on a face, pacing or shot list, in vertical or wide video. Also use when the camera crops a head, goes into a wall, shakes too much, jerks, swaps the characters' sides, or a cut looks like a mistake. Computes a ready camera from words like "close-up, a little to the side", and checks the whole scene before you record it. Not for body animation alone (jumping, sitting, running) with no mention of camera, shot or cut.
---

# Camera direction in Godot

A vague word becomes a number: "a close-up of June, a little to the side" is `frame("CU", azimuth 40)`, and the math returns position, target and fov. Taste stays with you and the person you work for. The math makes sure the taste doesn't reach the screen crooked.

Paths below are relative to this skill's folder. The scripts use only Python's standard library (the PNG shot sheet and `face_contrast.py` need Pillow; the SVG sheet needs nothing). `GODOT` stands for the Godot 4 executable.

| You need to | Go to |
|---|---|
| Choose a shot, angle, move, cut, light, pace, or what fits a genre | `references/grammar.md` |
| The `scene.json` format, every formula and limit, measuring your characters | `references/math.md` |
| Three people at a table, two very different heights, a tiny room, a walk, a back to the camera | `references/hard-cases.md` |
| Run the camera in Godot, sound, focus, fisheye, recording | `references/godot.md` |
| Where each rule comes from | `references/sources.md` |

## The path of a scene

1. **Read the scene in the script** and write one line: what the viewer should feel, and at which second that changes. Without it any camera will do, and none will be good.
2. **Take the measurements of the set:** where each person stands and which way they face, boxes for furniture and walls, where the light comes from at each stop, lines and sounds with start and end, the peaks of the music.
3. **Write `scene.json`**, starting from `scripts/example_scene.json`. Each shot has a start, an end, a subject, a size and a camera. Bring each person's `marks` along: without them, on a stylized model, the face can land well out of place in a close-up.
4. **Check it and draw it**, without opening Godot:
   ```
   python scripts/check_scene.py scene.json
   python scripts/shot_sheet.py scene.json sheet.png
   ```
   Open the sheet and look. Right numbers with an ugly picture is a wrong scene. The checker says when furniture covers someone, but not when an edge only touches a shoulder: that, you see on the sheet.

   **If someone walks, sits or turns their head, measure before you trust the check.** `scene.json` only knows a person standing straight, and the checker will report faults that aren't there. See "Measuring the real bodies" in `references/godot.md`.
5. **Fix every FAIL.** If breaking the rule is the point, declare `intent` and `why` in the shot: it becomes ON PURPOSE and stays on record. A WARN is a limit of taste: look and decide.
6. **Take it to Godot and make stills before you record.** The first and last frame of each shot, and both sides of each cut, side by side.
7. **Look at the stills**, not only at the numbers. Only then, the video.
8. **Show the stills to the person you work for** before a long render, at the size the audience will see: on a phone, if it's a vertical video.

## Math that can't be wrong

- **`Camera3D.fov` is the VERTICAL opening** (`keep_aspect = KEEP_HEIGHT`, the default). Film tables usually give the horizontal one. Don't type a fov from memory: `python scripts/camera_math.py lens mm=50 asp=9:16`.

  | Lens | fov at 9:16 | fov at 16:9 |
  |---|---|---|
  | 24 mm | 73.7 | 45.7 |
  | 35 mm | 54.4 | 32.3 |
  | 50 mm | 39.6 | 22.9 |
  | 85 mm | 23.9 | 13.6 |
  | 135 mm | 15.2 | 8.6 |

- **Don't use `CameraAttributesPhysical`.** It takes over fov and `keep_aspect` (50 mm becomes 27 degrees at any aspect), which ruins the framing and the dolly zoom.
- **Camera blur doesn't exist in the Compatibility renderer.** `dof_blur_*` and `frustum_focus_distance` change nothing in the picture; you only get a console warning. Rack focus is done with `godot/focus.gdshader`. To separate a person from the background, try light and fog first.
- **The camera is a function of time.** No Tween, no `delta`, no AnimationPlayer. One `Camera3D` only: a cut is the camera being somewhere else on the next frame.
- **A cut lands on a whole frame:** `round(t * fps) / fps`.
- **The camera is the ear.** With 3D sound, every cut changes volume and side (7 to 12 dB in one test). With a still `AudioListener3D` in the scene, it changes by zero. Let the camera be the listener only when the jump is the effect.

## The shots

`frame` finds the distance at which the bottom edge falls on the cut and the face falls at the right height. If the hair is tall, the eyes go down until it fits, except in a close-up.

| Shot | Cuts at | Suggested lens (9:16) | Good for |
|---|---|---|---|
| WS wide | whole body, half the frame | 28 mm | place, loneliness, threatening space |
| FS full | feet | 35 mm | posture, walking |
| CS cowboy | mid thigh | 50 mm | arm action, an object in the hand |
| MS medium | waist | 65 mm | conversation |
| MCU medium close-up | chest | 85 mm | a conversation tightening |
| CU close-up | below the shoulder | 100 mm | reaction |
| BCU big close-up | chin to forehead | 135 mm | fear, discovery |
| ECU extreme close-up | eyes | 200 mm | a clue, for an instant |

`azimuth`: 0 from the front, 90 profile, 180 from behind, counted from where the person faces at the start of the shot; positive is their left side. A good conversation sits between 25 and 50. If they turn their head mid shot, the camera doesn't go along.

- **Two people, head to foot** ("we see where they are"): `"subject": null, "camera": {"two": {"people": ["june", "theo"], "side": 1, "azimuth": 45}}`. `side` is 1 for the right hand of someone walking from the first to the second, -1 for the left: keep it for the whole conversation. `azimuth` 0 sees both in profile; going positive brings the first one nearer. In a vertical frame, 40 to 60 shows them much bigger than 0. Is there furniture in the way? Change `azimuth` first, then `side` for all the shots. `two` doesn't know the set: if the place matters, use a wider lens (24 to 28), raise `room` to 0.15, or move the camera by hand, and look at the sheet.
- **Push in, a little:** `"to": {"closer": 1.1}` moves the camera until the person is 10% bigger, with the same lens. From one named size to the next is usually a big move: over 2.5 seconds, 1.05 to 1.15 is felt and not seen.
- **`x` is a place on the screen**, 0 left and 1 right. Leave it out and the looking room comes by itself. With a positive `azimuth` the person looks to the left of the screen, so they sit to the right of the middle (0.6); with a negative one, 0.4.
- **Small, alone, with emptiness:** `"shot": "WS"`, with `x` on the side they're looking *to* (0.25 to 0.3 for someone looking left) and `"intent": ["reversed_lead"]`. The empty side is then behind them.
- **Snap zoom:** `"move": [14.4, 14.65], "to": {"zoom": {"shot": "BCU"}}, "intent": ["shock"]`. `zoom` closes the lens without moving the camera; `move` says when it happens, and the shot holds for the rest.
- **Someone walks in:** the shot's `subject` is whoever is already there. If the frame starts empty, use `free_frame`, with the reason.
- **A character with a big head for the body** fills more of the frame at the same cut. Ask for a wider shot: MS where you'd use MCU, MCU where you'd use CU.

A lens wider than the suggested one gets close and distorts the face. That's a fault in a conversation and a tool in a panic (`intent: ["distort"]`).

## House style (yours to change)

Starting points, from animated shorts. Ask the person what they prefer, keep their answers in their own project notes, and change the limits in `L`, at the top of `scripts/check_scene.py`.

- **A still camera is the default.** Every move has a reason inside the scene.
- **Shake** for a run, a crash, or a threat arriving, even off screen. `thump` is the short knock of something heavy landing.
- **Snap zoom** for a shock or a joke. **Fisheye** for a dream, a peephole, whatever is watching. **Different lenses** as the feeling changes.
- **Each episode continues the last.** The first frame of a scene answers the last one before it: note what was left on screen, and on which side.
- **Picture and music peak together,** at the strongest moment of the scene. The sound peak lands at most 45 ms before the cut or camera hit, or 125 ms after it.
- **Dialogue:** the reply comes almost at once, with the small delay of someone thinking. Aim for 0.2 to 0.4 s between the end of one voice and the start of the other. A silence the scene asks for carries `"pause": "the reason"` on the line.
- **Show the set.** A wide shot shows a lived-in place. Don't hide it behind close-ups all the time.

## When to break a rule

Strong scenes live on broken rules, one at a time and at the right moment. Crossing the 180 line, taking away the looking room, tilting the camera and holding too long work because the rest of the scene was clean. If three shots in a row have an `intent`, nobody notices any of them.

## Done when

- [ ] `check_scene.py` shows no FAIL, and every ON PURPOSE has a reason that makes sense
- [ ] with `two` or `closer` in the file: baked first (`check_scene.py scene.json --bake scene_godot.json`), because Godot reads plain cameras
- [ ] the shot sheet has been looked at, and the Godot stills match its framing
- [ ] every cut has been seen side by side, with the light on the same side in both frames
- [ ] the faces read on a phone
- [ ] if people sit, walk or turn: the measured `samples` pass the same checker
- [ ] if there's a video: watched once without sound (is it clear?) and once only listening (does the sound jump at a cut?)

Changed a limit or the math? Run `python scripts/tests.py`.
