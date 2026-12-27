#!/usr/bin/env python3
"""Write the ffmpeg filter graphs for the final look: grade + captions.

Outputs (in the given output dir):
  vf_ass.txt   grade + libass captions (fallback)
  vf_draw.txt  grade + chained drawtext captions using Poppins-ExtraBold.ttf
"""
import json
import sys
from pathlib import Path

GRADE = (
    "eq=contrast=1.10:brightness=-0.012:saturation=1.22:gamma=0.99,"
    "colorbalance=rs=-0.04:bs=0.05:rm=0.05:bm=-0.035:rh=0.03:bh=-0.02,"
    "curves=master='0/0 0.25/0.23 0.75/0.80 1/1',"
    "unsharp=5:5:0.75:5:5:0.0,"
    "vignette=angle=PI/4.5,"
    "noise=alls=5:allf=t+u"
)


def esc_drawtext(s):
    s = s.replace("'", "\u2019")
    out = []
    for ch in s:
        if ch in "\\:%,[]":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def main():
    timing_path = Path(sys.argv[1] if len(sys.argv) > 1 else "output/v2/timing.json")
    out_dir = Path(sys.argv[2] if len(sys.argv) > 2 else "output/v2")
    font = sys.argv[3] if len(sys.argv) > 3 else "assets/fonts/Poppins-ExtraBold.ttf"
    t = json.loads(timing_path.read_text(encoding="utf-8"))
    cues = t.get("captions", [])
    out_dir.mkdir(parents=True, exist_ok=True)
    # libass variant
    (out_dir / "vf_ass.txt").write_text(
        f"{GRADE},ass=output/v2/captions.ass:fontsdir=assets/fonts", encoding="utf-8")
    # drawtext variant (explicit font file, no fontconfig lookup)
    parts = [GRADE]
    for c in cues:
        txt = esc_drawtext(str(c["text"]).replace("\n", " "))
        s = float(c["start"])
        e = float(c["end"])
        parts.append(
            "drawtext="
            f"fontfile={font}:"
            f"text='{txt}':"
            "fontsize=78:fontcolor=white:"
            "borderw=6:bordercolor=black@0.92:"
            "shadowx=0:shadowy=5:shadowcolor=black@0.55:"
            "x=(w-text_w)/2:y=h*0.705:"
            f"enable='between(t,{s:.2f},{e:.2f})'"
        )
    (out_dir / "vf_draw.txt").write_text(",".join(parts), encoding="utf-8")
    print(f"FILTERS_WRITTEN cues={len(cues)} grade_len={len(GRADE)}")


if __name__ == "__main__":
    main()
