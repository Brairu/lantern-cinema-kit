class_name CameraCinema
extends RefCounted
## The same math as scripts/camera_math.py, to use inside the scene.
## Everything is a function of time: the camera at t never depends on the frame before. No Tween, delta or AnimationPlayer here.
## fov is always vertical (keep_aspect = KEEP_HEIGHT). A person with faces = 0 is turned toward +Z.
## person = {"height": 1.72, "foot": Vector3, "faces": degrees, "marks": {}}   camera = {"pos", "target", "roll", "fov"}
## marks = what was measured on the model: "eyes", "chin", "top" (hair included), "forward" and "half_head", in statures. See references/math.md

const VERTICAL := 9.0 / 16.0
const BODY := {"top": 1.0, "eyes": .936, "head": .936, "chin": .870, "shoulder": .818, "chest": .720, "elbow": .630, "waist": .580, "hip": .530, "wrist": .485, "thigh": .400, "knee": .285, "ankle": .039, "floor": 0.0}
const SHOTS := {"WS": [-.55, .300], "FS": [-.03, .160], "CS": [.400, .220], "MS": [.580, .260], "MCU": [.720, .320], "CU": [.770, .360], "BCU": [.855, .420], "ECU": [.900, .450]}
const HALF_HEAD := .06
const EYES_DOWN_TO := .55                               # how far down the frame the eyes may go because of the hair
const FACE := .05                                   # the eyes and chin sit this far in front of the middle of the head
const ON_HEAD := ["top", "eyes", "head", "chin"]
const AIR := .04                                      # air above the hair when it forces the eyes down in the frame
const SUGGESTED_LENS := {"WS": 28, "FS": 35, "CS": 50, "MS": 65, "MCU": 85, "CU": 100, "BCU": 135, "ECU": 200}

# ---------- lens ----------
static func lens_to_fov(mm: float, aspect: float = VERTICAL) -> float:
	var h: float = 36.0 if aspect <= 1.0 else 36.0 / aspect
	return rad_to_deg(2.0 * atan(h / (2.0 * mm)))
static func visible_height(fov: float, dist: float) -> float: return 2.0 * dist * tan(deg_to_rad(fov) * .5)

# ---------- body and projection ----------
static func v3(a: Variant) -> Vector3: return a if a is Vector3 else Vector3(a[0], a[1], a[2])
static func heading(degs: float) -> Vector3: return Vector3(sin(deg_to_rad(degs)), 0, cos(deg_to_rad(degs)))
static func marks_of(p: Dictionary) -> Dictionary:
	## adult averages, with what was measured on this person on top. Without a measured head or chin, they follow the eyes
	var m: Dictionary = p.get("marks", {})
	var r := BODY.duplicate()
	r.forward = 0.0
	r.half_head = HALF_HEAD
	r.merge(m, true)
	if m.has("eyes"):
		r.head = m.get("head", m.eyes)
		r.chin = m.get("chin", float(m.eyes) - (BODY.eyes - BODY.chin))
	r.floor = p.get("floor", 0.0)      # how far the sole is above "foot": seated, about 0.2
	return r
static func mark(p: Dictionary, name: String) -> Vector3:
	var m := marks_of(p)
	var ahead: float = (float(m.forward) if name in ON_HEAD else 0.0) + (FACE if name == "eyes" or name == "chin" else 0.0)
	return v3(p.foot) + (Vector3(0, float(m[name]), 0) + heading(p.get("faces", 0.0)) * ahead) * float(p.height)
static func cut_on_body(m: Dictionary, cut: float) -> float:
	## on the face (above 0.82) the cut follows this person's chin and eyes; from neck to hip it is the fraction of stature.
	## below the hip the legs shrink to where the sole really is: seated, a full shot ends at the floor and not underneath it
	var q: float = BODY.hip; var c: float = m.floor
	if cut < q: return c + minf(cut, 0) + maxf(cut, 0) * (q - c) / q
	if cut <= .82: return cut
	return float(m.chin) + (cut - BODY.chin) * (float(m.eyes) - float(m.chin)) / (BODY.eyes - BODY.chin)
static func cut_point(p: Dictionary, cut: float) -> Vector3:
	var m := marks_of(p)
	var ahead: float = float(m.forward) + FACE if cut > .82 else 0.0
	return v3(p.foot) + (Vector3(0, cut_on_body(m, cut), 0) + heading(p.get("faces", 0.0)) * ahead) * float(p.height)
