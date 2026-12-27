"""Checks the shot list of a scene before you record it.

  python check_scene.py scene.json            table with PASS, FAIL, WARN, ON PURPOSE
  python check_scene.py scene.json --all      also shows what passed
  python check_scene.py scene.json --cameras  writes the camera of each shot (pos, target, roll, fov)
  python check_scene.py scene.json --bake out.json   the same scene with 'two' and 'closer' turned into plain cameras, which is what Godot reads

FAIL: breaks the math or a rule of continuity. Fix it, or declare the intent and the why in the shot.
WARN: a limit of taste. Look at the picture and decide.
Exits with code 1 if there is a FAIL. File format: example_scene.json and references/math.md.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as K

# Limits. [math] comes from geometry or a standard; [craft] is a known rule of film; [taste] is a house number: change it to yours.
L = {
    "angle_30": 30.0,        # [craft] the 30 degree rule
    "size_30": 1.4,        # [taste] or the subject changes size by at least this much
    "head": 0.25,           # [math] closer to the face than this and the camera goes into the hair
    "neutral": 10.0,           # [taste] up to this far from the line the camera is neutral and has no side
    "cut": 0.06,            # [taste] accepted error between where the body is cut and the shot you asked for
    "joint": 0.03,            # [taste] least distance from the edge to a joint, in statures
    "air_min": 0.02, "air_max": 0.18,   # [taste] air above the head, as a fraction of the frame
    "look": 0.47,            # [craft] half the frame in front of the face; 3% to spare because people breathe and sway
    "jerk": 0.35,           # [taste] largest jump in speed between two frames, as a fraction of the peak
    "pan_s": 7.0 * 24,        # [craft] frames for a whole picture to go by (7 s at 24 fps)
    "face": 1.15,            # [taste] how much the nose grows relative to the ear
    "eye_travel": 0.35,       # [taste] jump of the point of interest at the cut, in frame heights
    "sound_db": 6.0,            # [taste] jump in volume at the cut when the camera is the listener
    "sound_early": 0.045, "sound_late": 0.125,   # [standard] ITU-R BT.1359, the limit of what people notice
    "flash": 3,               # [standard] WCAG 2.3.1, flashes in 1 second
    "hold": 1.8,            # [taste] a shot that holds: times the median of the scene
    "roll_min": 4.0, "roll_max": 25.0,  # [taste] dutch angle
    "hit_min": 0.10, "hit_max": 0.40,          # [taste] how long a snap zoom lasts
    "reply_min": 0.10, "reply_max": 0.50,    # [taste] silence between one person's line and the other's reply: almost at once, with the short delay of someone thinking
}
# area clear of the buttons and text of Shorts, Reels and TikTok, as a fraction of the frame (third-party measurements, Dec 2026)
SAFE_ZONE = {"left": 0.056, "right": 0.111, "top": 0.11, "base": 0.17}
INTENTS = {"cross_axis", "jump_cut", "reversed_lead", "distort", "dutch", "shock", "whip",
             "hidden", "hold", "free_frame", "sound_jump"}


CURVES = {"constant", "smooth", "smoother", "proportional"}
KEYS = {"id", "start", "end", "subject", "shot", "camera", "to", "curve", "shot_to", "lock_size", "move", "people", "people_to", "axis", "intent", "why", "samples"}
CAMERA_KEYS = {"frame": {"person", "shot", "azimuth", "elevation", "lens", "x", "y"}, "zoom": {"person", "shot", "x", "y"}, "two": {"people", "azimuth", "elevation", "side", "lens", "room"}}


def validate(d):
    """a wrong name must not go by in silence. A key that starts with _ is a note"""
    folk, seen = d.get("people", {}), set()
    if not d.get("shots"): raise SystemExit("the scene has no shots")
    def stop(where_, text_): raise SystemExit(f"{where_}: {text_}")
    def only_keys(where_, o, allowed):
        bad = [k for k in o if k not in allowed and not k.startswith("_")]
        if bad: stop(where_, f"I don't know {', '.join(bad)}. Valid: {', '.join(sorted(allowed))}")
    def known(where_, n):
        if n is not None and n not in folk: stop(where_, f"'{n}' is not in 'people' ({', '.join(folk) or 'empty'})")
    def size_of(where_, n):
        if n and n not in K.SHOTS: stop(where_, f"I don't know the shot '{n}'. Valid: {', '.join(K.SHOTS)}")
    for n in d.get("axis") or []: known("axis", n)
    for p in d["shots"]:
        i = p.get("id"); where_ = f"shot {i}"
        if not isinstance(i, str) or not re.fullmatch(r"[\w-]+", i): stop(where_, "the id is text with only letters, numbers, - and _, because it becomes a file name")
        if i in seen: stop(where_, "the id is repeated, and one picture would overwrite the other")
        seen.add(i); only_keys(where_, p, KEYS)
        if not ("start" in p and "end" in p and p["end"] > p["start"]): stop(where_, f"'end' must come after 'start' ({p.get('start')} to {p.get('end')})")
        if p.get("curve", "constant") not in CURVES: stop(where_, f"I don't know the curve '{p['curve']}'. Valid: {', '.join(sorted(CURVES))}")
        if "camera" not in p and "samples" not in p: stop(where_, "missing 'camera'")
        for n in [p.get("subject"), *p.get("people", {}), *p.get("people_to", {}), *(p.get("axis") or [])]: known(where_, n)
        for k in ("shot", "shot_to"): size_of(where_, p.get(k))
        for which, c in ((k, p[k]) for k in ("camera", "to") if k in p):
            kind = next((k for k in CAMERA_KEYS if k in c), None)
            only_keys(where_, c, {kind, "roll"} if kind else {"closer", "pos", "target", "roll", "fov", "lens"})
            if "closer" in c:
                only_keys(where_, c, {"closer", "roll"})
                if which == "camera": stop(where_, "'closer' only exists in 'to'. It starts from where the starting camera is")
                if not isinstance(c["closer"], (int, float)): stop(where_, "'closer' is a number, like 1.1")
                if p.get("subject") is None: stop(where_, "'closer' needs a subject to get closer to")
                continue
            if kind == "two":
                e = c["two"]; only_keys(where_, e, CAMERA_KEYS["two"]); two = e.get("people")
                if not isinstance(two, list) or len(two) != 2 or two[0] == two[1]: stop(where_, "'two' asks for 'people': [\"one\", \"other\"]")
                for n in two: known(where_, n)
                continue
            if not kind:
                missing = [k for k in ("pos", "target") if k not in c] + (["fov or lens"] if which == "camera" and not {"fov", "lens"} & set(c) else [])
                if missing: stop(where_, f"in '{which}' missing: {', '.join(missing)}")
                continue
            e = c[kind]; only_keys(where_, e, CAMERA_KEYS[kind]); known(where_, e.get("person")); size_of(where_, e.get("shot"))
            if not e.get("person", p.get("subject")): stop(where_, f"'{kind}' without a person: the shot has no subject")
            if not e.get("shot", p.get("shot")): stop(where_, f"'{kind}' without a shot size: say MS, CU...")


class Scene:
    def __init__(self, d):
        validate(d)
        self.d, self.fps = d, d.get("fps", 30)
        self.asp = K._aspect(d.get("aspect", "9:16"))
        self.boxes, self.near = d.get("boxes", []), d.get("near", 0.05)
        self.rows = []
        self.shots = []
        for p in d["shots"]:
            try: self.shots.append(self._shot(p))
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError) as err: raise SystemExit(f"shot {p['id']}: {err if isinstance(err, ValueError) else type(err).__name__ + ' in ' + str(err)}")

    def _camera(self, c, people, p, before=None, c0=None):
        """before and c0: the people and the camera at the start of the shot, when this is the camera at the end"""
        if "closer" in c:
            return {**(cam := K.closer(before[p["subject"]] if before else people[p["subject"]], c0, c["closer"], self.asp)), "roll": c.get("roll", cam["roll"])}
        if "two" in c:
            e = dict(c["two"]); a, b = e.pop("people")
            return {**K.frame_two(people[a], people[b], aspect=self.asp, **e), "roll": c.get("roll", 0.0)}
        if "frame" in c or "zoom" in c:
            e = dict(c.get("frame", c.get("zoom")))
            who = e.pop("person", p.get("subject")); shot = e.pop("shot", p.get("shot"))
            if "zoom" in c:
                if c0 is None: raise ValueError("zoom only exists in 'to'. It starts from where the starting camera is")
                cam = K.zoom(people[who], shot, c0["pos"], self.asp, **e)
            else:
                if before: e["azimuth"] = e.get("azimuth", 35.0) + before[who].get("faces", 0) - people[who].get("faces", 0)     # someone turning their face mid shot doesn't drag the camera along
                cam = K.frame(people[who], shot, aspect=self.asp, **e)
            return {**cam, "roll": c.get("roll", c0["roll"] if c0 else 0.0)}
        fov = c["fov"] if "fov" in c else K.lens_to_fov(c["lens"], self.asp) if "lens" in c else c0["fov"]
        return {"pos": c["pos"], "target": c["target"], "roll": c.get("roll", c0["roll"] if c0 else 0.0), "fov": fov}

    def _shot(self, p):
        """returns the shot with 'q': a list of (t, camera, people), one per frame"""
        for i in p.get("intent", []):
            if i not in INTENTS:
                raise SystemExit(f"shot {p['id']}: unknown intent '{i}'. Use: {', '.join(sorted(INTENTS))}")
        if p.get("intent") and not p.get("why"):
            raise SystemExit(f"shot {p['id']}: has an intent and no 'why'")
        if "samples" in p:                 # measured in Godot
            q = [(a["t"], {**a["camera"], "roll": a["camera"].get("roll", 0.0)}, {**self.d.get("people", {}), **{n: {**self.d.get("people", {}).get(n, {}), **v} for n, v in a.get("people", {}).items()}}) for a in p["samples"]]
            return {**p, "q": q}
        joint = lambda extra: {n: {**v, **p.get("people", {}).get(n, {}), **extra.get(n, {})} for n, v in self.d.get("people", {}).items()}
        start, end = joint({}), joint(p.get("people_to", {}))
        n = max(2, round((p["end"] - p["start"]) * self.fps))
        midway = lambda u: {k: {**v, "foot": [a + (b - a) * u for a, b in zip(v["foot"], end[k]["foot"])], "faces": K.turn(v.get("faces", 0), end[k].get("faces", 0), u)} for k, v in start.items()}
        m0, m1 = p.get("move", [p["start"], p["end"] - 1 / self.fps])      # the camera only moves between these two moments; the people, for the whole shot
        if "move" in p and not p["start"] <= m0 < m1 <= p["end"]: raise SystemExit(f"shot {p['id']}: 'move' must fit between {p['start']} and {p['end']}")
        c0 = self._camera(p["camera"], start, p)
        c1 = self._camera(p["to"], midway(K.clamp((m1 - p["start"]) * self.fps / (n - 1), 0, 1)), p, start, c0) if "to" in p else c0
        q = []
        for i in range(n):
            ppl = midway(i / (n - 1))
            u = K.clamp((i / self.fps - (m0 - p["start"])) / (m1 - m0), 0, 1) if "move" in p else i / (n - 1)
            curve = p.get("curve", "constant")
            w = {"constant": u, "smooth": K.smooth(u), "smoother": K.smoother(u)}.get(curve, u)
            if curve == "proportional":
                o = K.mark(start[p["subject"]], "eyes")
                d0, d1 = K.mag(K.sub(c0["pos"], o)), K.mag(K.sub(c1["pos"], o))
                w = (d0 - K.approach(d0, d1, u)) / (d0 - d1) if abs(d0 - d1) > 1e-6 else u
            mix = lambda a, b: [x + (y - x) * w for x, y in zip(a, b)]
            pos = mix(c0["pos"], c1["pos"])
            faces = K.norm(mix(K.norm(K.sub(c0["target"], c0["pos"])), K.norm(K.sub(c1["target"], c1["pos"]))))
            cam = {"pos": pos, "target": K.vadd(pos, faces), "roll": c0["roll"] + (c1["roll"] - c0["roll"]) * w, "fov": c0["fov"] + (c1["fov"] - c0["fov"]) * w}
            if p.get("lock_size"):      # dolly zoom
                depth = lambda c, folk: K.dot(K.sub(K.mark(folk[p["subject"]], "eyes"), c["pos"]), K.norm(K.sub(c["target"], c["pos"])))
                if depth(cam, ppl) < 0.1: raise ValueError(f"at {p['start'] + i / self.fps:.2f} s the dolly zoom goes past the face. Shorten the camera path")
                cam["fov"] = K.dolly_zoom_fov(c0["fov"], depth(c0, start), depth(cam, ppl))
            q.append((p["start"] + i / self.fps, cam, ppl))
        return {**p, "q": q}

    # ------------------------------------------------------------ log
    def put(self, where_, test_name, ok, value, limit, intent=None, shot=None, kind="FAIL"):
        s = "PASS" if ok else kind
        if not ok and intent and shot and intent in shot.get("intent", []):
            s = "ON PURPOSE"
        self.rows.append((s, where_, test_name, value, limit))

    def inside(self, p, cam):
        return K.project(p, cam, self.asp)

    # ------------------------------------------------------------ one shot
    def check_shot(self, p):
        i, (t0, cam, ppl) = p["id"], p["q"][0]
        dur = p["end"] - p["start"]
        for k in ("start", "end"):
            self.put(i, f"{k} lands on a frame", abs(p[k] * self.fps - round(p[k] * self.fps)) < 0.02, f"{p[k]:.3f} s", f"multiple of 1/{self.fps}")
        low = min(c["pos"][1] for _, c, _p in p["q"]) - self.d.get("floor", 0)
        self.put(i, "camera above the floor", low >= 0.03, f"{low:.2f} m", ">= 0.03 m")
        for b in self.boxes:
            worst = min((K.box_distance(c["pos"], b["min"], b["max"]) - K.near_radius(self.near, c["fov"], self.asp) for _, c, _p in p["q"]))
            self.put(i, f"camera outside {b['name']}", worst >= 0, f"clearance {worst*100:.0f} cm", ">= 0")
        roll = max((abs(c["roll"]) for _, c, _p in p["q"]))
        if roll > 0.5:
            self.put(i, "tilted camera has a reason", "dutch" in p.get("intent", []), f"{roll:.0f} degrees", "intent dutch")
            self.put(i, "tilt shows without tipping over", L["roll_min"] <= roll <= L["roll_max"], f"{roll:.0f} degrees", f"{L['roll_min']:.0f} to {L['roll_max']:.0f}", kind="WARN")
        for name, q in (("at the start", p["q"][0]), ("at the end", p["q"][-1])):
            if name == "at the end" and p["q"][0][1:] == q[1:]: continue
            if p.get("subject") in ppl: self.check_picture(p, name, *q[1:])
            self.check_the_others(p, name, *q[1:])
        if p.get("subject") in ppl:
            eyes = [(t, c, K.mark(pp[p["subject"]], "eyes")) for t, c, pp in p["q"]]
            if "free_frame" not in p.get("intent", []):
                out_ = [t for t, c, o in eyes if not self.on_frame(self.inside(o, c))]
                self.put(i, "eyes in frame for the whole shot", not out_, f"out in {len(out_)} of {len(eyes)} frames, from {out_[0]:.2f} s" if out_ else "yes", "every frame")
            near_, when = min((K.mag(K.sub(c["pos"], o)), t) for t, c, o in eyes)
            self.put(i, "camera outside the head", near_ >= L["head"], f"{near_:.2f} m from the face at {when:.2f} s", f">= {L['head']} m")
            blocked = {}
            for t, c, pp in p["q"]:
                o = K.mark(pp[p["subject"]], "eyes")
                for b in self.boxes + self.bodies(pp, p["subject"]):
                    if K.box_in_path(c["pos"], o, b["min"], b["max"]) is not None: blocked[b["name"]] = blocked.get(b["name"], 0) + 1
            worst = max(blocked.values(), default=0) / len(p["q"])
            self.put(i, "nothing in front of the eyes", worst == 0, ("free" if not blocked else f"{', '.join(blocked)} in {worst*100:.0f}% of the shot"), "free", "hidden", p)
        for name, q in (("at the start", p["q"][0]), ("at the end", p["q"][-1])):
            if name == "at the end" and p["q"][0][1:] == q[1:]: continue
            self.check_furniture(p, name, *q[1:])
        self.check_movement(p, dur)

    def check_the_others(self, p, name, cam, ppl):
        """whoever is not the subject shows whole from side to side, or not at all: a foot or half a shoulder at the edge looks like a mistake"""
        for n, v in ppl.items():
            if n == p.get("subject"): continue
            h, m, side, forward, xs = v["height"], K.marks_of(v), K.heading(v.get("faces", 0) + 90), K.heading(v.get("faces", 0)), []
            j = v.get("joints"); at_ = lambda s, up, l, f=0: [v["foot"][i] + side[i]*l*s*h + forward[i]*f*h + (up*h if i == 1 else 0) for i in range(3)]
            for k, s in enumerate((1, -1)):          # each side of the body, head to foot, in consecutive points: up close, only a piece of it falls in the frame
                strokes = [[at_(s, m["top"], 0, m["forward"]), at_(s, m["eyes"], m["half_head"], m["forward"]), at_(s, .80, .13)]]
                if j: strokes += [[at_(s, .80, .13), j["elbow"][k], j["wrist"][k]], [at_(s, .80, .13), j["knee"][k], j["ankle"][k], j["toe"][k]]]
                else: strokes += [[at_(s, .80, .13), at_(s, .53, .13, .03), at_(s, .28, .06, .03), at_(s, .01, .06, -.04), at_(s, .01, .06, .13)]]
                for r in strokes:
                    for a, b in zip(r, r[1:]):
                        for u in range(11):
                            q = self.inside([x + (y - x) * u / 10 for x, y in zip(a, b)], cam)
                            if q and 0 <= q[1] <= 1: xs.append(q[0])
            if not xs or max(xs) <= 0 or min(xs) >= 1: continue
            self.put(p["id"], f"{n} whole in frame or out of it {name}", min(xs) >= -.01 and max(xs) <= 1.01, f"x from {min(xs):.2f} to {max(xs):.2f}", "0 to 1, or nothing", kind="WARN")

    def check_furniture(self, p, name, cam, ppl):
        """furniture between the camera and the body, for everyone in the picture. The eyes of the subject have a test of their own, and a harder one"""
        for n, v in ppl.items():
            seen, hidden = 0, {}
            for up in (("eyes", "head", "chest", "waist", "knee") if n != p.get("subject") else ("chest", "waist")):
                o = K.mark(v, up); q = self.inside(o, cam)
                if not self.on_frame(q): continue
                seen += 1
                for b in self.boxes:
                    if K.box_in_path(cam["pos"], o, b["min"], b["max"]) is not None: hidden.setdefault(b["name"], []).append(up); break
            if seen: self.put(p["id"], f"furniture doesn't cover {n} {name}", not hidden, "; ".join(f"{k} over {', '.join(w)}" for k, w in hidden.items()) or "free", "free", "hidden", p, kind="WARN")

    def bodies(self, ppl, except_):
        """the other people, as boxes 40 cm wide"""
        return [{"name": n, "min": [v["foot"][0]-.2, v["foot"][1], v["foot"][2]-.2], "max": [v["foot"][0]+.2, v["foot"][1]+v["height"]*K.marks_of(v)["top"], v["foot"][2]+.2]}
                for n, v in ppl.items() if n != except_]

    def on_frame(self, o): return o is not None and 0 <= o[0] <= 1 and 0 <= o[1] <= 1

    def check_picture(self, p, name, cam, ppl):
        i, a = p["id"], ppl[p["subject"]]
        free = "free_frame" in p.get("intent", [])
        o = self.inside(K.mark(a, "eyes"), cam)
        ok = self.on_frame(o)
        self.put(i, f"eyes in frame {name}", ok, "out" if not ok else f"x {o[0]:.2f}  y {o[1]:.2f}", "inside", "free_frame", p)
        if not ok or free: return
        z = SAFE_ZONE if self.asp <= 1 else {"left": .05, "right": .05, "top": .05, "base": .05}
        self.put(i, f"face clear of the buttons {name}", z["left"] <= o[0] <= 1 - z["right"] and z["top"] <= o[1] <= 1 - z["base"], f"x {o[0]:.2f}  y {o[1]:.2f}", f"x {z['left']:.2f}-{1-z['right']:.2f}  y {z['top']:.2f}-{1-z['base']:.2f}", kind="WARN")
        # where the bottom edge cuts the body
        # in a move, the declared shot is the one at the start; "shot_to" is the one at the end
        target = p.get("shot")
        if name == "at the end": target = p.get("shot_to", target if "to" not in p or p.get("lock_size") else None)
        cut, on_face = None, True if target and K.SHOTS[target][0] > .82 else None        # in a tight close-up the edge goes across the front of the face, not across the neck behind it
        for k in range(-80, 101):
            if K.lowest(K.cut_points(a, k / 100, on_face), cam, self.asp) <= 1.0: cut = k / 100; break
        if cut is None: return
        if target:
            asked = K.SHOTS[target][0]      # a wide shot may be wider than the table's, never tighter
            if target == "WS": self.put(i, f"really a WS {name}", cut <= asked + 3 * L["cut"], f"cuts at {cut:.2f}", f"up to {asked + 3 * L['cut']:.2f}")
            elif target == "FS" and "feet" in a: self.put(i, f"really a FS {name}", asked - L["cut"] <= cut <= 0, f"cuts at {cut:.2f}" + (", foot out of frame" if cut > 0 else ""), f"{asked - L['cut']:.2f} to 0")
            else: self.put(i, f"really a {target} {name}", abs(cut - asked) <= L["cut"], f"cuts at {cut:.2f}", f"{asked:.2f} +- {L['cut']:.2f}")
        if 0 < cut < 0.84 and not on_face:
            marks = K.marks_of(a)
            far = {n: abs(marks[n] - cut) for n in K.JOINTS}
            if "joints" in a:       # measured in Godot: good for seated, walking and raised arms
                far = {"chin": far["chin"]}
                for n, points in a["joints"].items():
                    for z in (self.inside(v, cam) for v in points):
                        if z and 0 <= z[0] <= 1: far[n] = min(far.get(n, 9), abs(z[1] - 1) * K.visible_height(cam["fov"], z[2]) / a["height"])
            j = min(far, key=far.get)
            self.put(i, f"edge away from joints {name}", far[j] >= L["joint"], f"{j} to {far[j]:.2f}", f">= {L['joint']}", kind="WARN")
        top = self.inside(K.mark(a, "top"), cam)
        if top and target and K.SHOTS[target][0] < .77 and cut > -0.2:       # from the close-up in, cropping the hair is normal
            self.put(i, f"air above the head {name}", L["air_min"] <= top[1] <= L["air_max"], f"{top[1]*100:.0f}%", f"{L['air_min']*100:.0f} to {L['air_max']*100:.0f}%", kind="WARN")
        if cut < 0.80:
            side = K.scale(K.look_basis(cam["pos"], cam["target"])[0], K.marks_of(a)["half_head"] * a["height"])
            e, d = (self.inside(f(K.mark(a, "head"), side), cam)[0] for f in (K.sub, K.vadd))
            self.put(i, f"whole head in frame {name}", e >= 0 and d <= 1, f"from {e:.2f} to {d:.2f}", "0 to 1", "free_frame", p, kind="WARN")
        s = self.look_on_screen(a, cam)
        if abs(s) > 0.17 and top:
            m = self.inside(K.mark(a, "head"), cam)[0]
            forward = 1 - m if s > 0 else m
            self.put(i, f"room on the looking side {name}", forward >= L["look"], f"{forward*100:.0f}% in front", ">= 50%, with 3 to spare", "reversed_lead", p)
        if 0.55 <= cut < 0.88:
            d = K.mag(K.sub(cam["pos"], K.mark(a, "eyes"))); r = (d + 0.12) / d
            self.put(i, f"face not distorted {name}", r <= L["face"], f"{r:.2f}x at {d:.2f} m", f"<= {L['face']}x", "distort", p, kind="WARN")

    def look_on_screen(self, a, cam):
        """-1 looks to the left of the screen, +1 to the right, 0 from the front or from behind"""
        return K.dot(K.heading(a.get("faces", 0)), K.look_basis(cam["pos"], cam["target"], cam["roll"])[0])

    def check_movement(self, p, dur):
        i, q = p["id"], p["q"]
        if len(q) < 4: return
        fast = bool({"shock", "whip"} & set(p.get("intent", [])))
        if "shock" in p.get("intent", []) and "to" in p:
            m0, m1 = p.get("move", [p["start"], p["end"]])
            self.put(i, "the camera hit is quick", L["hit_min"] <= m1 - m0 <= L["hit_max"], f"{m1 - m0:.2f} s", f"{L['hit_min']} to {L['hit_max']} s: use 'move'", kind="WARN")
        dt = [q[k+1][0] - q[k][0] for k in range(len(q) - 1)]
        dirs = [K.norm(K.sub(c["target"], c["pos"])) for _, c, _p in q]
        speed = [K.scale(K.sub(q[k+1][1]["pos"], q[k][1]["pos"]), 1/dt[k]) for k in range(len(dt))]
        ang = [K.scale(K.sub(dirs[k+1], dirs[k]), 57.2958/dt[k]) for k in range(len(dt))]
        lens = [[57.2958 * math.log(math.tan(math.radians(q[k+1][1]["fov"])/2) / math.tan(math.radians(q[k][1]["fov"])/2)) / dt[k], 0, 0] for k in range(len(dt))]
        for name, v, least in (("moves", speed, 0.05), ("yaw", ang, 1.0), ("zoom", lens, 1.0)):
            peak = max(map(K.mag, v))
            if peak < least: continue
            jump = max(K.mag(K.sub(v[k+1], v[k])) for k in range(len(v) - 1)) / peak
            if not fast:
                self.put(i, f"camera {name} without a jerk", jump <= L["jerk"], f"jump {jump:.2f}", f"<= {L['jerk']}")
        # pan: only counts if nobody stays still on screen
        peak = sum(map(K.mag, ang)) / len(ang)
        pinned = False
        if p.get("subject") in q[0][2]:
            a, b = (self.inside(K.mark(q[k][2][p["subject"]], "eyes"), q[k][1]) for k in (0, -1))
            pinned = bool(a and b and math.hypot((a[0]-b[0])*self.asp, a[1]-b[1]) < 0.1)
        if peak > 1 and not pinned and not fast:
            h = K.fov_horizontal(q[0][1]["fov"], self.asp); lim = h / (L["pan_s"] / self.fps)
            self.put(i, "pan without strobing", peak <= lim, f"{peak:.1f} degrees/s", f"<= {lim:.1f}", kind="WARN")
        if "hold" in p.get("intent", []):
            m = sorted(x["end"] - x["start"] for x in self.shots if x["id"] != i)
            if m: m = m[len(m)//2]; self.put(i, "holds longer than the others", dur >= L["hold"] * m, f"{dur:.1f} s", f">= {L['hold']} x {m:.1f} s")

    # ------------------------------------------------------------ two shots
    def check_cut(self, a, b):
        where_ = f"{a['id']}>{b['id']}"
        self.put(where_, "one shot meets the next", abs(a["end"] - b["start"]) < 1e-6, f"{a['end']:.3f} and {b['start']:.3f}", "equal")
        (_, ca, pa), (_, cb, pb) = a["q"][-1], b["q"][0]
        axis = b.get("axis", self.d.get("axis"))
        free = lambda p: not axis or p.get("axis", self.d.get("axis")) != axis
        if axis and not free(a):
            la, lb = (K.axis_side(pp[axis[0]]["foot"], pp[axis[1]]["foot"], c["pos"]) for pp, c in ((pa, ca), (pb, cb)))
            neutral = min(abs(la), abs(lb)) < L["neutral"]
            self.put(where_, "same side of the line (180)", neutral or la * lb > 0, f"{la:+.0f} and {lb:+.0f} degrees" + (" (neutral)" if neutral else ""), "same sign", "cross_axis", b)
            sa, sb = a.get("subject"), b.get("subject")
            if sa != sb and {sa, sb} == set(axis) and self.face_each_other(pb, *axis):
                x, y = self.look_on_screen(pa[sa], ca), self.look_on_screen(pb[sb], cb)
                self.put(where_, "one looks one way, the other answers", x * y < 0 or min(abs(x), abs(y)) < .17, f"{x:+.2f} and {y:+.2f}", "opposite signs", "cross_axis", b)
        s = b.get("subject")
        if s and s == a.get("subject") and s in pb:
            o = K.mark(pb[s], "eyes")
            g = K.angle_between_cameras(ca["pos"], cb["pos"], o)
            mag = [K.visible_height(c["fov"], K.dot(K.sub(o, c["pos"]), K.norm(K.sub(c["target"], c["pos"])))) for c in (ca, cb)]
            r = max(mag) / max(1e-6, min(mag)) if min(mag) > 0 else 99
            self.put(where_, "the shot really changes (30)", g >= L["angle_30"] or r >= L["size_30"], f"{g:.0f} degrees, {r:.2f}x", f">= {L['angle_30']:.0f} degrees or {L['size_30']}x", "jump_cut", b)
        if a.get("subject") in pa and s in pb:
            x, y = self.inside(K.mark(pa[a["subject"]], "eyes"), ca), self.inside(K.mark(pb[s], "eyes"), cb)
            if x and y:
                d = math.hypot((x[0]-y[0]) * self.asp, x[1]-y[1])
                self.put(where_, "the viewer's eye doesn't hunt", d <= L["eye_travel"], f"{d:.2f}", f"<= {L['eye_travel']}", kind="WARN")
        self.check_sound_at_cut(a, b, where_, ca, cb)

    def face_each_other(self, ppl, x, y):
        d = K.sub(ppl[y]["foot"], ppl[x]["foot"])
        return K.dot(K.heading(ppl[x].get("faces", 0)), d) > 0 and K.dot(K.heading(ppl[y].get("faces", 0)), d) < 0

    def check_sound_at_cut(self, a, b, where_, ca, cb):
        t = b["start"]
        for f in self.d.get("dialogue", []):
            if f["start"] < t - 0.02 and f["end"] > t + 0.02:
                if f["who"] == b.get("subject") and a.get("subject") != f["who"]:
                    self.put(where_, "J-cut: the voice arrives first", t - f["start"] <= 1.5, f"{t-f['start']:.2f} s", "up to 1.5 s", kind="WARN")
                elif f["who"] == a.get("subject") and b.get("subject") != f["who"]:
                    self.put(where_, "L-cut: the voice goes on over the reaction", f["end"] - t <= 2.5, f"{f['end']-t:.2f} s", "up to 2.5 s", kind="WARN")
        if self.d.get("listener", "camera") != "camera": return
        for s in self.d.get("sounds", []):
            if not (s.get("start", 0) < t < s.get("end", 1e9)): continue
            da, db = (max(0.1, K.mag(K.sub(s["pos"], c["pos"]))) for c in (ca, cb))
            db_ = 20 * math.log10(da / db)
            self.put(where_, f"sound '{s['name']}' does not jump in volume", abs(db_) <= L["sound_db"], f"{db_:+.0f} dB", f"up to {L['sound_db']:.0f} dB", "sound_jump", b, kind="WARN")
            if min(da, db) <= 0.1: continue          # right on top of the listener a sound has no side
            la, lb = (K.dot(K.norm(K.sub(s["pos"], c["pos"])), K.look_basis(c["pos"], c["target"])[0]) for c in (ca, cb))
            self.put(where_, f"sound '{s['name']}' does not switch sides", la * lb > 0 or min(abs(la), abs(lb)) < .2, f"{la:+.2f} and {lb:+.2f}", "same sign", "sound_jump", b, kind="WARN")

    # ------------------------------------------------------------ the whole scene
    def check_scene(self):
        self.put("scene", "starts at 0", abs(self.shots[0]["start"]) < 1e-6, f"{self.shots[0]['start']:.2f} s", "0: before that, the first shot's camera stays on", kind="WARN")
        image_t = [p["start"] for p in self.shots[1:]] + [p["move"][0] for p in self.shots if "move" in p] + [g[0] for g in self.d.get("hits", [])]
        dialogue = sorted(self.d.get("dialogue", []), key=lambda f: f["start"])
        for a, b in zip(dialogue, dialogue[1:]):
            if a["who"] == b["who"] or b.get("pause"): continue      # "pause": the reason for a silence the scene asks for
            d = b["start"] - a["end"]
            self.put("scene", f"{b['who']} replies almost at once", L["reply_min"] <= round(d, 3) <= L["reply_max"], f"{d:.2f} s later, at {b['start']:.2f} s", f"{L['reply_min']} to {L['reply_max']} s", kind="WARN")
        for k in self.d.get("peaks", []):
            k = k["t"] if isinstance(k, dict) else k
            d = min((k - t for t in image_t), key=abs, default=99)
            self.put("scene", f"sound peak at {k:.2f} s matches the picture", -L["sound_early"] <= d <= L["sound_late"], f"{d*1000:+.0f} ms", "-45 to +125 ms")
        t = sorted(self.d.get("flickers", []))
        if t:
            worst = max(sum(1 for y in t if x <= y < x + 1) for x in t)
            self.put("scene", "safe light flicker", worst <= L["flash"], f"{worst} in 1 s", f"<= {L['flash']}")

    def cameras(self):
        """the camera of each shot, with the target on the subject and not one meter ahead of the lens. 'to' only when it moves"""
        def plain(cam, ppl, who):
            d = K.norm(K.sub(cam["target"], cam["pos"]))
            o = K.mark(ppl[who], "eyes") if who in ppl else None
            far = max(.5, K.dot(K.sub(o, cam["pos"]), d)) if o else K.mag(K.sub(cam["target"], cam["pos"]))
            return {"pos": [round(x, 4) for x in cam["pos"]], "target": [round(x, 4) for x in K.vadd(cam["pos"], K.scale(d, far))], "roll": round(cam["roll"], 3), "fov": round(cam["fov"], 3)}
        out = []
        for p in self.shots:
            a, b = (plain(p["q"][k][1], p["q"][k][2], p.get("subject")) for k in (0, -1))
            out.append({"id": p["id"], "start": p["start"], "end": p["end"], "camera": a, **({"to": b} if a != b else {})})
        return out

    def bake(self):
        """the file as written, with only 'two' and 'closer' replaced"""
        d = json.loads(json.dumps(self.d))
        for p, s in zip(d["shots"], self.shots):
            if "camera" not in p or not ("two" in p["camera"] or "closer" in p.get("to", {})): continue
            cam = lambda k: {x: s["q"][k][1][x] for x in ("pos", "target", "roll", "fov")}
            if "two" in p["camera"]: p["camera"] = cam(0)
            if "closer" in p.get("to", {}): p["to"] = cam(-1)
        return d

    def run(self):
        def attempt(where_, f, *a):
            """impossible math becomes a FAIL with the shot's name, and the rest of the report still comes out"""
            try: f(*a)
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError) as err: self.put(where_, "can be checked", False, f"{type(err).__name__}: {err}", "no math error")
        for p in self.shots: attempt(p["id"], self.check_shot, p)
        for a, b in zip(self.shots, self.shots[1:]): attempt(f"{a['id']}>{b['id']}", self.check_cut, a, b)
        attempt("scene", self.check_scene)
        return self.rows


