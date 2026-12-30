"""Binary Pot image pipeline — exact validated chain, generalized for end users.

Reproduces the 144 released overlay JPEGs from the user's own original game
archives. Byte-parity with the released 1.2.0 pack was proven on the build
host (144/144) using Python 3.12 + Pillow 13 + numpy 2.5 + opencv 5.1 with
the bundled DejaVu fonts; the pipeline is deterministic given the same input
pixels and fonts.

Chain (validated order):
  1. pass-1 job-driven typesets (typeset_job.py + job-*.json specs)
  2. scripted passes in dependency order (logo tiles before memories, etc.)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


# pass-2+ scripts in validated dependency order
SCRIPT_ORDER = [
    "typeset_dates.py", "typeset_date0321.py", "typeset_ps_sys.py",
    "typeset_logo_tiles.py",   # produces mem_huta consumed by typeset_memories
    "typeset_memories.py",
    "typeset_sm_comments.py", "typeset_sm_bg.py",
    "typeset_cg_gallery.py", "typeset_civic_endings.py",
    "typeset_eve_mil.py", "typeset_eve_sat03.py",
    "typeset_staffroll.py", "typeset_titles.py", "typeset_omake_index.py",
    "typeset_system_backgrounds.py",
]

# archives that hold the input originals, mapped to gfx-orig subdirs
ARCHIVE_SUBDIRS = {"arc.nsa": "arc", "arc1.nsa": "arc1", "arc8.nsa": "arc8", "arc9.nsa": "arc9"}


def run(bp_work: Path, log) -> dict:
    """Run the pipeline inside bp_work, which must already contain:
       gfx-orig/<sub>/<name>.jpg  (extracted originals)
       the copied render scripts + job-*.json files at the root
    Returns {name: path} of produced overlays.
    """
    def runscript(script, *args):
        r = subprocess.run([sys.executable, str(bp_work / script)] + list(args),
                           capture_output=True, text=True, cwd=str(bp_work))
        if r.returncode:
            print(r.stdout[-1500:])
            print(r.stderr[-2500:], file=sys.stderr)
            raise RuntimeError(f"Binary Pot render step failed: {script}")
        return r

    # pass-1 job-driven typesets: every job file without a 'mode' key is a
    # typeset_job.py spec; the job name matches the source file in gfx-orig.
    count = 0
    for j in sorted(bp_work.glob("job-*.json")):
        spec = json.loads(j.read_text(encoding="utf-8"))
        if "mode" in spec or "regions" not in spec:
            continue  # documentation entries for script-driven outputs
        name = j.stem[4:]
        src = None
        sub = None
        for s in ["arc", "arc1", "arc8", "arc9"]:
            cand = bp_work / "gfx-orig" / s / (name + ".jpg")
            if cand.exists():
                src = cand
                sub = s
                break
        if src is None:
            raise RuntimeError(f"pass-1 job {j.name}: no source image in gfx-orig")
        out = bp_work / "gfx-work" / sub / (name + ".jpg")
        out.parent.mkdir(parents=True, exist_ok=True)
        runscript("typeset_job.py", str(src), str(j), str(out))
        count += 1
    log(f"pass-1 job typesets: {count}")

    # pass-2 scripted passes
    for script in SCRIPT_ORDER:
        runscript(script)
    log(f"pass-2 scripted typesets: {len(SCRIPT_ORDER)} scripts")

    # collect
    outputs = {}
    for sub in ["arc", "arc1", "arc8", "arc9"]:
        d = bp_work / "gfx-work" / sub
        if d.exists():
            for p in sorted(d.glob("*.jpg")):
                outputs[p.name] = p
    return outputs


# inputs the pipeline needs, as gfx-orig relative paths. The packager fills
# the sha256s; at runtime the extractor verifies against the user's archives.
def needed_inputs(workspace_gfx_orig: Path) -> list[dict]:
    items = []
    for sub in ["arc", "arc1", "arc8", "arc9"]:
        d = workspace_gfx_orig / sub
        if not d.exists():
            continue
        for f in sorted(d.iterdir()):
            items.append({
                "archive": sub + ".nsa",
                "entry": f.name,
                "dest": f"gfx-orig/{sub}/{f.name}",
            })
    return items
