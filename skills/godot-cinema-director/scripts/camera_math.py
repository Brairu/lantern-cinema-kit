"""Camera math for Godot. Uses only Python's standard library.

Conventions (the same as Godot's):
  - meters, seconds, degrees. Y up. The camera looks down -Z.
  - fov is always VERTICAL (Camera3D with keep_aspect = KEEP_HEIGHT, the default).
  - a person with faces = 0 is turned toward +Z; a positive angle turns to their left (+X).
  - screen: x from 0 (left) to 1 (right); y from 0 (top) to 1 (bottom).
  - aspect = width / height. Vertical 9:16 = 0.5625.

Command line: python camera_math.py help
"""
import json
import math
import sys

VERTICAL = 9 / 16
WIDE = 16 / 9
LONG_SIDE_MM = 36.0      # full frame sensor: the 36 mm side follows the longer side of the picture
GODOT_SENSOR_MM = 24.0    # CameraAttributesPhysical always uses 24 mm for the height (measured in Godot 4.8)

# Height of each body point as a fraction of stature (Drillis and Contini, 1966; adult averages).
# Big head, child, stooped older person or creature: measure the model and pass it in "marks".
BODY = {"top": 1.0, "eyes": 0.936, "head": 0.936, "chin": 0.870, "shoulder": 0.818, "chest": 0.720,
         "elbow": 0.630, "waist": 0.580, "hip": 0.530, "wrist": 0.485,
         "thigh": 0.400, "knee": 0.285, "ankle": 0.039, "floor": 0.0}
HALF_HEAD = 0.06    # from the middle of the head to its side, hair included, in statures (taste; measure your model: "half_head")
FACE = 0.05          # the eyes and chin sit this far in front of the middle of the head, in statures
ON_HEAD = ("top", "eyes", "head", "chin")
AIR = 0.04             # air left above the hair when it forces the eyes down in the frame (taste)
EYES_DOWN_TO = 0.55      # how far down the frame the eyes may go because of the hair (taste)
JOINTS = ("chin", "elbow", "wrist", "knee", "ankle")

# shot: (where the bottom edge cuts the body, height of the eyes in the frame counted from the top)
# The cut is what defines the shot. The eye height is a house choice, made so the air above the head comes to 10 to 13%.
SHOTS = {
    "WS":  (-0.55, 0.300),   # wide shot: the whole body takes up about half the frame
    "FS":  (-0.03, 0.160),   # full shot: feet to head
    "CS":  (0.400, 0.220),   # cowboy shot: mid thigh
    "MS":  (0.580, 0.260),   # medium shot: waist
    "MCU": (0.720, 0.320),   # medium close-up: chest
    "CU":  (0.770, 0.360),   # close-up: just below the shoulder
    "BCU": (0.855, 0.420),   # big close-up: chin to forehead
    "ECU":  (0.900, 0.450),   # extreme close-up: eyes
}
SHOT_ORDER = list(SHOTS)
# the lens that puts the camera 1.2 to 3.5 m away in vertical: far enough not to distort the face (house taste)
SUGGESTED_LENS = {"WS": 28, "FS": 35, "CS": 50, "MS": 65, "MCU": 85, "CU": 100, "BCU": 135, "ECU": 200}

# ---------------------------------------------------------------- vectors
def vadd(a, b): return [a[i] + b[i] for i in range(3)]
def sub(a, b): return [a[i] - b[i] for i in range(3)]
def scale(a, k): return [x * k for x in a]
def dot(a, b): return sum(a[i] * b[i] for i in range(3))
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def mag(a): return math.sqrt(dot(a, a))
def norm(a):
    n = mag(a)
    if n < 1e-9:
        raise ValueError("null vector: two points of the scene are in the same place")
    return scale(a, 1 / n)
def angle(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, dot(norm(a), norm(b))))))
def clamp(x, a, b): return max(a, min(b, x))
def turn(a, b, u): return a + ((b - a + 180) % 360 - 180) * u      # from one heading to another by the short side
def heading(degs): return [math.sin(math.radians(degs)), 0.0, math.cos(math.radians(degs))]

# ---------------------------------------------------------------- lens and fov
def lens_to_fov(mm, aspect=VERTICAL):
    """Godot's vertical fov for a full frame lens, with the 36 mm side on the longer side of the picture."""
    height = LONG_SIDE_MM if aspect <= 1 else LONG_SIDE_MM / aspect
    return 2 * math.degrees(math.atan(height / (2 * mm)))

