import subprocess
from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a08-helm"


def helm(*a):
    p = subprocess.run(["helm", "--kube-context", KCTX, "-n", ns, *a], capture_output=True, text=True)
    return p.returncode, p.stdout


def hjson(*a):
    rc, out = helm(*a, "-o", "json")
    try:
        return json.loads(out) if rc == 0 else None
    except Exception:
        return None


hist = hjson("history", "shop") or []
revs = {r["revision"]: r for r in hist}
c.check("release shop has 3 revisions", len(hist) == 3, f"revisions found: {sorted(revs)[:8]} (want 1, 2 and 3)")
r2 = revs.get(2, {})
c.check("revision 2 used chart webapp-1.2.0", r2.get("chart") == "webapp-1.2.0", f"revision 2 chart={r2.get('chart')!r} (want 'webapp-1.2.0')", weight=2)
v2 = hjson("get", "values", "shop", "--revision", "2") or {}
c.check("revision 2 set service.type=NodePort", jp(v2, "service.type") == "NodePort", f"revision 2 service.type={jp(v2,'service.type')!r} (want 'NodePort')")
c.check("revision 2 kept replicaCount=2 and image.tag=1.26-alpine",
        v2.get("replicaCount") == 2 and jp(v2, "image.tag") == "1.26-alpine", "revision 2 values: " + diff(("replicaCount", v2.get("replicaCount"), 2), ("image.tag", jp(v2, "image.tag"), "1.26-alpine")), weight=2)
vf = read("prod-values.yaml") or ""
c.check("prod-values.yaml sets service.type NodePort", "NodePort" in vf and "type" in vf and "service" in vf, "prod-values.yaml does not set service.type: NodePort" if vf else "prod-values.yaml is missing or empty")
cur = [r for r in hist if r.get("status") == "deployed"]
c.check("current revision is 3 (rollback to 1), webapp-1.0.0, deployed",
        len(cur) == 1 and cur[0]["revision"] == 3 and cur[0]["chart"] == "webapp-1.0.0",
        f"deployed (revision, chart)={[(r['revision'], r['chart']) for r in cur]} (want revision 3, webapp-1.0.0)", weight=3)
cv = hjson("get", "values", "shop") or {}
c.check("rolled back values: replicaCount=2, image.tag=1.26-alpine, no NodePort",
        cv.get("replicaCount") == 2 and jp(cv, "image.tag") == "1.26-alpine" and jp(cv, "service.type") != "NodePort",
        f"current values: replicaCount={cv.get('replicaCount')!r} (want 2), image.tag={jp(cv,'image.tag')!r} (want '1.26-alpine'), service.type={jp(cv,'service.type')!r} (want not NodePort)")
svc = get("svc", "shop", ns)
c.check("Service shop is ClusterIP again", jp(svc, "spec.type") == "ClusterIP", f"Service shop spec.type={jp(svc, 'spec.type')!r} (want 'ClusterIP')")
ok = wait_until(lambda: jp(get("deploy", "shop", ns), "status.readyReplicas") == 2 and jp(get("deploy", "shop", ns), "status.replicas") == 2, 60)
c.check("Deployment shop has 2 ready replicas", bool(ok), "Deployment shop did not reach replicas=2 with readyReplicas=2 within 60s")
h = read("history.txt") or ""
rows = [l for l in h.splitlines() if l.split() and l.split()[0].isdigit()]
c.check("history.txt has all 3 revisions incl. the rollback", len(rows) == 3 and "Rollback to 1" in h and "1.2.0" in h,
        f"history.txt: {len(rows)} revision rows (want 3), 'Rollback to 1' present={'Rollback to 1' in h}, '1.2.0' present={'1.2.0' in h}", weight=2)
rv = (read("rev2-chart.txt") or "").strip()
c.check("rev2-chart.txt contains 1.2.0", rv in ("1.2.0", "webapp-1.2.0"), f"rev2-chart.txt={rv[:80]!r} (want 1.2.0)", weight=2)
c.done()
