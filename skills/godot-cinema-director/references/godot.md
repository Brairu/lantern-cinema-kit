# Taking it to Godot

What is marked "measured" was checked in Godot 4.8, Compatibility renderer, 720 × 1280, 30 frames per second. Other versions may differ: `test_camera.gd` tells you.

Contents: Setup · One shot, no file · Measuring the real bodies · Stills · Following a moving person · Why not AnimationPlayer · Lens · Sound · Focus · Fisheye · Letterbox · Recording

## Setup

Copy `godot/camera_cinema.gd` and your `scene.json` into the project, then run `GODOT --headless --path PROJECT --import` once, so the class `CameraCinema` exists. Copy the shaders only if you use them.

```gdscript
var montage := CameraCinema.Montage.new(JSON.parse_string(FileAccess.get_file_as_string("res://scene.json")))
# every frame, with t taken from the frame number:
montage.update(t, camera, distance_to_threat)    # no threat? leave the last one out
```

If the scene uses `two` or `closer`, load the baked file: `python scripts/check_scene.py scene.json --bake scene_godot.json`.

Swapped scenes? `montage.scene = another` redoes the math. Changing a value inside the dictionary doesn't: assign it again.

**Check the installation** in an empty project with `camera_cinema.gd`, `test_camera.gd` at the root:

```
python scripts/tests.py
python scripts/tests.py --parity
GODOT --headless --path PROJECT --import
GODOT --headless --path PROJECT --script res://test_camera.gd -- FULL/PATH/parity.json
```

The last one proves that the GDScript and Godot itself give the same numbers as the Python. Put a time limit on every Godot call you run from a terminal, and give the first `--import` **at least 120 seconds**: it prepares the whole project, and on a slower computer that takes a while. On a laptop with an entry-level graphics card it took 52 seconds alone, and passed 60 with other work going on at the same time. Run one Godot at a time: with three open, one complained that it was "Unable to create shader cache directory", and the message went away when they ran one by one.

## One shot, no file

```gdscript
CameraCinema.apply(camera, CameraCinema.frame(june, "CU", {"azimuth": 40.0}))
```

The thump of something heavy goes in like the shake, in degrees: `CameraCinema.apply(camera, cam, CameraCinema.thump(t, moment, cam.fov))`.

## Measuring the real bodies

The file only knows a person standing straight. When someone sits, walks or turns their head, hand the real position to the camera and write down what it did:

```gdscript
montage.people_at = func(t: float) -> Dictionary:
	return {"june": {"foot": june_foot(t), "faces": june_heading(t)}}     # from your own rig

var samples := []
for i in range(first_frame, last_frame + 1):
	var t := i / 30.0
	pose_everyone(t)                                                       # your own function
	samples.append(CameraCinema.sample(t, montage.camera(t), {"june": {"height": 1.72, "foot": june_foot(t), "faces": june_heading(t)}}))
```

- `june_foot`: start from the real position of the eyes on the posed mesh and go down by the `eyes` mark times the height, and back by (`forward` + 0.05) times the height along the heading. That way a bent or seated body still puts the face in the right place.
- Height and `marks` still come from the file. For wide shots of seated people also send `floor`: how far the sole is above `foot`, as a fraction of height.
- Put each shot's rows in its `samples`, save as another JSON and run `check_scene.py` on it. Pass the camera **without** the shake.
- The camera only asks for the start and end of each shot (every frame in a dolly zoom), so breathing doesn't make it tremble.

A caution: when the camera starts from the same face you're measuring, the error is always near zero. That proves the camera obeys, not that the frame is good. Look at the still.

## Stills

Before recording, save the first and last frame of each shot (`get_viewport().get_texture().get_image().save_png(...)` after `await RenderingServer.frame_post_draw`; needs a window, not `--headless`). Then compare each still with the same shot on the sheet from `shot_sheet.py`, and put the two sides of each cut next to each other. A face more than 3% of the height out of place is an error: almost always someone moved in a shot declared still, or the character has no `marks`.

## Following a moving person

**This camera doesn't chase anyone.** In a shot with `to`, it goes from the first framing to the last along a curve; in the middle, someone walking at an uneven speed drifts a little. A short shot solves it. To follow someone all the time, compute `CameraCinema.frame` every frame from a smoothed path of the body.