def fov_to_lens(fov, aspect=VERTICAL):
    height = LONG_SIDE_MM if aspect <= 1 else LONG_SIDE_MM / aspect
    return height / (2 * math.tan(math.radians(fov) / 2))

def fov_physical(mm):
    """what CameraAttributesPhysical forces on the camera, at any aspect"""
    return 2 * math.degrees(math.atan(GODOT_SENSOR_MM / (2 * mm)))

def fov_horizontal(fov, aspect=VERTICAL):
    return 2 * math.degrees(math.atan(math.tan(math.radians(fov) / 2) * aspect))

def change_aspect(fov, begin, stop):
    """vertical fov that shows the same WIDTH of the scene at another aspect, without moving the camera"""
    return 2 * math.degrees(math.atan(math.tan(math.radians(fov) / 2) * begin / stop))

def visible_height(fov, dist): return 2 * dist * math.tan(math.radians(fov) / 2)
def dist_for_height(height, fov): return height / (2 * math.tan(math.radians(fov) / 2))

# ---------------------------------------------------------------- camera and projection
def look_basis(pos, target, roll=0.0):
    """camera axes (right, up, back). roll in degrees = dutch angle, positive turns the camera counterclockwise"""
    back = norm(sub(pos, target))
    ref = [0.0, 1.0, 0.0]
    if abs(dot(back, ref)) > 0.9999:
        ref = [0.0, 0.0, -1.0]       # looking straight up or down, look_at with Y fails
    right = norm(cross(ref, back))
    up_axis = cross(back, right)
    if roll:
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        right, up_axis = vadd(scale(right, c), scale(up_axis, s)), vadd(scale(up_axis, c), scale(right, -s))
    return right, up_axis, back

def project(p, cam, aspect):
    """cam = {pos, target, roll, fov}. Returns (x, y, depth), or None behind the camera"""
    d, c, t = look_basis(cam["pos"], cam["target"], cam.get("roll", 0.0))
    v = sub(p, cam["pos"])
    depth = -dot(v, t)
    if depth <= 1e-6:
        return None
    k = math.tan(math.radians(cam["fov"]) / 2)
    return (0.5 + 0.5 * dot(v, d) / (depth * k * aspect), 0.5 - 0.5 * dot(v, c) / (depth * k), depth)

def marks_of(person):
    """adult averages, with what was measured on this person on top. Without a measured head or chin, they follow the eyes.
    'forward' = how far the head sits in front of the 'foot' point: 0 on a straight dummy, often 0.05 to 0.09 on a real model"""
    m = person.get("marks", {})
    r = {**BODY, "forward": 0.0, "half_head": HALF_HEAD, **m}
    if "eyes" in m:
        r["head"] = m.get("head", m["eyes"])
        r["chin"] = m.get("chin", m["eyes"] - (BODY["eyes"] - BODY["chin"]))
    r["floor"] = person.get("floor", 0.0)     # measured in Godot: how far the sole is above 'foot'. Seated, about 0.2
    return r

def mark(person, name):
    """a body point in the world, person standing. The head sits 'forward' in front of the foot, and the eyes and chin 0.05 more"""
    h, m = person["height"], marks_of(person)
    ahead = (m["forward"] if name in ON_HEAD else 0) + (FACE if name in ("eyes", "chin") else 0)
    p = [person["foot"][0], person["foot"][1] + m[name] * h, person["foot"][2]]
    return vadd(p, scale(heading(person.get("faces", 0)), ahead * h)) if ahead else p

def cut_on_body(m, cut):
    """on the face (above 0.82) the cut follows this person's chin and eyes; from neck to hip it is the fraction of stature.
    Below the hip the legs shrink to where the sole really is: seated, a full shot ends at the floor and not underneath it"""
    q = BODY["hip"]
    if cut < q: return m["floor"] + min(cut, 0) + max(cut, 0) * (q - m["floor"]) / q
    if cut <= 0.82: return cut
    return m["chin"] + (cut - BODY["chin"]) * (m["eyes"] - m["chin"]) / (BODY["eyes"] - BODY["chin"])

