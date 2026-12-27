"""Draws the scene with stick figures: the first and last frame of each shot, without opening Godot.

  python shot_sheet.py scene.json sheet.svg       opens in a browser, needs nothing
  python shot_sheet.py scene.json sheet.png       needs Pillow

Use it to see the framing and the cuts before spending the graphics card. Dashed = area clear of the app's buttons.
"""
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import camera_math as K
from check_scene import SAFE_ZONE, Scene

COLORS = ["#e0a030", "#b05050", "#8060c0", "#50a080"]


def picture(scn, cam, ppl, subject, wide, tall):
    """list of primitives: ('line', points, color, width), ('oval', x, y, rx, ry, color) or ('shape', points, color)"""
    f, screen = [], lambda q: None if q is None or q[2] < 0.05 else (q[0] * wide, q[1] * tall)
    pj = lambda p: screen(K.project(p, cam, scn.asp))
    def line(a, b, color, g=1):
        # in pieces: whatever goes behind the camera disappears without spoiling the rest
        before = pj(a)
        for i in range(1, 13):
            d = pj([x + (y - x) * i / 12 for x, y in zip(a, b)])
            if before and d: f.append(("line", [before, d], color, g))
            before = d
    floor = scn.d.get("floor", 0)
    for k in range(-6, 7): line([k, floor, -6], [k, floor, 6], "#2c3440"); line([-6, floor, k], [6, floor, k], "#2c3440")
    for b in scn.boxes:
        a, z = b["min"], b["max"]
        c = [[x, y, w] for x in (a[0], z[0]) for y in (a[1], z[1]) for w in (a[2], z[2])]
        for i in range(8):
            for j in (1, 2, 4):
                if not i & j: line(c[i], c[i | j], "#66788c")
    order = sorted(ppl.items(), key=lambda kv: -K.mag(K.sub(kv[1]["foot"], cam["pos"])))
    names = list(scn.d.get("people", {}))
    for n, p in order:
        h, color, m = p["height"], COLORS[names.index(n) % 4], K.marks_of(p)
        side = K.heading(p.get("faces", 0) + 90); forward = K.heading(p.get("faces", 0))
        at_ = lambda y, l=0, fr=0: pj(K.vadd(K.vadd(p["foot"], [0, y * h, 0]), K.vadd(K.scale(side, l * h), K.scale(forward, fr * h))))
        torso = [at_(.82, .115), at_(.82, 0, .06), at_(.82, -.115), at_(.82, 0, -.06)], [at_(.53, .09), at_(.53, 0, .06), at_(.53, -.09), at_(.53, 0, -.06)]
        pts = [q for q in torso[0] + torso[1] if q]
        if len(pts) == 8:
            xs, ys = sorted(torso[0]), sorted(torso[1])
            f.append(("shape", [xs[0], xs[-1], ys[-1], ys[0]], color))
        depth_ = (K.project(K.mark(p, "chest"), cam, scn.asp) or (0, 0, 99))[2]
        g = max(1, tall * .06 * h / K.visible_height(cam["fov"], depth_))
        for l in (.055, -.055):
            a, b = at_(.54, l), at_(.0, l)
            if a and b: f.append(("line", [a, b], color, g))
            a, b = at_(.80, l * 2.3), at_(.44, l * 2.6)
            if a and b: f.append(("line", [a, b], color, g * .7))
        a = m["forward"]      # the head can sit in front of the feet
        c, t, r = at_((m["top"] + m["chin"]) / 2, 0, a + .01), at_(m["top"], 0, a + .01), None
        if c and t:
            r = math.dist(c, t); f.append(("oval", c[0], c[1], r * .78, r, "#e8c8a8"))
            o = at_(m["eyes"], 0, a + .06)
            if K.dot(forward, K.norm(K.sub(cam["pos"], K.mark(p, "eyes")))) > -.2 and o:
                for l in (.02, -.02):
                    q = at_(m["eyes"], l, a + .052)
                    if q: f.append(("oval", q[0], q[1], r * .09, r * .09, "#101010"))
                mouth = m["chin"] + .45 * (m["eyes"] - m["chin"]); b1, b2 = at_(mouth, .015, a + .05), at_(mouth, -.015, a + .05)
                if b1 and b2: f.append(("line", [b1, b2], "#803030", max(1, r * .06)))
    z = SAFE_ZONE if scn.asp <= 1 else {"left": .05, "right": .05, "top": .05, "base": .05}
    x0, x1, y0, y1 = z["left"] * wide, (1 - z["right"]) * wide, z["top"] * tall, (1 - z["base"]) * tall
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        for i in range(0, 20, 2):
            m = lambda k: (a[0] + (b[0] - a[0]) * k / 20, a[1] + (b[1] - a[1]) * k / 20)
            f.append(("line", [m(i), m(i + 1)], "#4a90a0", 1))
    return f


