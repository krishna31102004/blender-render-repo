"""Renders one machine's share of the film: every nth picture of the whole list, so that slow and fast shots are spread
evenly. Version 3 also puts the air on at once, so that only small pictures travel; raw ones are kept when asked.

python film-data/share.py <machine> <machines> <out folder>
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
CINEMA = HERE.parent / "apps" / "team" / "cinema"
sys.path.insert(0, str(CINEMA))
job = json.loads((HERE / "render.json").read_text())
os.environ["FILM"] = job.get("film", "a")
import cut  # noqa: E402

machine, machines, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
new = job.get("film") == "v3"
spans, who = (cut.V3, cut.V3_WHO) if new else (cut.spans(), cut.WHO)
if job.get("stills"):  # single pictures: [["crest", 54], ...], counted from 1 as in the script
    frames = [(s, spans[s][1], i - 1) for s, i in job["stills"]]
else:
    frames = [(s, spans[s][1], i) for s in job.get("shots") or spans for i in range(job.get("first", 0) % job["every"], spans[s][1], job["every"])]
mine, failed, times = frames[machine::machines], [], {}
for shot, count, i in mine:
    one = [str(CINEMA / who.get(shot, "shoot.py")), str(HERE / "car.npz"), str(HERE), str(out), shot]
    one += ["--run", str(count), str(i), str(i), "1"]
    one += ["--wide", str(job["wide"]), "--samples", str(job.get("more", {}).get(shot, job["samples"]))]
    for again in range(3):  # a crash costs one picture's time, not the film
        begun = time.time()
        done = subprocess.run([sys.executable, *one], check=False, capture_output=True, text=True)
        if (out / shot / f"{i:04}.png").exists():
            break
        print(f"--- {shot} {i}, try {again + 1}\n{done.stdout[-600:]}\n{done.stderr[-1500:]}", flush=True)
    else:
        failed.append(f"{shot} {i}")
        continue
    drew = re.search(r"rendered in ([0-9.]+)", done.stdout)
    times[f"{shot} {i}"] = [round(time.time() - begun, 1), float(drew[1]) if drew else 0]
    if new:
        subprocess.run([sys.executable, str(CINEMA / "air3.py"), str(out / "done"), str(out / shot / f"{i:04}.exr")], check=False)
        if not job.get("raw"):
            (out / shot / f"{i:04}.exr").unlink()
(out / "done").mkdir(parents=True, exist_ok=True)
(out / "done" / f"times-{machine}.json").write_text(json.dumps(times))
print(f"machine {machine}: {len(mine)} pictures, missing: {failed}")
sys.exit(1 if failed else 0)