def cut_point(person, cut, on_face=None):
    """body point at the height of the cut. On the face (above 0.82) it sits in front of the body axis, like the eyes"""
    if on_face is None: on_face = cut > 0.82
    h, m = person["height"], marks_of(person)
    p = vadd(person["foot"], [0, cut_on_body(m, cut) * h, 0])
    return vadd(p, scale(heading(person.get("faces", 0)), (m["forward"] + FACE) * h)) if on_face else p

def cut_points(person, cut, on_face=None):
    """the points the bottom edge goes through. With the feet measured in Godot ("feet"), a shot that shows the whole body
    looks at them and not at the body axis: seated, the feet are half a meter in front of the torso"""
    if cut <= 0 and person.get("feet"): return [vadd(q, [0, cut * person["height"], 0]) for q in person["feet"]]
    return [cut_point(person, cut, on_face)]

def lowest(points, cam, aspect):
    """screen height of the point that falls lowest. Infinite if any of them is behind the camera"""
    t = [project(p, cam, aspect) for p in points]
    return math.inf if None in t else max(x[1] for x in t)

def _camera_with_face_at(face, direction, dist, x, y, fov, aspect):
    """camera at 'dist' from the face, no roll, turned so the face lands on (x, y) of the screen. Exact"""
    pos = vadd(face, scale(direction, dist))
    k = math.tan(math.radians(fov) / 2)
    dx, dy, dz = (2 * x - 1) * k * aspect, (1 - 2 * y) * k, 1.0
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    dx, dy, dz = dx / n, dy / n, dz / n
    u = norm(sub(face, pos))
    pitch = math.asin(clamp(u[1] / math.hypot(dy, dz), -1, 1)) - math.atan2(dy, dz)
    zc = dy * math.sin(pitch) - dz * math.cos(pitch)
    yaw = math.atan2(u[0], u[2]) - math.atan2(dx, zc)
    forward = [-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)]
    return {"pos": pos, "target": vadd(pos, forward), "roll": 0.0, "fov": fov}

def frame(person, shot, azimuth=35.0, elevation=0.0, lens=None, aspect=VERTICAL, x=None, y=None):
    """A finished camera for a shot.
    azimuth: 0 = from the front, 90 = profile (the person's left side), 180 = from behind.
    elevation: degrees of the camera above (+) or below (-) the eyes.
    x, y: where the middle of the head lands, at eye height. Without x, there is room on the side the person looks to.
    Without y, the table's height is used; if the measured hair ("top" in marks) doesn't fit, the eyes go down until it does.
    Not in a close-up (CU and tighter): cropping the hair there is normal."""
    cut, h = SHOTS[shot][0], person["height"]
    fov = lens_to_fov(lens or SUGGESTED_LENS[shot], aspect)
    e = math.radians(elevation)
    r = heading(person.get("faces", 0) + azimuth)
    direction = [r[0] * math.cos(e), math.sin(e), r[2] * math.cos(e)]
    face = mark(person, "eyes" if cut > 0.82 else "head")     # in a tight close-up center the face, not the back of the head
    cam = _close_in(person, shot, azimuth, aspect, x, y, lambda d, xq, yq: _camera_with_face_at(face, direction, d, xq, yq, fov, aspect), 0.05 * h, 200.0 * h)
    if cam is None:
        raise ValueError(f"{shot} with a lens of {lens or SUGGESTED_LENS[shot]:g} mm and an elevation of {elevation:g} degrees does not fit: the camera would go into the head, or the hair would leave the frame. Use a longer lens (more mm) or less elevation")
    return cam

def zoom(person, shot, pos, aspect=VERTICAL, x=None, y=None):
    """A real zoom: the camera stays at 'pos' and only the lens closes, or opens, up to the shot. x and y as in frame."""
    face = mark(person, "eyes" if SHOTS[shot][0] > 0.82 else "head")
    d = sub(pos, face)
    azimuth = math.degrees(math.atan2(d[0], d[2])) - person.get("faces", 0)
    cam = _close_in(person, shot, azimuth, aspect, x, y, lambda fov, xq, yq: _camera_with_face_at(face, norm(d), mag(d), xq, yq, fov, aspect), 1.0, 150.0)
    if cam is None:
        raise ValueError(f"zoom to {shot}: no lens gets there from here. Move the starting camera")
    return cam