def changed(scn, p):
    """does the end of the shot show something else? The camera moved, or someone moved on screen"""
    (_, ca, pa), (_, cb, pb) = p["q"][0], p["q"][-1]
    if ca != cb: return True
    for n in pa:
        a, b = (K.project(K.mark(z[n], "eyes"), ca, scn.asp) for z in (pa, pb))
        if (a is None) != (b is None) or a and math.hypot((a[0] - b[0]) * scn.asp, a[1] - b[1]) > .03: return True
    return False


def sheet(scn):
    tall = 420; wide = round(tall * scn.asp) if scn.asp <= 1 else 420
    if scn.asp > 1: tall = round(wide / scn.asp)
    cells = []
    for p in scn.shots:
        cells.append((p, "", p["q"][0]))
        if changed(scn, p): cells.append((p, " end", p["q"][-1]))
    col = min(len(cells), 6 if scn.asp <= 1 else 3)
    pictures = []
    for i, (p, s, (t, cam, ppl)) in enumerate(cells):
        x, y = 12 + (i % col) * (wide + 12), 12 + (i // col) * (tall + 46)
        text_ = [f"{p['id']}{s}  {p.get('shot_to', p.get('shot', '')) if s else p.get('shot', '')}  {K.fov_to_lens(cam['fov'], scn.asp):.0f} mm", f"{t:.2f} s" + ("" if s else f"  lasts {p['end'] - p['start']:.2f} s")]
        pictures.append((x, y, wide, tall, picture(scn, cam, ppl, p.get("subject"), wide, tall), text_))
    rows = math.ceil(len(cells) / col)
    return 12 + col * (wide + 12), 12 + rows * (tall + 46), pictures


def svg(W, H, pictures):
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="#0c0f14"/>']
    for i, (x, y, l, a, f, text_) in enumerate(pictures):
        s.append(f'<svg x="{x}" y="{y}" width="{l}" height="{a}"><rect width="100%" height="100%" fill="#161b22"/>')
        for q in f:
            if q[0] == "line": s.append(f'<line x1="{q[1][0][0]:.1f}" y1="{q[1][0][1]:.1f}" x2="{q[1][1][0]:.1f}" y2="{q[1][1][1]:.1f}" stroke="{q[2]}" stroke-width="{q[3]:.1f}" stroke-linecap="round"/>')
            elif q[0] == "shape": s.append('<polygon points="' + " ".join(f"{u:.1f},{v:.1f}" for u, v in q[1]) + f'" fill="{q[2]}"/>')
            else: s.append(f'<ellipse cx="{q[1]:.1f}" cy="{q[2]:.1f}" rx="{q[3]:.1f}" ry="{q[4]:.1f}" fill="{q[5]}"/>')
        s.append("</svg>")
        for k, t in enumerate(text_): s.append(f'<text x="{x}" y="{y + a + 14 + 14 * k}" fill="#d0d8e0" font-family="sans-serif" font-size="12">{escape(t)}</text>')
    return "\n".join(s) + "\n</svg>"


def png(W, H, pictures, path_out):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), "#0c0f14"); d0 = ImageDraw.Draw(im)
    for x, y, l, a, f, text_ in pictures:
        q0 = Image.new("RGB", (l, a), "#161b22"); d = ImageDraw.Draw(q0)
        lim = lambda p: (max(-9999, min(9999, p[0])), max(-9999, min(9999, p[1])))
        for q in f:
            if q[0] == "line": d.line([lim(q[1][0]), lim(q[1][1])], fill=q[2], width=max(1, round(q[3])))
            elif q[0] == "shape": d.polygon([lim(p) for p in q[1]], fill=q[2])
            else: d.ellipse([lim((q[1] - q[3], q[2] - q[4])), lim((q[1] + q[3], q[2] + q[4]))], fill=q[5])
        im.paste(q0, (x, y))
        for k, t in enumerate(text_): d0.text((x, y + a + 3 + 14 * k), t, fill="#d0d8e0")
    im.save(path_out)


if __name__ == "__main__":
    if len(sys.argv) < 3: print(__doc__); sys.exit(2)
    r = sheet(Scene(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))))
    if sys.argv[2].lower().endswith(".png"): png(*r, sys.argv[2])
    else: Path(sys.argv[2]).write_text(svg(*r), encoding="utf-8")
    print(sys.argv[2], f"{r[0]}x{r[1]}, {len(r[2])} pictures")
