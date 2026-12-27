from kcheck import *

c = Checker()
import subprocess
import tarfile
ns, IMG = "q11-press", "localhost:5001/release-notes:2.0"
df = [l.split("#")[0].split() for l in (read("image/Dockerfile") or "").splitlines()]
c.check("Dockerfile sets CHANNEL", any(l[:1] == ["ENV"] and "stable-42" in " ".join(l) and "CHANNEL" in " ".join(l) for l in df), "no ENV line sets CHANNEL to stable-42")
c.check("Dockerfile sets the user", any(l[:1] == ["USER"] and l[1:2] and l[1].split(":")[0] == "1001" for l in df), "no USER line with 1001")
out = subprocess.run(["curl", "-s", "-m", "5", "localhost:5001/v2/release-notes/tags/list"], capture_output=True, text=True).stdout
p = wait_until(lambda: (lambda x: x if is_ready(x) else None)(get("pod", "release-notes", ns)), 30) or get("pod", "release-notes", ns)
c.check("the image is in the registry", '"2.0"' in out, f"registry answered {out.strip()[:80]!r}", weight=2)
try:
    with tarfile.open(course("release-notes.tar")) as t:
        tags = json.load(t.extractfile("manifest.json"))[0].get("RepoTags") or []
    why = f"the archive contains {tags}"
except Exception as e:
    tags, why = [], f"cannot read release-notes.tar ({type(e).__name__})"
c.check("release-notes.tar contains the image", IMG in tags, why, weight=2)
c.check("Pod release-notes runs the image", is_ready(p) and jp(container(p), "image") == IMG,
        "Pod release-notes not found" if p is None else f"phase={jp(p, 'status.phase')}, image={jp(container(p), 'image')}", weight=2)
live = wait_until(lambda: logs(ns, "release-notes"), 10) or "" if p else ""
c.check("the running image has both changes", "stable-42, published by user 1001" in live, f"log: {live.strip().splitlines()[-1][:80]!r}" if live.strip() else "the Pod has no logs", weight=2)
f = read("pod.log") or ""
c.check("pod.log holds the logs of the Pod", "release notes for stable-42" in f, f"file starts with {f.strip()[:60]!r}" if f else "pod.log is missing or empty")
c.done()
