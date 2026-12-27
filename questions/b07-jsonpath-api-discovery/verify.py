from kcheck import *
c = Checker()
ns = "b07-fleet"

pods = [p for p in items("pods", ns) if not p["metadata"].get("deletionTimestamp")]
ts = {p["metadata"]["name"]: p["metadata"]["creationTimestamp"] for p in pods}


def lines(rel):
    t = read(rel)
    if t is None:
        return None
    return [l.strip().removeprefix("pod/") for l in t.splitlines() if l.strip()]


c.check("namespace still has the expected Pods", len(pods) >= 6, f"only {len(pods)} Pods in b07-fleet (want at least 6): {list(ts)}"[:200])

a = lines("pods-by-age.txt")
ok = a is not None and sorted(a) == sorted(ts) and all(ts[a[i]] <= ts[a[i + 1]] for i in range(len(a) - 1))
c.check("pods-by-age.txt lists every Pod, oldest first", ok, "pods-by-age.txt missing" if a is None else f"missing={[n for n in ts if n not in a]}, unexpected={[n for n in a if n not in ts]}"[:200] if sorted(a) != sorted(ts) else f"wrong order; got {a}, want {sorted(ts, key=ts.get)}"[:300])

img = lines("images.txt")
want_img = sorted({x["image"] for p in pods for x in jp(p, "spec.containers", [])})
c.check("images.txt: unique images, sorted", img == want_img, f"got {img}, want {want_img}")

cols = [l.split() for l in (read("cols.txt") or "").splitlines() if l.strip()]
want_rows = sorted([p["metadata"]["name"], jp(p, "spec.containers.0.image"), jp(p, "spec.nodeName") or "<none>"] for p in pods)
c.check("cols.txt has the header NAME IMAGE NODE", bool(cols) and cols[0] == ["NAME", "IMAGE", "NODE"],
        f"header={cols[0] if cols else None} (want ['NAME', 'IMAGE', 'NODE'])")
c.check("cols.txt rows match the live Pods (name, image, node)", len(cols) > 1 and sorted(cols[1:]) == want_rows,
        "cols.txt has no data rows" if len(cols) <= 1 else f"missing or wrong rows={[r for r in want_rows if r not in cols[1:]][:2]}, unexpected={[r for r in cols[1:] if r not in want_rows][:2]}"[:300])

pend = lines("pending.txt")
want_p = sorted(p["metadata"]["name"] for p in pods if jp(p, "status.phase") == "Pending")
c.check("pending.txt names the Pending Pods", pend is not None and bool(want_p) and sorted(pend) == want_p,
        f"got {pend}, want {want_p}")

rc, out, _ = kubectl("api-resources", "--no-headers")
want_api = {}
for l in out.splitlines():
    f = l.split()
    if len(f) >= 4 and f[-1] in ("CronJob", "Ingress", "HorizontalPodAutoscaler") and f[-1] not in want_api:
        want_api[f[-1]] = f[-3]
exp = sorted(f"{k}={v}" for k, v in want_api.items())
got = lines("api.txt")
c.check("api.txt has Kind=apiVersion for CronJob, Ingress, HorizontalPodAutoscaler (preferred)",
        len(exp) == 3 and got is not None and sorted(x.replace(" ", "") for x in got) == exp, f"got {got}, want {exp}", weight=2)
c.done()