def _close_in(person, shot, azimuth, aspect, x, y, make, near_, far):
    """looks for the distance (or fov) at which the bottom edge of the frame falls on the cut. Bisection, because the camera may be tilted.
    make(value, x, y) returns the camera; a larger value must show more of the body. None if no value works"""
    cut, m = SHOTS[shot][0], marks_of(person)
    if m["eyes"] - cut_on_body(m, cut) < 0.02:
        raise ValueError(f"the eyes, at {m['eyes']:.2f} of the height, are not above the cut of {shot}. For a low, animal head give the camera as pos and target")
    base, top = cut_points(person, cut), mark(person, "top")
    def com(yq):
        xq = look_x(azimuth, aspect, (cut, yq), m) if x is None else x
        a, b = near_, far
        for _ in range(44):
            mid = (a + b) / 2
            if lowest(base, make(mid, xq, yq), aspect) > 1.0: a = mid
            else: b = mid
        cam = make(b, xq, yq)
        return cam if abs(lowest(base, cam, aspect) - 1) <= 0.01 else None
    fits = lambda cam: cam is not None and (project(top, cam, aspect) or (0, -1))[1] >= AIR - 0.002
    a = SHOTS[shot][1] if y is None else y
    cam = com(a)
    if y is not None or cut >= 0.77 or "top" not in person.get("marks", {}) or fits(cam): return cam
    b, cam = EYES_DOWN_TO, com(EYES_DOWN_TO)       # the hair didn't fit: the eyes go down in the frame, only until it does
    if not fits(cam): return None
    for _ in range(16):
        mid = (a + b) / 2; c = com(mid)
        if fits(c): b, cam = mid, c
        else: a = mid
    return cam

def outline(person):
    """points around a standing body: head to foot, both sides. Enough to tell whether the whole person is in the picture"""
    h, m, f = person["height"], marks_of(person), person["foot"]
    side, ahead = heading(person.get("faces", 0) + 90), heading(person.get("faces", 0))
    at_ = lambda up, s, a: [f[i] + side[i]*s*h + ahead[i]*a*h + (up*h if i == 1 else 0) for i in range(3)]
    return [mark(person, "top"), *(at_(m["eyes"], s*m["half_head"], m["forward"]) for s in (1, -1)),
            *(at_(up, s*.13, a) for s in (1, -1) for up, a in ((.80, 0), (.485, .04), (.01, .13), (.01, -.04)))]

def frame_two(a, b, azimuth=0.0, elevation=0.0, side=1, lens=35.0, room=0.07, aspect=VERTICAL):
    """A wide shot of two people, head to foot, with nobody cropped. For "we see where they are".
    side: 1 is the right hand of someone walking from 'a' to 'b'; -1, the left hand. Keep the same one for the whole conversation.
    azimuth: 0 sees both in profile; positive goes round behind 'a', who becomes the nearer one; up to 75 either way.
      In a vertical frame, 45 to 65 brings the camera much closer than 0, because they overlap less than they spread.
    room: free space at the edges, as a fraction of the frame."""
    if side not in (1, -1): raise ValueError("'side' is 1 or -1")
    if abs(azimuth) > 75: raise ValueError("beyond 75 degrees one hides the other. Use 'frame' on the nearer one")
    if not 0 <= room < .4: raise ValueError("'room' goes from 0 to 0.4")
    line = sub(b["foot"], a["foot"]); line[1] = 0.0
    line = norm(line); out = scale([-line[2], 0.0, line[0]], side)
    z, e, fov = math.radians(azimuth), math.radians(elevation), lens_to_fov(lens, aspect)
    d = vadd(scale(out, math.cos(z)), scale(line, -math.sin(z)))
    direction = [d[0]*math.cos(e), math.sin(e), d[2]*math.cos(e)]
    points = outline(a) + outline(b)
    centre = [sum(p[i] for p in points)/len(points) for i in range(3)]
    def at_distance(dist):
        """camera at this distance, slid until the two are in the middle; None if they don't fit"""
        eye, target = vadd(centre, scale(direction, dist)), centre
        for _ in range(25):
            cam = {"pos": eye, "target": target, "roll": 0.0, "fov": fov}
            q = [project(p, cam, aspect) for p in points]
            if None in q: return None, None
            x0, x1, y0, y1 = min(v[0] for v in q), max(v[0] for v in q), min(v[1] for v in q), max(v[1] for v in q)
            right, up_axis, _ = look_basis(eye, target)
            tall = visible_height(fov, mag(sub(eye, target)))
            move = vadd(scale(right, ((x0+x1)/2 - .5) * .7 * tall * aspect), scale(up_axis, (.5 - (y0+y1)/2) * .7 * tall))      # .7, or it swings from side to side when one is very near
            eye, target = vadd(eye, move), vadd(target, move)
        return cam, x0 >= room and x1 <= 1-room and y0 >= room and y1 <= 1-room
    apart = max(mag(sub(p, centre)) for p in points)
    far = next((x for x in (apart * 1.05 ** i for i in range(100)) if at_distance(x)[1]), None)      # step by step: very close, one of them may be beside the camera
    if far is None: raise ValueError("these two don't fit in one shot: they are too far apart. Use two shots")
    near_ = far / 1.05
    for _ in range(14):
        mid = (near_ + far) / 2
        if at_distance(mid)[1]: far = mid
        else: near_ = mid
    return at_distance(far)[0]