## Why not AnimationPlayer or Tween

Both depend on time already elapsed. Here the moment t always gives the same picture: you can save only frame 372, record a stretch again, and measure without rendering. Phantom Camera is good for live gameplay; for recorded video this does the job on its own.

## Lens

`CameraAttributesPhysical` imposes fov and `keep_aspect` when it's switched on and every time you touch it (measured: 50 mm becomes 26.99 degrees at any aspect). Don't use it.

## Sound

Which sounds, how loud and what music: the **story-sound** skill, in this same kit. Here, only what depends on the engine and the cut.

- The listener is the current camera if there's no `AudioListener3D` in the scene. Measured with a still tone and a cut from 1.8 to 5.5 m: with no listener, the sound fell 7 dB in one ear and 12 in the other, and changed sides; with a still listener, it changed 0.0 dB.
- The first `AudioListener3D` to enter the scene becomes the listener by itself. With more than one, call `make_current()` on the right one. One forgotten in another scene steals the sound from the camera.
- A good place: near the camera of the wide shot, on the same side of the line. Then left in the sound is left on screen for the whole scene.
- A point-of-view shot: move the listener there, on the cut. It's a jump you want heard (`sound_jump`).
- **Delay:** in the recorded video, the sound came out about 45 ms after `play()`, and so did the listener's change of place (measured). For the peak to hit with the picture, call `play()` 45 ms early.
- **Reverb** is taste, and easy to overdo in a small house. Try it dry first.
- `AudioStreamRandomizer` holds several takes of a step and shuffles them, with small changes of pitch and volume.
- J-cut and L-cut are only the moment each `AudioStreamPlayer3D` plays. Don't cut the sound together with the picture.

## Focus

In Compatibility, camera blur doesn't exist: `dof_blur_*` and `frustum_focus_distance` don't change one pixel, and Godot only writes a console warning (measured). Use `focus.gdshader`:

```gdscript
var q := QuadMesh.new(); q.size = Vector2(2, 2); q.flip_faces = true
var mat := ShaderMaterial.new(); mat.shader = load("res://focus.gdshader")
var f := MeshInstance3D.new(); f.mesh = q; f.material_override = mat; f.extra_cull_margin = 16384.0
camera.add_child(f)
mat.set_shader_parameter("focus_m", CameraCinema.project(theo_eyes, cam).z)    # distance along the camera axis
```

Animate `focus_m` as a function of time, with `smooth`, over 0.4 to 1.2 s. Two people at 1 and 2 m: `sharp_m` 0.12. With low-resolution textures, `blur` from 0.006 to 0.015. Three limits:

- **Transparent things vanish** (glass, smoke): the screen copy doesn't have them. With `render_priority = 1` on their material they come back, always sharp, on top of the blur.
- **Someone blurred in front of a sharp background** gets a hard edge.
- **A tonemap other than Linear** would be applied twice.

## Fisheye

`fisheye.gdshader` on a full-screen `ColorRect`, inside a `CanvasLayer` above the scene. Open the fov to 90 to 110 and pass `diag = atan(tan(fov/2) · √(1 + aspect²))`: 0.94 for fov 100 at 9:16. The center grows (1.46 times in that case) and loses sharpness. Animate `strength` from 0 to 1 to bend the picture little by little.

`check_scene.py` doesn't know about the fisheye: it measures the straight camera. The corners stay put and the rest moves away from the center.

## Letterbox

Only for wide films. A `CanvasLayer` with two black `ColorRect`s of `(1 − (16/9)/2.39)/2 = 12.8%` of the height.

## Recording

`GODOT --path . --write-movie OUTPUT/x.avi --fixed-fps 30`, with a window: together with `--headless`, Godot 4.8 crashes. `--resolution 360x640` makes the window smaller and faster, and the video still comes out at 720 × 1280 if the project has `window/stretch/mode="viewport"`. Movie Maker doesn't run in real time, and the sound comes along. The project's audio rate must divide by the fps (44100 and 48000 do, by 30). There's no motion blur: that's why a fast pan strobes, and why a whip pan wants a cut hidden in the middle.

`cam.unproject_position()` only answers right with the camera inside the tree and the screen at its final size.