def run_cli(args):
    if not args or args[0].startswith("-"):
        print(__doc__); return 2
    c = Scene(json.loads(Path(args[0]).read_text(encoding="utf-8-sig")))
    if "--cameras" in args:
        print(json.dumps(c.cameras(), indent=1)); return 0
    if "--bake" in args:
        out = args[args.index("--bake") + 1:]
        if not out: print("--bake needs the name of the new file"); return 2
        if Path(out[0]).resolve() == Path(args[0]).resolve(): print("--bake writes another file, so you keep the scene you can edit"); return 2
        Path(out[0]).write_text(json.dumps(c.bake(), indent=1, ensure_ascii=False), encoding="utf-8"); print(f"wrote {out[0]}. This only writes: run the check on it, or on the first file, to see the results"); return 0
    rows = c.run()
    tally = {s: sum(1 for x in rows if x[0] == s) for s in ("PASS", "FAIL", "WARN", "ON PURPOSE")}
    shown = [x for x in rows if "--all" in args or x[0] != "PASS"]
    for s, where_, test_name, value, limit in shown:
        print(f"{s:12} {where_:9} {test_name:44} {value}   [{limit}]")
    print(f"\n{tally['PASS']} pass, {tally['FAIL']} fail, {tally['WARN']} warnings, {tally['ON PURPOSE']} on purpose")
    return 1 if tally["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(run_cli(sys.argv[1:]))