static func base(cam: Dictionary) -> Basis:
	var back: Vector3 = (v3(cam.pos) - v3(cam.target)).normalized()
	var ref := Vector3.UP if absf(back.y) <= .9999 else Vector3(0, 0, -1)
	var right := ref.cross(back).normalized()
	var b := Basis(right, back.cross(right), back)
	return b * Basis(Vector3(0, 0, 1), deg_to_rad(float(cam.get("roll", 0.0))))
static func project(q: Vector3, cam: Dictionary, aspect: float = VERTICAL) -> Vector3:
	## screen x and y from 0 to 1 (y down) and depth. Behind the camera, z <= 0
	var b := base(cam); var v: Vector3 = q - v3(cam.pos); var z: float = -v.dot(b.z)
	if z <= 0.000001: return Vector3(0, 0, z)
	var k: float = tan(deg_to_rad(float(cam.fov)) * .5)
	return Vector3(.5 + .5 * v.dot(b.x) / (z * k * aspect), .5 - .5 * v.dot(b.y) / (z * k), z)

# ---------- framing ----------
static func look_x(azimuth: float, aspect: float = VERTICAL, cut: float = 0.0, y: float = .3, m: Dictionary = {}) -> float:
	var s := sin(deg_to_rad(azimuth))
	if absf(s) < .17: return .5
	var offset: float = .1 if aspect <= 1.0 else 1.0 / 6.0
	if m.is_empty(): m = marks_of({})
	var width_: float = (float(m.eyes) - cut_on_body(m, cut)) / (1.0 - y) * aspect        # of the frame, in statures
	offset = minf(offset, maxf(0.0, .47 - float(m.half_head) / width_))
	return .5 + offset if s > 0 else .5 - offset
static func _with_face_at(face: Vector3, dir: Vector3, dist: float, x: float, y: float, fov: float, aspect: float) -> Dictionary:
	var pos := face + dir * dist
	var k: float = tan(deg_to_rad(fov) * .5)
	var d := Vector3((2.0 * x - 1.0) * k * aspect, (1.0 - 2.0 * y) * k, 1.0).normalized()
	var u := (face - pos).normalized()
	var pitch: float = asin(clampf(u.y / Vector2(d.y, d.z).length(), -1, 1)) - atan2(d.y, d.z)
	var zc: float = d.y * sin(pitch) - d.z * cos(pitch)
	var yaw: float = atan2(u.x, u.z) - atan2(d.x, zc)
	return {"pos": pos, "target": pos + Vector3(-sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch)), "roll": 0.0, "fov": fov}
static func frame(person: Dictionary, shot: String, o: Dictionary = {}, aspect: float = VERTICAL) -> Dictionary:
	## o: azimuth (0 front, 90 left profile, 180 back), elevation, lens, x, y (where the middle of the head lands)
	## without y, the table's height is used; if the measured hair ("top" in marks) doesn't fit, the eyes go down until it does
	var az: float = o.get("azimuth", 35.0)
	var fov := lens_to_fov(float(o.get("lens", SUGGESTED_LENS[shot])), aspect)
	var e := deg_to_rad(float(o.get("elevation", 0.0)))
	var dir := heading(float(person.get("faces", 0.0)) + az) * cos(e) + Vector3(0, sin(e), 0)
	var face := mark(person, "eyes" if float(SHOTS[shot][0]) > .82 else "head"); var h: float = person.height
	return _close_in(person, shot, az, o, aspect, func(d: float, x: float, y: float) -> Dictionary: return _with_face_at(face, dir, d, x, y, fov, aspect), .05 * h, 200.0 * h)
static func zoom(person: Dictionary, shot: String, pos: Vector3, o: Dictionary = {}, aspect: float = VERTICAL) -> Dictionary:
	## a real zoom: the camera stays at pos and only the lens closes, or opens, up to the shot. o: x, y
	var face := mark(person, "eyes" if float(SHOTS[shot][0]) > .82 else "head"); var d := pos - face
	var az: float = rad_to_deg(atan2(d.x, d.z)) - float(person.get("faces", 0.0))
	return _close_in(person, shot, az, o, aspect, func(fov: float, x: float, y: float) -> Dictionary: return _with_face_at(face, d.normalized(), d.length(), x, y, fov, aspect), 1.0, 150.0)