def closer(person, cam, times, aspect=VERTICAL):
    """the same camera, moved along its line to the face until the person is 'times' bigger (below 1: farther).
    The lens doesn't change, and the face stays on the same spot of the screen. This is a push in, not a zoom"""
    if times <= 0: raise ValueError("'closer' is a number like 1.1 (10% bigger) or 0.9 (farther)")
    face = mark(person, "eyes"); q = project(face, cam, aspect)
    if q is None: raise ValueError("'closer' needs the face in front of the camera")
    d = sub(cam["pos"], face)
    return {**_camera_with_face_at(face, norm(d), mag(d) / times, q[0], q[1], cam["fov"], aspect), "roll": cam.get("roll", 0.0)}

def look_x(azimuth, aspect, picture=None, m=None):
    """rule of fifths in vertical (2/5), of thirds in wide (1/3). From the front or from behind: center.
    picture = (cut, y): in a vertical close-up the head takes the whole width, so the offset shrinks until it fits."""
    s = math.sin(math.radians(azimuth))
    if abs(s) < 0.17:                 # up to 10 degrees from the front or from behind
        return 0.5
    offset = 0.1 if aspect <= 1 else 1 / 6
    if picture:
        m = m or marks_of({})
        width_ = (m["eyes"] - cut_on_body(m, picture[0])) / (1 - picture[1]) * aspect       # of the frame, in statures
        offset = min(offset, max(0.0, 0.47 - m["half_head"] / width_))
    # camera on the person's left side (azimuth +): they look toward the LEFT of the screen
    return 0.5 + offset if s > 0 else 0.5 - offset

# ---------------------------------------------------------------- between two shots
def axis_side(a, b, cam_pos):
    """signed angle, in degrees, between the camera and the line a-b, seen from above. 0 = on the line"""
    ab, ac = [b[0]-a[0], b[2]-a[2]], None
    mid = [(a[0]+b[0])/2, (a[2]+b[2])/2]
    ac = [cam_pos[0]-mid[0], cam_pos[2]-mid[1]]
    n = math.hypot(*ab) * math.hypot(*ac)
    if n < 1e-9:
        return 0.0
    return math.degrees(math.asin(clamp((ab[0]*ac[1] - ab[1]*ac[0]) / n, -1, 1)))

def angle_between_cameras(p1, p2, subject): return angle(sub(p1, subject), sub(p2, subject))

# ---------------------------------------------------------------- movement in time (everything is a function of t)
def smooth(u):
    """speeds up and slows down. Peak speed 1.5 times the mean"""
    u = clamp(u, 0, 1); return u*u*(3-2*u)
def smoother(u):
    """speeds up and slows down with no jerk at either end. Peak 1.875 times the mean"""
    u = clamp(u, 0, 1); return u*u*u*(u*(6*u-15)+10)
def approach(d0, d1, u):
    """distance of a dolly that grows on screen at the same rate from start to end (constant ratio)"""
    return d0 * (d1 / d0) ** clamp(u, 0, 1)
def growth(d0, d1, dur):
    """how much the subject grows on screen per second, in %"""
    return 100 * abs(math.exp(math.log(d0 / d1) / dur) - 1)
def noise(t, seed=0.0):
    """smooth noise from -1 to 1, the same in Python and GDScript. 1 cycle per unit of t"""
    s = seed * 1.618
    return (math.sin(math.tau*t + s) + 0.6*math.sin(math.tau*t*2.17 + s*2.3 + 1.1) + 0.35*math.sin(math.tau*t*3.71 + s*3.7 + 2.9)) / 1.95
