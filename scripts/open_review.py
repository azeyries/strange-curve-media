"""Create a prerelease holding the MP4 (private repo, so not public) and a review issue.
The owner approves by adding the label `approved` (works from the GitHub mobile app)."""
import json
import subprocess
import sys
from pathlib import Path

sid, code = sys.argv[1], sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "review"
b = Path("build") / sid
rep = json.loads((b / "report.json").read_text())
script = json.loads(Path(f"content/scripts/{sid}.json").read_text())
tag = f"video-{sid}" if mode == "review" else f"test-{sid}"
files = [str(p) for p in [b / f"{sid}.mp4", b / f"{sid}_contact.jpg", b / f"{sid}_thumb.jpg", b / "report.json"] if p.exists()]
subprocess.run(["gh", "release", "delete", tag, "-y", "--cleanup-tag"], capture_output=True)
subprocess.run(["gh", "release", "create", tag, *files, "--prerelease", "--title", f"{sid} {script['title']}",
                "--notes", "Rendered by the produce workflow. Not published anywhere until approved."], check=True)
if mode != "review":
    print(f"test render: release {tag} only, no review issue")
    sys.exit(0)
qc = rep["qc"]
lines = [f"**{script['title']}** · pillar: {script['pillar']} · {rep['duration']:.1f}s",
         "", f"QC: {'PASSED' if qc['passed'] else 'FAILED'} ({qc['fails']} fails, {qc['warnings']} warnings)", ""]
for r in qc["results"]:
    if r["status"] != "pass":
        lines.append(f"- {r['status'].upper()} `{r['check']}` {r['detail']}")
lines += ["", f"Video + contact sheet: release `{tag}` (Releases tab).", "", "**Sources**"]
lines += [f"- {s['citation']} {s['url']}" for s in script.get("sources", [])]
lines += ["", "**Asset credits**"] + [f"- {c}" for c in rep.get("asset_credits", [])]
lines += ["", "To publish: add the label `approved`. To discard: add `rejected` and close."]
for lab in ("approved", "rejected", "review"):
    subprocess.run(["gh", "label", "create", lab, "--force"], capture_output=True)
subprocess.run(["gh", "issue", "create", "--title", f"Review {sid}: {script['title']}", "--label", "review",
                "--body", "\n".join(lines)], check=True)