static func _close_in(person: Dictionary, shot: String, az: float, o: Dictionary, aspect: float, make: Callable, near_: float, far: float) -> Dictionary:
	## looks for the distance, or the fov, at which the bottom edge of the frame falls on the cut
	var m := marks_of(person); var cut: float = SHOTS[shot][0]
	if float(m.eyes) - cut_on_body(m, cut) < .02: push_error("%s: the eyes, at %.2f of the height, are not above the cut. For a low, animal head give the camera as pos and target" % [shot, m.eyes])
	var base_ := cut_points(person, cut); var top := mark(person, "top")
	var with_y := func(y: float) -> Dictionary:
		var x: float = o.get("x", look_x(az, aspect, cut, y, m)); var a := near_; var b := far
		for i in 44:
			var mid := (a + b) * .5
			if lowest(base_, make.call(mid, x, y), aspect) > 1.0: a = mid
			else: b = mid
		return make.call(b, x, y)
	var fit := func(cam: Dictionary) -> bool: return absf(lowest(base_, cam, aspect) - 1.0) <= .01
	var hair := func(cam: Dictionary) -> bool:
		var q := project(top, cam, aspect)
		return fit.call(cam) and q.z > 0 and q.y >= AIR - .002
	var y_a: float = o.get("y", SHOTS[shot][1]); var c: Dictionary = with_y.call(y_a)
	if o.has("y") or cut >= .77 or not (person.get("marks", {}) as Dictionary).has("top") or hair.call(c):
		if not fit.call(c): push_error("%s: with this lens and elevation the camera would go into the head" % shot)
		return c
	var y_b := EYES_DOWN_TO; c = with_y.call(y_b)      # the hair didn't fit: the eyes go down in the frame, only until it does
	if not hair.call(c):
		push_error("%s: the hair does not fit. Use a longer lens or less elevation" % shot)
		return c
	for pass_n in 16:
		var mid := (y_a + y_b) * .5; var d: Dictionary = with_y.call(mid)
		if hair.call(d): y_b = mid; c = d
		else: y_a = mid
	return c
static func cut_points(p: Dictionary, cut: float) -> Array:
	## with measured feet ("feet"), a shot that shows the whole body looks at them: seated, they are half a meter in front of the torso
	if cut <= 0 and p.get("feet"): return (p.feet as Array).map(func(q): return v3(q) + Vector3(0, cut * float(p.height), 0))
	return [cut_point(p, cut)]
static func lowest(points: Array, cam: Dictionary, aspect: float) -> float:
	var y := -INF
	for p in points:
		var q := project(p, cam, aspect)
		if q.z <= 0: return INF
		y = maxf(y, q.y)
	return y

# ---------- time ----------
static func smooth(u: float) -> float:
	u = clampf(u, 0, 1)
	return u * u * (3.0 - 2.0 * u)
static func smoother(u: float) -> float:
	u = clampf(u, 0, 1)
	return u * u * u * (u * (6.0 * u - 15.0) + 10.0)
static func approach(d0: float, d1: float, u: float) -> float: return d0 * pow(d1 / d0, clampf(u, 0, 1))
static func noise(t: float, seed_: float = 0.0) -> float:
	var s := seed_ * 1.618
	return (sin(TAU * t + s) + .6 * sin(TAU * t * 2.17 + s * 2.3 + 1.1) + .35 * sin(TAU * t * 3.71 + s * 3.7 + 2.9)) / 1.95
static func trauma(t: float, hits: Array, decay: float = 1.25) -> float:
	## hits in time order: [[moment, strength], ...]
	var v := 0.0; var prev := -INF
	for g in hits:
		if float(g[0]) > t: break
		if prev > -INF: v = maxf(0.0, v - decay * (float(g[0]) - prev))
		v = minf(1.0, v + float(g[1])); prev = float(g[0])
	return 0.0 if prev == -INF else maxf(0.0, v - decay * (t - prev))
static func presence(dist: float, far: float = 6.0, near_: float = 1.5, cap: float = .45) -> float:
	return cap * clampf((far - dist) / (far - near_), 0, 1)
static func shake(t: float, level: float, fov: float, picture: float = .05, hz: float = 7.0, roll_max: float = 2.0) -> Vector3:
	## yaw, pitch and roll in degrees. picture = how far the image moves in the worst case, as a fraction of the height
	var f := level * level; var a := rad_to_deg(atan(2.0 * picture * tan(deg_to_rad(fov) * .5)))
	return Vector3(a * f * noise(t * hz, 1), a * f * noise(t * hz, 2), roll_max * f * noise(t * hz * .8, 3))
static func thump(t: float, hits_at: float, fov: float, picture: float = .016) -> Vector3:
	## the thump of something heavy landing, in degrees, like the shake: goes in the "shaking" of apply()
	if t < hits_at: return Vector3.ZERO
	var a: float = rad_to_deg(atan(2.0 * picture * tan(deg_to_rad(fov) * .5))) * exp(-7.0 * (t - hits_at))
	return Vector3(a * sin(71.0 * t), a * sin(93.0 * t), 0)
