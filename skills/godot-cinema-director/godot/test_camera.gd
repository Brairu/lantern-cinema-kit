extends SceneTree
## Proves that the GDScript and Godot itself give the same numbers as the Python.
## GODOT --headless --path . --script res://test_camera.gd -- parity.json      (full path to the file)
## First run GODOT --headless --path . --import, or the class CameraCinema won't exist. Exits with 1 if anything fails.
var failures := 0
var checks := 0

func check(name: String, got: float, want: float, err: float) -> void:
	checks += 1
	if absf(got - want) > err:
		failures += 1
		print("FAIL  ", name, "  got ", got, "  expected ", want)

func check_v(name: String, got: Vector3, want: Array, err: float) -> void:
	for i in 3: check(name + " " + "xyz"[i], got[i], want[i], err)

func _trauma_from_montage(t: float, hits: Array) -> float:
	var g := hits.duplicate(); g.reverse()
	var m := CameraCinema.Montage.new({"hits": g, "shots": []})
	return CameraCinema.trauma(t, m._hits)

func _initialize() -> void:
	var arg := OS.get_cmdline_user_args()
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(arg[0]))
	print("Godot ", Engine.get_version_info().string, "  mode ", ProjectSettings.get_setting("rendering/renderer/rendering_method"))
	for q in d.lens: check("lens %s" % q[0], CameraCinema.lens_to_fov(q[0], q[1]), q[2], .001)
	for q in d.frame:
		var c := CameraCinema.frame(q.person, q.shot, q.o, q.aspect)
		check_v("frame pos", c.pos, q.camera.pos, .002)
		check_v("frame target", c.target, q.camera.target, .002)
		check("frame fov", c.fov, q.camera.fov, .001)
	for q in d.zoom:
		var c := CameraCinema.zoom(q.person, q.shot, CameraCinema.v3(q.pos), {}, q.aspect)
		check_v("zoom target", c.target, q.camera.target, .002)
		check("zoom fov", c.fov, q.camera.fov, .002)
	for q in d.timing:
		check("noise", CameraCinema.noise(q.t, 2), q.noise, .0001)
		check("trauma", CameraCinema.trauma(q.t, d.hits), q.trauma, .0001)
		check("trauma out of order", _trauma_from_montage(q.t, d.hits), q.trauma, .0001)
		check_v("shake", CameraCinema.shake(q.t, .7, 30.0), q.shake, .0005)
	for q in d.thump: check_v("thump", CameraCinema.thump(q[0], .2, 35.0), q[1], .0005)
	for pair in [[d.scene, d.montage, ""], [d.scene_b, d.montage_b, "b "]]:      # the second one has people walking, a face that turns and "move"
		var m := CameraCinema.Montage.new(pair[0])
		for q in pair[1]:
			var c := m.camera(q.t)
			check_v("montage %s%.3f pos" % [pair[2], q.t], c.pos, q.camera.pos, .003)
			check_v("montage %s%.3f target" % [pair[2], q.t], (c.target - c.pos).normalized() + c.pos, q.camera.target, .003)
			check("montage %s%.3f fov" % [pair[2], q.t], c.fov, q.camera.fov, .003)
	# swapping the scene in the same Montage must not return the old scene's camera
	var swapped := CameraCinema.Montage.new(d.scene); swapped.camera(0.5); swapped.scene = d.scene_b
	for q in d.montage_b: check("swapped scene %.3f fov" % q.t, swapped.camera(q.t).fov, q.camera.fov, .003)
	check_v("before the first shot", swapped.camera(-1.0).pos, d.montage_b[0].camera.pos, .003)
	# the real position goes on top of the file without losing height or marks
	var alive: Dictionary = (d.scene as Dictionary).duplicate(true)
	alive.people.june.marks = {"eyes": .95, "forward": .06}
	var fixed := alive.duplicate(true)
	fixed.people.june.foot = [.5, 0, -.3]
	var m_live := CameraCinema.Montage.new(alive); var m_fixed := CameraCinema.Montage.new(fixed)
	m_live.people_at = func(_t: float) -> Dictionary: return {"june": {"foot": Vector3(.5, 0, -.3)}}
	for t in [0.5, 3.0, 9.0]: check_v("people_at %.1f" % t, m_live.camera(t).pos, [m_fixed.camera(t).pos.x, m_fixed.camera(t).pos.y, m_fixed.camera(t).pos.z], .001)
	# What the documentation says, measured in the engine
	for q in d.physical:
		var a := CameraAttributesPhysical.new()
		a.frustum_focal_length = q[0]
		check("CameraAttributesPhysical %s mm" % q[0], a.get_fov(), q[1], .01)
	var screen := SubViewport.new()
	screen.size = Vector2i(720, 1280)
	root.add_child(screen)
	var cam := Camera3D.new()
	screen.add_child(cam)
	cam.current = true
	await process_frame
	for q in d.project:
		CameraCinema.apply(cam, q.camera)
		var p := cam.unproject_position(CameraCinema.v3(q.point))
		check("screen x", p.x, q.screen[0] * 720.0, .5)
		check("screen y", p.y, q.screen[1] * 1280.0, .5)
	print("%d checks, %d failures" % [checks, failures])
	quit(1 if failures else 0)