def trauma(t, hits, decay=1.25):
    """hits = [[moment, strength 0 to 1], ...]. The fall is LINEAR; what bends it is the square in the shake"""
    v, prev = 0.0, None
    for ti, f in sorted(hits):
        if ti > t: break
        if prev is not None: v = max(0.0, v - decay * (ti - prev))
        v, prev = min(1.0, v + f), ti
    return 0.0 if prev is None else max(0.0, v - decay * (t - prev))
def presence(dist, far=6.0, near_=1.5, cap=0.45):
    """background trauma when the threat is near, seen or not"""
    return cap * clamp((far - dist) / (far - near_), 0, 1)
def shake(t, level, fov, picture=0.05, hz=7.0, roll_max=2.0):
    """(yaw, pitch, roll) in degrees. 'picture' = how far the image moves in the worst case, as a fraction of the frame height.
    Converting through the lens keeps the same shake on screen at 24 mm and at 85 mm."""
    f = level * level
    a = math.degrees(math.atan(2 * picture * math.tan(math.radians(fov) / 2)))
    return [a*f*noise(t*hz, 1), a*f*noise(t*hz, 2), roll_max*f*noise(t*hz*0.8, 3)]
def thump(t, hits_at, fov, picture=0.016):
    """the thump of something heavy landing, in degrees (yaw, pitch, roll), like the shake. 'picture' = how far the image moves, as a fraction of the height"""
    if t < hits_at: return [0.0, 0.0, 0.0]
    a = math.degrees(math.atan(2 * picture * math.tan(math.radians(fov) / 2))) * math.exp(-7 * (t - hits_at))
    return [a * math.sin(71 * t), a * math.sin(93 * t), 0.0]

# ---------------------------------------------------------------- dolly zoom
def dolly_zoom_fov(fov0, depth0, depth):
    """fov that keeps the subject the same size. depth = depth along the camera axis, not the straight distance"""
    return 2 * math.degrees(math.atan(math.tan(math.radians(fov0) / 2) * depth0 / depth))
def dolly_zoom_background(depth0, depth, behind):
    """how much the background, 'behind' meters past the subject, grows (>1) or shrinks (<1) on screen"""
    return depth * (depth0 + behind) / (depth0 * (depth + behind))

# ---------------------------------------------------------------- focus
def focus(mm, n, dist, sensor=43.27):
    """(near, far) in focus, in meters. Circle of confusion = diagonal / 1500. far = inf past the hyperfocal distance"""
    c, s = sensor / 1500, dist * 1000
    hf = mm + mm * mm / (n * c)
    near_ = hf * s / (hf + (s - mm)) / 1000
    far = math.inf if s - mm >= hf else hf * s / (hf - (s - mm)) / 1000
    return near_, far

# ---------------------------------------------------------------- fisheye
def fisheye(r, diag):
    """source radius for output radius r (0 center, 1 corner). diag = half diagonal of the fov, in radians"""
    return math.tan(r * diag) / math.tan(diag)
def half_diagonal(fov, aspect): return math.atan(math.tan(math.radians(fov)/2) * math.hypot(1, aspect))

# ---------------------------------------------------------------- pace
def pace(total, first, last):
    """lengths that add up to 'total', going from 'first' to 'last' by a constant ratio (speeding up = smaller last)"""
    if first <= 0 or last <= 0: raise ValueError("the length must be positive")
    n = max(1, round(total / ((first - last) / math.log(first / last) if first != last else first)))
    d = [first * (last / first) ** (i / max(1, n - 1)) for i in range(n)]
    k = total / sum(d)
    return [x * k for x in d]
def on_frame(t, fps): return round(t * fps) / fps

# ---------------------------------------------------------------- boxes (furniture, walls)
def box_in_path(a, b, mn, mx):
    """does the segment a-b go through the box? returns the fraction of the way where it enters, or None"""
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-12:
            if a[i] < mn[i] or a[i] > mx[i]: return None
            continue
        u, v = (mn[i]-a[i])/d, (mx[i]-a[i])/d
        if u > v: u, v = v, u
        t0, t1 = max(t0, u), min(t1, v)
        if t0 > t1: return None
    return t0
def box_distance(p, mn, mx): return mag([max(mn[i]-p[i], 0, p[i]-mx[i]) for i in range(3)])
def near_radius(near, fov, aspect):
    """the camera must stay this far from the wall so the near plane doesn't clip it"""
    k = math.tan(math.radians(fov) / 2)
    return near * math.sqrt(1 + k*k*(1 + aspect*aspect))