static func dolly_zoom_fov(fov0: float, depth0: float, depth: float) -> float:
	return rad_to_deg(2.0 * atan(tan(deg_to_rad(fov0) * .5) * depth0 / depth))

# ---------- onto the Camera3D ----------
static func apply(c: Camera3D, cam: Dictionary, shaking: Vector3 = Vector3.ZERO) -> void:
	c.keep_aspect = Camera3D.KEEP_HEIGHT
	c.fov = clampf(float(cam.fov), 1.0, 179.0)
	var b := base(cam)
	if shaking != Vector3.ZERO: b = b * Basis.from_euler(Vector3(deg_to_rad(shaking.y), deg_to_rad(shaking.x), deg_to_rad(shaking.z)))
	c.global_transform = Transform3D(b, v3(cam.pos))
static func sample(t: float, cam: Dictionary, people: Dictionary) -> Dictionary:
	## one row of "samples" for check_scene.py. Pass the camera WITHOUT the shake
	var ps := {}
	for n in people:
		var q: Vector3 = v3(people[n].foot)
		ps[n] = {"height": people[n].height, "foot": [q.x, q.y, q.z], "faces": people[n].get("faces", 0.0)}
		if people[n].has("floor"): ps[n]["floor"] = people[n].floor
		if people[n].has("joints"): ps[n]["joints"] = people[n].joints
		if people[n].has("feet"): ps[n]["feet"] = people[n].feet.map(func(z): return [z.x, z.y, z.z])
	var a: Vector3 = v3(cam.pos); var b: Vector3 = v3(cam.target)
	return {"t": t, "camera": {"pos": [a.x, a.y, a.z], "target": [b.x, b.y, b.z], "roll": cam.get("roll", 0.0), "fov": cam.fov}, "people": ps}

