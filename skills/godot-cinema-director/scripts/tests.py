"""Tests of the math. python tests.py            runs everything
                   python tests.py --parity   writes parity.json, which test_camera.gd reads in Godot"""
import copy
import json
import math
import random
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera_math as K
from check_scene import Scene

EXAMPLE = json.loads((HERE / "example_scene.json").read_text(encoding="utf-8"))
JUNE = {"height": 1.72, "foot": [0.3, 0.1, -0.4], "faces": 25}


class Lens(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(K.lens_to_fov(50, 16/9), 22.90, 1)      # 36 mm across the width
        self.assertAlmostEqual(K.lens_to_fov(50, 9/16), 39.60, 1)      # 36 mm across the height
        self.assertAlmostEqual(K.fov_physical(50), 26.99, 1)              # 24 mm across the height, always
        self.assertAlmostEqual(K.fov_horizontal(K.lens_to_fov(50, 16/9), 16/9), 39.60, 1)
    def test_round_trip(self):
        for asp in (9/16, 16/9, 1):
            for mm in (14, 35, 85, 200): self.assertAlmostEqual(K.fov_to_lens(K.lens_to_fov(mm, asp), asp), mm, 6)
    def test_changing_aspect_keeps_the_width(self):
        f = K.change_aspect(30, 9/16, 16/9)
        self.assertAlmostEqual(K.fov_horizontal(f, 16/9), K.fov_horizontal(30, 9/16), 6)


class Framing(unittest.TestCase):
    def test_face_and_cut_land_in_place(self):
        """1,200 random cameras: face on the point asked for and bottom edge on the cut of the shot"""
        r = random.Random(7); done = 0
        for _ in range(1200):
            asp = r.choice([9/16, 16/9]); shot = r.choice(list(K.SHOTS)); x = r.uniform(.3, .7)
            p = {"height": r.uniform(1.1, 2.4), "foot": [r.uniform(-3, 3), r.uniform(0, 3), r.uniform(-3, 3)], "faces": r.uniform(-180, 180)}
            try: cam = K.frame(p, shot, r.uniform(-180, 180), r.uniform(-30, 30), r.choice([24, 35, 50, 85, 135]), asp, x=x)
            except ValueError: continue             # lens too wide: the math says so instead of handing over a wrong camera
            cut = K.SHOTS[shot][0]; done += 1
            o = K.project(K.mark(p, "eyes" if cut > .82 else "head"), cam, asp); b = K.project(K.cut_point(p, cut), cam, asp)
            self.assertAlmostEqual(o[0], x, 6); self.assertAlmostEqual(o[1], K.SHOTS[shot][1], 6); self.assertAlmostEqual(b[1], 1.0, 5)
        self.assertGreater(done, 1000)
    def test_room_on_the_looking_side(self):
        for az in (-90, -40, 40, 90):
            cam = K.frame(JUNE, "MCU", az); o = K.project(K.mark(JUNE, "head"), cam, 9/16)
            on_screen = K.dot(K.heading(JUNE["faces"]), K.look_basis(cam["pos"], cam["target"])[0])
            self.assertGreater((0.5 - o[0]) * on_screen, 0)
    def test_head_fits_in_a_vertical_close_up(self):
        self.assertAlmostEqual(K.look_x(-40, 9/16, K.SHOTS["MS"]), .4)
        self.assertTrue(.4 < K.look_x(-40, 9/16, K.SHOTS["CU"]) < .5)
        self.assertEqual(K.look_x(-40, 9/16, K.SHOTS["BCU"]), .5)
    def test_air_above_the_head(self):
        for shot in ("FS", "CS", "MS", "MCU", "CU"):
            y = K.project(K.mark(JUNE, "top"), K.frame(JUNE, shot, 0), 9/16)[1]
            self.assertTrue(.08 <= y <= .15, (shot, y))
    def test_suggested_lens_does_not_distort(self):
        for shot, mm in K.SUGGESTED_LENS.items():
            if shot == "ECU": continue
            d = K.mag(K.sub(K.frame(JUNE, shot, 0)["pos"], K.mark(JUNE, "eyes")))
            self.assertTrue(.85 <= d <= 3.5, (shot, d))


# measured on a 3D model in Godot; see "Your own characters" in references/math.md
ROSE = {"height": 1.52, "foot": [.4, .1, -.2], "faces": -40, "marks": {"top": 1.073, "eyes": .933, "chin": .849, "forward": .092, "half_head": .084}}


class Marks(unittest.TestCase):
    """a person with their own measurements: the model's head isn't average, and doesn't sit right above the feet"""
    def test_the_head_goes_forward(self):
        straight = {**ROSE, "marks": {}}
        for name in ("top", "eyes", "head", "chin"):
            d = K.sub(K.mark(ROSE, name), K.mark(straight, name)); self.assertAlmostEqual(math.hypot(d[0], d[2]), .092 * 1.52, 9)
        self.assertEqual(K.mark(ROSE, "knee"), K.mark(straight, "knee"))
    def test_head_and_chin_follow_the_eyes(self):
        m = K.marks_of({"height": 1, "marks": {"eyes": .90}})
        self.assertAlmostEqual(m["head"], .90); self.assertAlmostEqual(m["chin"], .834)
        self.assertEqual({k: v for k, v in K.marks_of({"height": 1}).items() if k in K.BODY}, K.BODY)
    def test_face_lands_where_asked(self):
        for shot in K.SHOTS:
            if shot == "ECU": continue
            cam = K.frame(ROSE, shot, 40, x=.45, y=.4); q = "eyes" if K.SHOTS[shot][0] > .82 else "head"
            o = K.project(K.mark(ROSE, q), cam, 9/16); self.assertAlmostEqual(o[0], .45, 6); self.assertAlmostEqual(o[1], .4, 6)
    def test_hair_fits_from_medium_close_up_out(self):
        """happened in a render: in the MCU the character's bun left the frame"""
        for shot in ("WS", "FS", "CS", "MS", "MCU"):
            for az in (0, 40, -90, 150):
                y = K.project(K.mark(ROSE, "top"), K.frame(ROSE, shot, az), 9/16)[1]; self.assertGreaterEqual(y, .03, (shot, az))
            flat = {**ROSE, "marks": {**ROSE["marks"], "top": 1.0}}      # with flat hair, the table's height is used
            self.assertAlmostEqual(K.project(K.mark(flat, "head"), K.frame(flat, shot, 40), 9/16)[1], K.SHOTS[shot][1], 6)
    def test_bcu_shows_the_chin(self):
        for p in (ROSE, JUNE):
            y = K.project(K.mark(p, "chin"), K.frame(p, "BCU", 20), 9/16)[1]
            self.assertTrue(.8 < y < .97, y)
    def test_wide_head_shrinks_the_offset(self):
        f = lambda p: abs(K.project(K.mark(p, "head"), K.frame(p, "MCU", 40), 9/16)[0] - .5)
        self.assertLess(f(ROSE), f({**ROSE, "marks": {**ROSE["marks"], "half_head": .05}}))


class Zoom(unittest.TestCase):
    def test_the_camera_stays_put(self):
        for p in (JUNE, ROSE):
            c0 = K.frame(p, "MCU", -25)
            for shot in ("CU", "BCU"):
                c = K.zoom(p, shot, c0["pos"]); cut = K.SHOTS[shot][0]
                self.assertLess(K.mag(K.sub(c["pos"], c0["pos"])), 1e-9); self.assertLess(c["fov"], c0["fov"])
                self.assertAlmostEqual(K.project(K.cut_point(p, cut), c, 9/16)[1], 1, 5)
                self.assertAlmostEqual(K.project(K.mark(p, "eyes" if cut > .82 else "head"), c, 9/16)[1], K.SHOTS[shot][1], 5)
    def test_same_place_gives_the_same_lens(self):
        c = K.frame(JUNE, "MS", 50, 10, 65); z = K.zoom(JUNE, "MS", c["pos"])
        self.assertAlmostEqual(z["fov"], c["fov"], 6); self.assertAlmostEqual(K.angle(K.sub(z["target"], z["pos"]), K.sub(c["target"], c["pos"])), 0, 4)


class Seated(unittest.TestCase):
    """measured in Godot: the eyes go down and 'foot', counted from them, goes below the floor"""
    P = {"height": 1.72, "foot": [0, -.38, 0], "faces": 0, "floor": .38 / 1.72}
    def test_full_shot_ends_at_the_floor(self):
        cam = K.frame(self.P, "FS", 40); y = K.project([0, -.03 * 1.72, 0], cam, 9/16)[1]
        self.assertAlmostEqual(y, 1, 5)
    def test_measured_feet_fit(self):
        """happened in a render: the feet are half a meter in front of the torso, and the full shot cut the shins"""
        p = {**self.P, "feet": [[x, 0, z] for x in (-.12, .12) for z in (.42, .62)]}
        for shot, slack in (("FS", .03), ("WS", .55)):
            for az in (0, 42, -90, 180):
                cam = K.frame(p, shot, az); y = max(K.project(K.sub(q, [0, slack * 1.72, 0]), cam, 9/16)[1] for q in p["feet"])
                self.assertAlmostEqual(y, 1, 5); self.assertTrue(all(K.project(q, cam, 9/16)[1] < 1 for q in p["feet"]))
    def test_nothing_changes_above_the_hip(self):
        standing = {**self.P, "floor": 0}
        for shot in ("MS", "MCU", "CU", "BCU"): self.assertEqual(K.frame(self.P, shot, 40), K.frame(standing, shot, 40))
    def test_the_cut_always_rises(self):
        m = K.marks_of(self.P); v = [K.cut_on_body(m, k / 100) for k in range(-80, 101)]
        self.assertTrue(all(a < b for a, b in zip(v, v[1:])))


class HairInFrame(unittest.TestCase):
    """regression: the eyes went down much further than the hair needed, and a high camera broke the math"""
    JUNE_M = {**JUNE, "marks": {"top": 1.032, "eyes": .952, "chin": .883, "forward": .044, "half_head": .057}}
    def test_eyes_drop_only_as_needed(self):
        for p, shot, o in ((ROSE, "MCU", {"lens": 35}), (ROSE, "MCU", {"elevation": 20}), (self.JUNE_M, "FS", {"elevation": 35}), (self.JUNE_M, "WS", {"elevation": 30})):
            c = K.frame(p, shot, 0, **o); top = K.project(K.mark(p, "top"), c, 9/16)[1]; y = K.project(K.mark(p, "head"), c, 9/16)[1]
            self.assertGreaterEqual(top, .035, (shot, o)); self.assertTrue(top < .05 or abs(y - K.SHOTS[shot][1]) < 1e-6, (shot, o, top, y))
            self.assertLess(K.mag(K.sub(c["pos"], p["foot"])), 12)
    def test_says_so_when_it_does_not_fit(self):
        for el in range(0, 80, 15):
            for shot in ("WS", "FS", "CS", "MS", "MCU"):
                for p in (ROSE, self.JUNE_M):
                    try: c = K.frame(p, shot, 0, el)
                    except ValueError as e: self.assertIn("elevation", str(e)); continue
                    self.assertGreaterEqual(K.project(K.mark(p, "top"), c, 9/16)[1], .035)
    def test_low_head_explains(self):
        with self.assertRaisesRegex(ValueError, "above the cut"): K.frame({"height": 2.3, "foot": [0, 0, 0], "marks": {"eyes": .72, "top": .95, "forward": .25}}, "MCU", 30)


class DollyZoom(unittest.TestCase):
    CAM = {"pos": [0, 1.6, 3], "target": [0, 1.6, 0], "fov": 30}
    def size_of(self, cam, x):
        a, b = K.project([x, 1.5, 0], cam, 9/16), K.project([x, 1.8, 0], cam, 9/16)
        return a[1] - b[1]
    def test_subject_stays_the_same_size(self):
        for z in (6, 2, 1.2):
            c = {**self.CAM, "pos": [0, 1.6, z], "fov": K.dolly_zoom_fov(30, 3, z)}
            self.assertAlmostEqual(self.size_of(c, 0), self.size_of(self.CAM, 0), 9)
    def test_straight_distance_is_wrong_off_center(self):
        """a common mistake uses distance_to; with the subject off axis the size changes"""
        x = .6; straight0, straight1 = math.hypot(3, x), math.hypot(1.2, x)
        right_one = {**self.CAM, "pos": [0, 1.6, 1.2], "fov": K.dolly_zoom_fov(30, 3, 1.2)}
        wrong_one = {**right_one, "fov": K.dolly_zoom_fov(30, straight0, straight1)}
        self.assertAlmostEqual(self.size_of(right_one, x) / self.size_of(self.CAM, x), 1, 9)
        self.assertGreater(abs(self.size_of(wrong_one, x) / self.size_of(self.CAM, x) - 1), .05)
    def test_background(self):
        c = {**self.CAM, "pos": [0, 1.6, 1.5], "fov": K.dolly_zoom_fov(30, 3, 1.5)}
        tall = lambda cam: K.project([0, 1.5, -4], cam, 9/16)[1] - K.project([0, 1.8, -4], cam, 9/16)[1]
        self.assertAlmostEqual(tall(c) / tall(self.CAM), K.dolly_zoom_background(3, 1.5, 4), 9)


class Commands(unittest.TestCase):
    def test_unknown_key(self):
        """regression: azimuth=80 was ignored, because the short name was az"""
        import contextlib, io
        def says(*a):
            s = io.StringIO()
            with contextlib.redirect_stdout(s): r = K.run_cli(list(a))
            return r, s.getvalue()
        self.assertEqual(says("frame", "shot=CU", "azimuth=80"), says("frame", "shot=CU", "az=80")); self.assertNotEqual(says("frame", "shot=CU", "az=80"), says("frame", "shot=CU"))
        self.assertEqual(says("lens", "lens=35")[0], 2)
    def test_sheet_draws_the_end_of_a_walk(self):
        import shot_sheet as F
        d = copy.deepcopy(EXAMPLE); before = len(F.sheet(Scene(d))[2]); d["shots"][0]["people_to"] = {"june": {"foot": [1.2, 0, 0]}}
        self.assertEqual(len(F.sheet(Scene(d))[2]), before + 1)


class Timing(unittest.TestCase):
    def test_trauma_is_linear_and_shake_is_squared(self):
        g = [[1, .5], [1.2, .9]]
        self.assertEqual(K.trauma(.9, g), 0); self.assertAlmostEqual(K.trauma(1.1, g), .375); self.assertAlmostEqual(K.trauma(1.2, g), 1)
        self.assertAlmostEqual(K.trauma(1.6, g), .5); self.assertEqual(K.trauma(9, g), 0)
    def test_same_shake_in_any_lens(self):
        for fov in (15, 40, 90):
            biggest = max(abs(math.tan(math.radians(K.shake(t/200, 1, fov)[0]))) / (2*math.tan(math.radians(fov)/2)) for t in range(4000))
            self.assertTrue(.035 < biggest <= .0501, (fov, biggest))
    def test_approach_grows_evenly(self):
        d = [K.approach(4, 1, i/10) for i in range(11)]
        for a, b, c in zip(d, d[1:], d[2:]): self.assertAlmostEqual(a/b, b/c, 9)
    def test_thump_is_the_same_near_and_far(self):
        """regression: in meters it came out stronger the farther the face. In degrees, the image moves as much as asked"""
        for fov in (15, 40, 70):
            biggest = max(abs(math.tan(math.radians(K.thump(1 + t/2000, 1, fov)[0]))) / (2*math.tan(math.radians(fov)/2)) for t in range(400))
            self.assertTrue(.012 < biggest <= .0161, (fov, biggest))
        self.assertEqual(K.thump(.9, 1, 40), [0, 0, 0])
    def test_pace(self):
        r = K.pace(12, 3, .8)
        self.assertAlmostEqual(sum(r), 12); self.assertTrue(all(a > b for a, b in zip(r, r[1:])))
    def test_focus(self):
        near_, far = K.focus(50, 2.8, 3)
        self.assertTrue(2.6 < near_ < 2.8 and 3.2 < far < 3.4, (near_, far))
        self.assertEqual(K.focus(24, 8, 5)[1], math.inf)
    def test_fisheye(self):
        d = K.half_diagonal(100, 9/16)
        self.assertAlmostEqual(K.fisheye(1, d), 1); self.assertAlmostEqual(K.fisheye(0, d), 0)
        self.assertTrue(all(K.fisheye(i/20, d) < i/20 for i in range(1, 20)))


def scene_with_shelf():
    """a shelf between the camera and the second person, who is not the subject"""
    return {"aspect": "9:16", "fps": 30, "people": {"june": {"height": 1.7, "foot": [0, 0, 0], "faces": 90}, "theo": {"height": 1.8, "foot": [1.5, 0, 0], "faces": -90}},
            "boxes": [{"name": "shelf", "min": [1.2, 0, .8], "max": [1.8, 1.4, 1.1]}], "listener": {"pos": [0, 1.6, 3], "target": [0, 1.5, 0]},
            "shots": [{"id": "w", "start": 0, "end": 2, "subject": "june", "camera": {"two": {"people": ["june", "theo"]}}}]}


class Checks(unittest.TestCase):
    """each defect, planted in the good scene, must be caught by the right check"""
    def rows_of(self, change=None):
        d = copy.deepcopy(EXAMPLE)
        if change: change(d)
        return Scene(d).run()
    def catches(self, change, test_name, kind="FAIL"):
        found = [x for x in self.rows_of(change) if x[0] == kind and test_name in x[2]]
        self.assertTrue(found, f"did not catch: {test_name}")
    def test_good_scene_passes(self):
        self.assertEqual([x for x in self.rows_of() if x[0] in ("FAIL", "WARN")], [])
    def test_crossing_the_axis(self):
        def m(d): d["shots"][2]["camera"]["frame"]["azimuth"] = -40
        self.catches(m, "180")
    def test_axis_on_purpose(self):
        def m(d): d["shots"][2]["camera"]["frame"]["azimuth"] = -40; d["shots"][2].update(intent=["cross_axis"], why="disorient")
        self.catches(m, "180", "ON PURPOSE")
    def test_cut_that_changes_nothing(self):
        def m(d): d["shots"][1].update(shot="CU"); d["shots"][2].update(subject="june", shot="MCU", camera={"frame": {"azimuth": -50}})
        self.catches(m, "(30)")
    def test_furniture_in_front(self):
        def m(d): d["boxes"].append({"name": "column", "min": [.5, 0, .3], "max": [.7, 3, .5]})
        self.catches(m, "in front of the eyes")
    def test_person_in_front(self):
        def m(d): d["shots"][1]["camera"] = {"frame": {"azimuth": 0, "lens": 135}}
        self.catches(m, "in front of the eyes")
    def test_camera_inside_the_wall(self):
        def m(d): z = K.frame(d["people"]["june"], "WS", **d["shots"][0]["camera"]["frame"])["pos"][2]; d["boxes"].append({"name": "wall", "min": [-4, 0, z - .1], "max": [4, 3, z + .2]})
        self.catches(m, "camera outside wall")
    def test_misnamed_shot(self):
        def m(d): d["shots"][1]["camera"]["frame"]["shot"] = "CS"
        self.catches(m, "really a MCU")
    def test_joint(self):
        def m(d): d["shots"][1].pop("shot"); d["shots"][1]["camera"] = {"pos": [1.65, 1.4, 1.65], "target": [0, 1.17, 0], "fov": 32.5}
        self.catches(m, "joints", "WARN")
    def test_reversed_lead(self):
        def m(d): d["shots"][1]["camera"]["frame"]["x"] = .7
        self.catches(m, "looking side")
    def test_cropped_head(self):
        def m(d): d["shots"][1]["camera"]["frame"]["x"] = .2
        self.catches(m, "whole head", "WARN")
    def test_wide_angle_on_the_face(self):
        def m(d): d["shots"][1]["camera"]["frame"]["lens"] = 28
        self.catches(m, "distorted", "WARN")
    def test_gap_between_shots(self):
        def m(d): d["shots"][2]["start"] = 4.7
        self.catches(m, "meets")
    def test_dry_start(self):
        def m(d):
            p = d["shots"][1]; c = K.frame(d["people"]["june"], "MCU", -40)
            p["samples"] = [{"t": 2.4 + i/30, "camera": {**c, "pos": K.vadd(c["pos"], [max(0, i-30)*.01, 0, 0])}} for i in range(66)]
        self.catches(m, "without a jerk")
    def test_measured_without_shake_is_clean(self):
        d = copy.deepcopy(EXAMPLE); c = Scene(d); p = d["shots"][3]
        p["samples"] = [{"t": t, "camera": cam, "people": ppl} for t, cam, ppl in c.shots[3]["q"]]
        self.assertEqual([x for x in Scene(d).run() if x[0] in ("FAIL", "WARN")], [])
    def test_hold_too_short(self):
        def m(d): d["shots"][4]["end"] = d["shots"][5]["start"] = 12.0; d["peaks"], d["hits"] = [12.0], [[12.0, .8]]
        self.catches(m, "hold")
    def test_late_peak(self):
        def m(d): d["peaks"] = [14.7]
        self.catches(m, "sound peak")
    def test_other_person_cropped_at_the_edge(self):
        """happened in the example itself: only Theo's foot came into shot 1"""
        def m(d): d["shots"][0]["camera"]["frame"] = {"azimuth": -65, "x": .35}
        self.catches(m, "theo whole in frame or out of it", "WARN")
    def test_wide_shot_may_be_wider(self):
        def far(d): c = K.frame(d["people"]["june"], "WS", -100, x=.22); v = K.sub(c["pos"], c["target"]); d["shots"][0]["camera"] = {"pos": K.vadd(c["pos"], K.scale(v, 1.5)), "target": c["target"], "fov": c["fov"]}
        self.assertFalse([x for x in self.rows_of(far) if "really a WS" in x[2] and x[0] != "PASS"])
        def near_(d): d["shots"][0]["camera"]["frame"]["shot"] = "FS"
        self.catches(near_, "really a WS")
    def test_measured_foot_out_of_frame(self):
        def m(d):
            c = K.frame({"height": 1.72, "foot": [0, 0, 0], "faces": 90}, "FS", -40)
            d["shots"][1]["shot"] = "FS"; d["shots"][1]["samples"] = [{"t": 2.4 + i/30, "camera": c, "people": {"june": {"foot": [0, 0, 0], "faces": 90, "feet": [[.55, 0, .1], [.55, 0, -.1]]}}} for i in range(66)]
        self.catches(m, "really a FS")
    def test_snap_zoom_that_drags(self):
        """happened in the example itself: the snap zoom took the whole shot, 2 seconds"""
        def m(d): d["shots"][5].pop("move")
        self.catches(m, "camera hit", "WARN")
    def test_the_camera_stops_when_the_move_ends(self):
        d = copy.deepcopy(EXAMPLE); p = d["shots"][5]; p["people_to"] = {"june": {"foot": [.3, 0, 0]}}; q = Scene(d).shots[5]["q"]; m0, m1 = p["move"]
        after_it = [c for t, c, _ in q if t >= m1 - 1e-6]
        self.assertTrue(len(after_it) > 30 and all(abs(c["fov"] - q[-1][1]["fov"]) < 1e-9 for c in after_it)); self.assertGreater(q[0][1]["fov"] / q[-1][1]["fov"], 1.3)
        self.assertLess(q[40][2]["june"]["foot"][0], q[-1][2]["june"]["foot"][0])       # the people keep walking
    def test_turning_the_face_does_not_drag_the_camera(self):
        """happened in a real test: a character turned toward a sound and the camera went around them"""
        d = copy.deepcopy(EXAMPLE); p = d["shots"][3]; p["people_to"] = {"june": {"faces": 150}}; q = Scene(d).shots[3]["q"]
        face = [K.mark(x[2]["june"], "head") for x in (q[0], q[-1])]
        self.assertLess(K.angle(K.sub(q[0][1]["pos"], face[0]), K.sub(q[-1][1]["pos"], face[1])), 1.5)
    def test_measured_joint_beats_the_stick_figure(self):
        def m(d):
            c = Scene(copy.deepcopy(EXAMPLE)).shots[1]["q"][0][1]; b = K.look_basis(c["pos"], c["target"]); k = math.tan(math.radians(c["fov"]) / 2)
            on_edge = K.vadd(c["pos"], K.scale(K.sub(b[2], K.scale(b[1], k)) if K.dot(b[2], K.sub(c["target"], c["pos"])) > 0 else K.sub(K.scale(b[2], -1), K.scale(b[1], k)), 1.5))
            d["shots"][1]["samples"] = [{"t": 2.4 + i/30, "camera": c, "people": {"june": {"foot": [0, 0, 0], "faces": 90, "joints": {"wrist": [on_edge]}}}} for i in range(66)]
        self.catches(m, "joints", "WARN")
    def test_reply_that_drags_or_tramples(self):
        def drags(d): d["dialogue"][1].update(start=6.4, end=7.4)
        def tramples(d): d["dialogue"][1]["start"] = 4.98
        for m in (drags, tramples): self.catches(m, "replies almost at once", "WARN")
        def on_purpose(d): drags(d); d["dialogue"][1]["pause"] = "Theo swallows hard"
        self.assertFalse([x for x in self.rows_of(on_purpose) if "replies almost" in x[2]])
    def refuses(self, change, text_):
        with self.assertRaisesRegex(SystemExit, text_): self.rows_of(change)
    def test_wrong_name_is_not_ignored(self):
        def who(d): d["shots"][1]["subject"] = "juune"
        def curve(d): d["shots"][3]["curve"] = "smoooth"
        def field(d): d["shots"][3]["person_to"] = {}
        def lens(d): d["shots"][1]["camera"]["lens"] = 28
        def shot(d): d["shots"][1]["shot"] = "CLOSE"
        def inside(d): d["shots"][1]["camera"]["frame"]["roll"] = 5
        for m, text_ in ((who, "juune"), (curve, "smoooth"), (field, "person_to"), (lens, "lens"), (shot, "CLOSE"), (inside, "roll")): self.refuses(m, "shot .*" + text_)
    def test_id_unfit_for_a_file_name(self):
        def number(d): d["shots"][0]["id"] = 1
        def slash(d): d["shots"][0]["id"] = "1/a"
        def repeats(d): d["shots"][1]["id"] = "1"
        for m in (number, slash, repeats): self.refuses(m, "shot .*1")
    def test_shot_with_no_length(self):
        def m(d): d["shots"][1]["end"] = 2.4
        self.refuses(m, "shot 2")
    def test_notes_are_allowed(self):
        def m(d): d["shots"][1]["_note"] = "try closer"
        self.assertEqual([x for x in self.rows_of(m) if x[0] == "FAIL"], [])
    def test_camera_that_loses_the_face_midway(self):
        """regression: only the first and last frames were looked at"""
        def m(d): d["shots"][1].update(shot="MS", camera={"frame": {"azimuth": 70}}, to={"frame": {"azimuth": -70}})
        self.catches(m, "eyes in frame for the whole shot")
        def enters(d): c = K.frame(d["people"]["june"], "MCU", -40); d["shots"][1].update(camera={k: c[k] for k in ("pos", "target", "fov")}, to={"pos": [.25, 1.6, 0], "target": [-1, 1.6, 0], "fov": 40})
        self.catches(enters, "outside the head")
    def test_does_not_fail_its_own_camera(self):
        """regression: a BCU with the camera a little high was read as a cut at the neck"""
        for n, p in (("june", EXAMPLE["people"]["june"]), ("rose", ROSE)):
            for shot in ("CU", "BCU", "ECU"):
                for el in range(-30, 31, 10):
                    d = {"people": {n: p}, "shots": [{"id": "1", "start": 0, "end": 2, "subject": n, "shot": shot, "camera": {"frame": {"azimuth": 0, "elevation": el}}}]}
                    bad = [x for x in Scene(d).run() if x[0] == "FAIL" or x[0] == "WARN" and ("air above" in x[2] or "joints" in x[2])]; self.assertEqual(bad, [], (n, shot, el))
    def test_tilt_with_frame(self):
        def m(d): d["shots"][1]["camera"]["roll"] = 12
        self.catches(m, "tilted")
    def test_dolly_zoom_with_a_walking_person(self):
        """regression: Python and Godot gave different lenses"""
        d = copy.deepcopy(EXAMPLE); p = d["shots"][3]; p.pop("shot_to"); p.update(lock_size=True, people_to={"june": {"foot": [.5, 0, 0]}}); t = []
        for _, cam, ppl in Scene(d).shots[3]["q"][::20]:
            a, b = (K.project(K.mark(ppl["june"], n), cam, 9/16) for n in ("eyes", "chin")); t.append(b[1] - a[1])
        self.assertLess(max(t) / min(t) - 1, .02, t)
    def test_dolly_that_passes_the_face(self):
        def m(d): p = d["shots"][3]; p.pop("shot_to"); p.update(lock_size=True, to={"pos": [-1, 1.64, 0], "target": [-2, 1.64, 0]})
        self.refuses(m, "shot 4.*face")
    def test_sound_at_the_camera(self):
        def m(d): c = K.frame(d["people"]["june"], "MCU", -40); d["listener"] = "camera"; d["sounds"] = [{"name": "voice", "pos": c["pos"], "start": 0, "end": 16}]
        self.catches(m, "volume", "WARN")
    def test_hold_in_a_two_shot_scene(self):
        def m(d): d["shots"] = d["shots"][:2]; d["shots"][1].update(end=14.4, intent=["hold"], why="waiting"); d["peaks"] = d["hits"] = d["dialogue"] = []
        self.assertFalse([x for x in self.rows_of(m) if "holds longer" in x[2] and x[0] != "PASS"])
    def test_turn_takes_the_short_way(self):
        d = copy.deepcopy(EXAMPLE); d["shots"][1].update(people={"june": {"faces": 170}}, people_to={"june": {"faces": -170}}); q = Scene(d).shots[1]["q"]
        self.assertLess(abs(q[len(q)//2][2]["june"]["faces"] - 180), 3)
    def test_other_person_cropped_in_wide(self):
        d = {"aspect": "16:9", "people": {"june": {"height": 1.72, "foot": [0, 0, 0], "faces": 0}, "theo": {"height": 1.78, "foot": [0, 0, .9], "faces": 180}},
             "shots": [{"id": "1", "start": 0, "end": 2, "subject": "june", "shot": "MCU", "camera": {"frame": {"azimuth": -20, "lens": 50}}}]}
        self.assertTrue([x for x in Scene(d).run() if "theo whole" in x[2] and x[0] == "WARN"])
        c = Scene(d).shots[0]["q"][0][1]; d["shots"][0].update(subject=None, camera={"pos": c["pos"], "target": c["target"], "fov": c["fov"]}); d["shots"][0].pop("shot")
        self.assertTrue([x for x in Scene(d).run() if "theo whole" in x[2] and x[0] == "WARN"])
    def test_flicker(self):
        def m(d): d["flickers"] = [9, 9.2, 9.5, 9.8]
        self.catches(m, "flicker")
    def test_sound_jumps_when_the_camera_listens(self):
        def m(d): d["listener"] = "camera"; d["sounds"] = [{"name": "voice", "pos": [0, 1.6, 0], "start": 0, "end": 16}]
        self.catches(m, "volume", "WARN")
    def test_tilted_for_no_reason(self):
        def m(d): d["shots"][1]["camera"] = {**K.frame(d["people"]["june"], "MCU", -40), "roll": 12}
        self.catches(m, "tilted")
    def test_fast_pan(self):
        def m(d):
            p = d["shots"][1]; p.pop("shot"); p["subject"] = None
            p["camera"], p["to"], p["curve"] = {"pos": [0, 1.6, 4], "target": [-1, 1.6, 0], "fov": 30}, {"pos": [0, 1.6, 4], "target": [2, 1.6, 0], "fov": 30}, "constant"
        self.catches(m, "pan without", "WARN")
    def test_furniture_over_the_body(self):
        d = scene_with_shelf(); r = Scene(d).run()
        self.assertIn(("WARN", "w"), {(x[0], x[1]) for x in r if x[2].startswith("furniture doesn't cover theo")})
        d["shots"][0].update(intent=["hidden"], why="we spy on them"); r = Scene(d).run()
        self.assertFalse([x for x in r if x[0] in ("WARN", "FAIL") and x[2].startswith("furniture")])
    def test_two_fit_whole_everywhere(self):
        r, wide = random.Random(5), []
        for _ in range(60):
            a = {"height": r.uniform(1.1, 2), "foot": [r.uniform(-1, 1), r.uniform(0, 1), 0], "faces": r.uniform(-180, 180)}
            b = {"height": r.uniform(1.1, 2), "foot": [a["foot"][0] + r.uniform(.6, 4), 0, r.uniform(-2, 2)], "faces": r.uniform(-180, 180)}
            asp, side = r.choice([9/16, 16/9]), r.choice([1, -1])
            c = K.frame_two(a, b, r.uniform(-75, 75), r.uniform(-5, 30), side, r.choice([24, 35, 50]), .06, asp)
            q = [K.project(p, c, asp) for p in K.outline(a) + K.outline(b)]
            for x, y, _z in q: self.assertTrue(.055 <= x <= .945 and .055 <= y <= .945, (x, y))
            wide.append(max(max(v[0] for v in q) - min(v[0] for v in q), max(v[1] for v in q) - min(v[1] for v in q)))
        self.assertLess(sum(w < .87 for w in wide), 4)      # and no farther than needed: .88 is the whole room there is
    def test_two_keeps_its_side(self):
        a, b = ({"height": 1.7, "foot": [x, 0, 0], "faces": f} for x, f in ((0, 90), (1.5, -90)))
        s = [[K.axis_side(a["foot"], b["foot"], K.frame_two(a, b, z, 0, w)["pos"]) for z in (-70, 0, 70)] for w in (1, -1)]
        self.assertTrue(all(x > 0 for x in s[0]) and all(x < 0 for x in s[1]) or all(x < 0 for x in s[0]) and all(x > 0 for x in s[1]), s)
        near = lambda c, p: K.mag(K.sub(c["pos"], p["foot"]))
        c = K.frame_two(a, b, 60); self.assertLess(near(c, a), near(c, b))
    def test_closer_grows_and_stays_in_place(self):
        a = {"height": 1.7, "foot": [0, 0, 0], "faces": 20}; c = K.frame(a, "MCU", 35)
        for n in (.8, 1.1, 1.4):
            e = K.closer(a, c, n); p, q = (K.project(K.mark(a, "eyes"), x, 9/16) for x in (c, e))
            self.assertAlmostEqual(p[0], q[0], 6); self.assertAlmostEqual(p[1], q[1], 6); self.assertEqual(c["fov"], e["fov"])
            self.assertAlmostEqual(K.mag(K.sub(c["pos"], K.mark(a, "eyes"))) / K.mag(K.sub(e["pos"], K.mark(a, "eyes"))), n, 6)
    def test_baked_scene_is_the_same_scene(self):
        d = copy.deepcopy(EXAMPLE); d["shots"][0] = {"id": "1", "start": 0, "end": 2.4, "subject": None, "camera": {"two": {"people": ["june", "theo"], "azimuth": 55}}}
        d["shots"][1].update(to={"closer": 1.1}, curve="smooth"); a = Scene(d); b = Scene(a.bake())
        self.assertNotIn("closer", json.dumps(a.bake())); self.assertNotIn('"two"', json.dumps(a.bake()))
        for p, q in zip(a.shots, b.shots):
            for (_, x, _p), (_, y, _q) in zip(p["q"], q["q"]):
                self.assertLess(K.mag(K.sub(x["pos"], y["pos"])), 1e-9); self.assertLess(K.angle(K.sub(x["target"], x["pos"]), K.sub(y["target"], y["pos"])), 1e-4)
    def test_two_and_closer_explain_mistakes(self):
        for change in ({"camera": {"two": {"people": ["june"]}}}, {"camera": {"two": {"people": ["june", "nobody"]}}}, {"camera": {"closer": 1.1}}, {"to": {"closer": "a lot"}}, {"to": {"closer": -1}}):
            d = copy.deepcopy(EXAMPLE); d["shots"][1].update(change)
            with self.assertRaises(SystemExit): Scene(d)
    def test_exported_target_is_on_the_subject(self):
        c = Scene(copy.deepcopy(EXAMPLE)); out = c.cameras()
        self.assertNotIn("to", out[1]); self.assertIn("to", out[3])
        self.assertGreater(K.mag(K.sub(out[1]["camera"]["target"], out[1]["camera"]["pos"])), 1.2)
    def test_dolly_zoom_in_a_scene(self):
        d = copy.deepcopy(EXAMPLE); p = d["shots"][3]; p.pop("shot_to"); p["lock_size"] = True
        q = Scene(d).shots[3]["q"]; t = []
        for _, cam, ppl in (q[0], q[len(q)//2], q[-1]):
            a, b = (K.project(K.mark(ppl["june"], n), cam, 9/16) for n in ("eyes", "chin")); t.append(b[1] - a[1])
        self.assertLess(max(t) / min(t) - 1, .01, t)      # eyes and chin are at the same distance from the camera: the face can't change size


def parity():
    r, d = random.Random(3), {}
    clean = lambda c: {k: v for k, v in c.items()}
    d["lens"] = [[mm, a, K.lens_to_fov(mm, a)] for mm in (18, 35, 50, 85, 135) for a in (9/16, 16/9)]
    d["frame"], d["project"], d["zoom"] = [], [], []
    for _ in range(80):
        a = r.choice([9/16, 9/16, 16/9]); p = {"height": r.uniform(1.4, 2.4), "foot": [r.uniform(-3, 3), 0, r.uniform(-3, 3)], "faces": r.uniform(-180, 180)}
        o = {"azimuth": r.uniform(-180, 180), "elevation": r.uniform(-20, 20), "lens": r.choice([50, 85, 135])}
        n = r.choice(list(K.SHOTS)[:7])
        if r.random() < .5: p["marks"] = {"top": r.uniform(1, 1.1), "eyes": r.uniform(.92, .96), "chin": r.uniform(.84, .885), "forward": r.uniform(0, .12), "half_head": r.uniform(.05, .09)}
        if r.random() < .3: p["floor"] = r.uniform(0, .25)
        if r.random() < .3: p["feet"] = [K.vadd(p["foot"], [r.uniform(-.5, .5), .3, r.uniform(-.5, .5)]) for _ in range(4)]
        try: c = K.frame(p, n, aspect=a, **o)
        except ValueError: continue
        d["frame"].append({"person": p, "shot": n, "o": o, "aspect": a, "camera": clean(c)})
        try: d["zoom"].append({"person": p, "shot": "BCU" if n != "BCU" else "MS", "pos": c["pos"], "aspect": a, "camera": clean(K.zoom(p, "BCU" if n != "BCU" else "MS", c["pos"], a))})
        except ValueError: pass
        if a < 1:
            c = {**c, "roll": r.uniform(-25, 25)}; q = K.mark(p, "chest"); z = K.project(q, c, a)
            if z and z[2] > .3: d["project"].append({"camera": c, "point": q, "screen": z[:2]})
    d["thump"] = [[t/50, K.thump(t/50, .2, 35)] for t in range(0, 40, 3)]
    d["hits"] = [[.5, .6], [1.1, .7]]
    d["timing"] = [{"t": t/7, "noise": K.noise(t/7, 2), "trauma": K.trauma(t/7, d["hits"]), "shake": K.shake(t/7, .7, 30)} for t in range(21)]
    d["physical"] = [[mm, K.fov_physical(mm)] for mm in (24, 35, 50, 85)]
    d["scene"], c = EXAMPLE, Scene(copy.deepcopy(EXAMPLE))
    d["montage"] = [{"t": t, "camera": clean(cam)} for p in c.shots for t, cam, _ in p["q"][::9]]
    b = copy.deepcopy(EXAMPLE); b["shots"][3].update(people_to={"june": {"faces": 150, "foot": [.4, 0, .1]}}, move=[8.0, 9.5]); b["shots"][5].update(people_to={"june": {"faces": 60, "foot": [.2, 0, 0]}})
    b["shots"][1]["camera"]["roll"] = 9; b["shots"][1].update(people={"june": {"faces": 170}}, people_to={"june": {"faces": -170, "foot": [.3, 0, 0]}}, to={"frame": {"azimuth": -40, "lens": 60}}, lock_size=True)
    d["scene_b"], c = b, Scene(copy.deepcopy(b))
    d["montage_b"] = [{"t": t, "camera": clean(cam)} for p in c.shots for t, cam, _ in p["q"][::4]]
    return d


if __name__ == "__main__":
    if "--parity" in sys.argv:
        (HERE.parent / "godot" / "parity.json").write_text(json.dumps(parity()), encoding="utf-8"); print("wrote godot/parity.json")
    else:
        unittest.main()