# ---------------------------------------------------------------- command line
HELP = """usage: python camera_math.py COMMAND key=value ...
  lens mm=50 [asp=0.5625]                          fov for a lens
  fov fov=30 [asp=0.5625]                          lens for a fov
  table [height=1.72] [asp=0.5625]                 distance of each shot with each lens
  frame shot=MCU [height=1.72 faces=0 px=0 py=0 pz=0 az=35 el=0 lens=85 asp=0.5625]
  dolly fov=30 begin=3 to=1.5 [behind=4]           dolly zoom: final fov and what happens to the background
  pan fov=30 [asp=0.5625 fps=30]                   fastest pan
  pace total=12 begin=3 to=0.8                     lengths that speed up
asp takes 9:16, 16:9 or a number."""

def _aspect(v):
    v = str(v)
    if ":" in v:
        a, b = v.split(":"); return float(a) / float(b)
    return float(v)

def run_cli(args):
    if not args or args[0] in ("help", "-h", "--help"):
        print(HELP); return 0
    allowed = {"lens": "mm asp", "fov": "fov asp", "table": "height asp", "frame": "height px py pz faces shot az el lens asp", "dolly": "begin to fov behind", "pan": "fov asp fps", "pace": "total begin to"}
    o = {{"azimuth": "az", "elevation": "el", "aspect": "asp"}.get(k, k): v for k, _, v in (a.partition("=") for a in args[1:])}
    bad = [k for k in o if k not in allowed.get(args[0], "").split()]
    if args[0] in allowed and bad:
        print(f"{args[0]} does not know {', '.join(bad)}. Valid: {allowed[args[0]].replace(' ', ', ')}"); return 2
    asp = _aspect(o.get("asp", VERTICAL)); f = lambda k, d: float(o.get(k, d))
    c = args[0]
    if c == "lens":
        v = lens_to_fov(f("mm", 50), asp)
        print(f"Camera3D.fov = {v:.1f}   (horizontal {fov_horizontal(v, asp):.1f})   CameraAttributesPhysical would give {fov_physical(f('mm', 50)):.1f}")
    elif c == "fov":
        print(f"lens = {fov_to_lens(f('fov', 30), asp):.0f} mm")
    elif c == "table":
        p = {"height": f("height", 1.72), "foot": [0, 0, 0], "faces": 0}
        lenses = [18, 24, 35, 50, 85, 135]
        print("meters from the camera to the eyes | " + " | ".join(f"{m} mm (fov {lens_to_fov(m, asp):.0f})" for m in lenses))
        for n in SHOTS:
            d = []
            for m in lenses:
                try: d.append(f"{mag(sub(frame(p, n, 0, 0, m, asp)['pos'], mark(p, 'eyes'))):.2f}")
                except ValueError: d.append("-")
            print(f"{n:4} | " + " | ".join(d))
    elif c == "frame":
        p = {"height": f("height", 1.72), "foot": [f("px", 0), f("py", 0), f("pz", 0)], "faces": f("faces", 0)}
        cam = frame(p, o.get("shot", "MCU"), f("az", 35), f("el", 0), f("lens", 0) or None, asp)
        print(json.dumps({k: ([round(x, 4) for x in v] if isinstance(v, list) else round(v, 3)) for k, v in cam.items()}))
    elif c == "dolly":
        a, b = f("begin", 3), f("to", 1.5)
        print(f"fov goes from {f('fov', 30):.1f} to {dolly_zoom_fov(f('fov', 30), a, b):.1f}; the background {f('behind', 4):g} m behind becomes {dolly_zoom_background(a, b, f('behind', 4)):.2f}x the size")
    elif c == "pan":
        h = fov_horizontal(f("fov", 30), asp); T = 7 * 24 / f("fps", 30)
        print(f"up to {h / T:.1f} degrees/s in a pan with nobody to follow (the {h:.1f} degree frame goes by in {T:.1f} s)")
    elif c == "pace":
        print(" ".join(f"{x:.2f}" for x in pace(f("total", 12), f("begin", 3), f("to", .8))))
    else:
        print(HELP); return 2
    return 0

if __name__ == "__main__":
    sys.exit(run_cli(sys.argv[1:]))