# ---------- the whole scene ----------
class Montage:
	## Reads the same JSON as check_scene.py. One camera only: a cut is the camera being somewhere else on the next frame.
	var scene: Dictionary:                        # changed something inside the dictionary? Assign it again, or make another Montage: cameras already computed are kept
		set(v):
			scene = v
			_ready_cams.clear()
			var a: String = str(v.get("aspect", "9:16"))
			aspect = float(a.get_slice(":", 0)) / float(a.get_slice(":", 1)) if a.contains(":") else float(a)
			_hits = (v.get("hits", []) as Array).duplicate()
			_hits.sort_custom(func(x, y): return x[0] < y[0])
	var aspect := VERTICAL
	var _hits := []
	var _ready_cams := {}                           # start and end camera of each shot: computed only once
	var people_at := Callable():                # optional: func(t) -> {"june": {"foot": ..., "faces": ...}} with the real position. Whatever is missing comes from the file
		set(v):
			people_at = v
			_ready_cams.clear()
	func _init(data: Dictionary) -> void:
		scene = data
	func shot(t: float) -> Dictionary: return scene.shots[_which(t)]
	func _which(t: float) -> int:
		## compares by whole frame: 2.4 s is always frame 72. Before the first shot the first one is used; in a gap, the one that just ended
		var fps: float = scene.get("fps", 30); var k := roundi(t * fps); var r := 0
		for i in scene.shots.size():
			if k >= roundi(float(scene.shots[i].start) * fps): r = i
		return r
	func _people(p: Dictionary, key: String) -> Dictionary:
		var r: Dictionary = {}
		for n in scene.get("people", {}):
			r[n] = (scene.people[n] as Dictionary).duplicate()
			for k in ["people", key]:
				if p.has(k) and p[k].has(n): r[n].merge(p[k][n], true)
		return r
	func _camera(c: Dictionary, ps: Dictionary, p: Dictionary, before := {}, c0 := {}) -> Dictionary:
		## before and c0: the people and the camera at the start of the shot, when this is the camera at the end
		var roll: float = c.get("roll", c0.get("roll", 0.0)); var r: Dictionary
		if c.has("zoom"):
			var z: Dictionary = c.zoom
			r = CameraCinema.zoom(ps[z.get("person", p.get("subject"))], z.get("shot", p.get("shot")), c0.pos, z, aspect)
			r.roll = roll
			return r
		if c.has("frame"):
			var e: Dictionary = (c.frame as Dictionary).duplicate(); var n: String = e.get("person", p.get("subject"))
			if before: e["azimuth"] = float(e.get("azimuth", 35.0)) + float(before[n].get("faces", 0.0)) - float(ps[n].get("faces", 0.0))      # someone turning their face mid shot doesn't drag the camera along
			r = CameraCinema.frame(ps[n], e.get("shot", p.get("shot")), e, aspect)
			r.roll = roll
			return r
		return {"pos": CameraCinema.v3(c.pos), "target": CameraCinema.v3(c.target), "roll": roll, "fov": float(c.fov) if c.has("fov") else CameraCinema.lens_to_fov(float(c.lens), aspect) if c.has("lens") else c0.fov}
	func camera(t: float) -> Dictionary:
		var which := _which(t); var p: Dictionary = scene.shots[which]; var fps: float = scene.get("fps", 30); var start: float = p.start
		var n := maxi(2, roundi((float(p.end) - start) * fps))
		var m0 := start; var m1: float = float(p.end) - 1.0 / fps      # "move": the camera only moves between these two moments; the people, for the whole shot
		if p.has("move"): m0 = p.move[0]; m1 = p.move[1]
		if not _ready_cams.has(which):
			var a := _people(p, "people"); var b := _people(p, "people_to"); var arrives := _midway(a, b, clampf((m1 - start) * fps / float(n - 1), 0, 1))
			if people_at.is_valid(): a = _live(a, start); arrives = _live(arrives, minf(m1, float(p.end) - 1.0 / fps))
			var ca := _camera(p.camera, a, p)
			_ready_cams[which] = [a, b, ca, _camera(p.to, arrives, p, a, ca) if p.has("to") else {}]
		var i0: Dictionary = _ready_cams[which][0]; var i1: Dictionary = _ready_cams[which][1]; var c0: Dictionary = _ready_cams[which][2]; var c1: Dictionary = _ready_cams[which][3]
		if not p.has("to"): return c0.duplicate()
		var u: float = clampf((t - start) * fps / float(n - 1), 0, 1)
		var now: Dictionary = _live(i0, t) if people_at.is_valid() else _midway(i0, i1, u)
		if p.has("move"): u = clampf((t - m0) / (m1 - m0), 0, 1)
		var w := u
		match str(p.get("curve", "constant")):
			"smooth": w = CameraCinema.smooth(u)
			"smoother": w = CameraCinema.smoother(u)
			"proportional":
				var o := CameraCinema.mark(i0[p.subject], "eyes")
				var d0: float = c0.pos.distance_to(o); var d1: float = c1.pos.distance_to(o)
				if absf(d0 - d1) > .000001: w = (d0 - CameraCinema.approach(d0, d1, u)) / (d0 - d1)
		var pos: Vector3 = c0.pos.lerp(c1.pos, w)
		var faces: Vector3 = (c0.target - c0.pos).normalized().lerp((c1.target - c1.pos).normalized(), w).normalized()
		var r := {"pos": pos, "target": pos + faces, "roll": lerpf(c0.roll, c1.roll, w), "fov": lerpf(c0.fov, c1.fov, w)}
		if p.get("lock_size", false):
			var o0: Vector3 = CameraCinema.mark(i0[p.subject], "eyes") - c0.pos
			var o1: Vector3 = CameraCinema.mark(now[p.subject], "eyes") - pos
			r.fov = CameraCinema.dolly_zoom_fov(c0.fov, o0.dot((c0.target - c0.pos).normalized()), o1.dot(faces))
		return r
	func _live(ps: Dictionary, t: float) -> Dictionary:
		## the real position on top of the file: height and marks still come from there
		var r := ps.duplicate(true); var v: Dictionary = people_at.call(t)
		for n in v:
			if not r.has(n): r[n] = {}
			r[n].merge(v[n], true)
			if not r[n].has("height"): push_error("%s exists only in people_at: put their height and marks in scene.people" % n)
		return r
	func _midway(a: Dictionary, b: Dictionary, u: float) -> Dictionary:
		var r := {}
		for n in a:
			r[n] = (a[n] as Dictionary).duplicate()
			r[n].foot = CameraCinema.v3(a[n].foot).lerp(CameraCinema.v3(b[n].foot), u)
			r[n].faces = float(a[n].get("faces", 0.0)) + (fposmod(float(b[n].get("faces", 0.0)) - float(a[n].get("faces", 0.0)) + 180.0, 360.0) - 180.0) * u      # by the short side
		return r
	func update(t: float, c: Camera3D, threat_dist: float = INF) -> void:
		## call it once per frame. threat_dist = distance from the threat to the camera, for the shake of its presence
		var cam := camera(t)
		var level := maxf(CameraCinema.trauma(t, _hits), CameraCinema.presence(threat_dist))
		CameraCinema.apply(c, cam, CameraCinema.shake(t, level, cam.fov))
