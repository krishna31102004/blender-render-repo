"""Renders one machine's share of the film: every nth frame of the whole list, so that slow and
fast shots are spread evenly.

python film-data/share.py <machine> <machines> <out folder>
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
CINEMA = HERE.parent / "apps" / "team" / "cinema"
sys.path.insert(0, str(CINEMA))
job = json.loads((HERE / "render.json").read_text())
os.environ["FILM"] = job.get("film", "a")
import cut  # noqa: E402

machine, machines, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
spans = cut.spans()
if job.get("stills"):  # single pictures: [["crest", 54], ...], counted from 1 as in the script
    frames = [(s, spans[s][1], i - 1) for s, i in job["stills"]]
else:
    frames = [(s, spans[s][1], i) for s in job["shots"] for i in range(0, spans[s][1], job["every"])]
failed = 0
for shot, count, i in frames[machine::machines]:
    one = [str(CINEMA / cut.WHO.get(shot, "shoot.py")), str(HERE / "car.npz"), str(HERE), out, shot]
    one += ["--run", str(count), str(i), str(i), "1"]
    one += ["--wide", str(job["wide"]), "--samples", str(job["samples"])]
    for _ in range(3):  # a crash costs one frame's time, not the film
        subprocess.run([sys.executable, *one], check=False)
        if (Path(out) / shot / f"{i:04}.png").exists():
            break
    else:
        failed += 1
        print(f"MISSING {shot} {i}")
print(f"machine {machine}: {len(frames[machine::machines])} frames, {failed} missing")
sys.exit(1 if failed else 0)
