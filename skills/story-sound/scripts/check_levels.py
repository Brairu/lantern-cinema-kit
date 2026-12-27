"""Compares how loud a group of sounds is. Only reads. Needs Python 3 and FFmpeg.

  python check_levels.py steps/*.wav                  are they close to each other?
  python check_levels.py steps/*.wav --within 4       accept up to 4 dB from the middle (default 3)
  python check_levels.py mix.wav --target -14         how far is the whole mix from a target, in LUFS

moment: the loudest 0.4 second, the fair way to compare a door slam with a long rain.
whole:  loudness of the whole file (integrated). Not given for sounds under 3 seconds.
peak:   true peak. Above -1 dBTP the file may distort when it's compressed for the web.
Exits with code 1 if something is out. Numbers help you find a problem; your ear decides.
"""
import argparse
import re
import statistics
import subprocess
import sys
from pathlib import Path

PEAK_MAX = -1.0       # dBTP
SILENT = -70.0        # below this, the meter hears nothing


def measure(path):
    """{'length', 'moment', 'whole', 'peak'} of one file. One second of silence is added, or the meter can't see very short sounds"""
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "apad=pad_dur=1,ebur128=peak=true:framelog=info", "-f", "null", "-"]
    try: r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError: raise SystemExit("FFmpeg was not found. Install it and try again: https://ffmpeg.org")
    if r.returncode: raise ValueError((r.stderr.strip().splitlines() or ["unreadable file"])[-1])
    frames = [(float(t), float(m)) for t, m in re.findall(r"t:\s*([\d.]+).*?\bM:\s*(-?[\d.]+)", r.stderr)]
    summary = r.stderr[r.stderr.rfind("Summary:"):]
    whole, peak = re.search(r"I:\s*(-?[\d.]+) LUFS", summary), re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    length = int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else max(0.0, (frames[-1][0] if frames else 0) - 1)
    moment = max((m for _, m in frames), default=-120.0)
    return {"length": length, "moment": moment, "whole": float(whole.group(1)) if whole and length >= 3 else None,
            "peak": float(peak.group(1)) if peak else float("-inf")}


def judge(sounds, within=3.0, target=None):
    """sounds = {name: measure}. Returns (rows, all_good); each row is (name, measure, gain that fixes it, words)"""
    heard = [s["moment"] for s in sounds.values() if s["moment"] > SILENT]
    middle = statistics.median(heard) if heard else None
    rows = []
    for name, s in sounds.items():
        words, gain = [], 0.0
        if s["moment"] <= SILENT: words.append("silent")
        elif target is not None:
            if s["whole"] is None: words.append("too short to compare with a target")
            else:
                gain = target - s["whole"]
                if abs(gain) > 1: words.append(f"{abs(gain):.1f} dB {'below' if gain > 0 else 'above'} the target")
        else:
            gain = middle - s["moment"]
            if abs(gain) > within: words.append(f"{abs(gain):.1f} dB {'quieter' if gain > 0 else 'louder'} than the group")
        if s["peak"] > PEAK_MAX: words.append(f"peak too high ({s['peak']:+.1f} dBTP)")
        elif gain > 0 and words and s["peak"] + gain > PEAK_MAX: words.append("raising it that much would distort: lower the others instead")
        rows.append((name, s, gain, words))
    return rows, not any(w for *_, w in rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+"); p.add_argument("--within", type=float, default=3.0); p.add_argument("--target", type=float)
    a = p.parse_args(argv); sounds, bad = {}, False
    for f in a.files:
        try: sounds[f] = measure(f)
        except ValueError as e: print(f"can't read {f}: {e}"); bad = True
    if not sounds: return 1
    rows, good = judge(sounds, a.within, a.target); wide = max(len(Path(n).name) for n in sounds)
    print(f"{'file':<{wide}}  seconds  moment   whole    peak")
    for name, s, gain, words in rows:
        whole = f"{s['whole']:6.1f}" if s["whole"] is not None else "     -"
        print(f"{Path(name).name:<{wide}}  {s['length']:7.1f}  {s['moment']:6.1f}  {whole}  {s['peak']:6.1f}  " + ("ok" if not words else "; ".join(words) + (f"  (try {gain:+.1f} dB)" if abs(gain) > .05 and "silent" not in words else "")))
    return 0 if good and not bad else 1


if __name__ == "__main__": sys.exit(main())
