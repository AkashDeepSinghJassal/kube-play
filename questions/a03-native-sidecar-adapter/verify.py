import re
from kcheck import *
c = Checker()


def pod_state(p):
    if not p:
        return "Pod not found"
    why = [f"{s.get('name')}: {r}" for s in jp(p, "status.containerStatuses", []) or []
           for r in [jp(s, "state.waiting.reason") or jp(s, "state.terminated.reason")] if r]
    return f"phase={jp(p, 'status.phase')}, Ready={is_ready(p)} {'; '.join(why)}".strip()
def mount_problems(cs, vols):
    bad = []
    for x in cs:
        if x.get("image") != "busybox:1.36":
            bad.append(f"{x.get('name')} image={x.get('image')} (want busybox:1.36)")
        if not any(m.get("mountPath") == "/logs" for m in x.get("volumeMounts", [])):
            bad.append(f"{x.get('name')} has no mount at /logs")
    if not any("emptyDir" in v for v in vols):
        bad.append("no emptyDir volume")
    return "; ".join(bad)[:190] or "no containers found"


ns = "a03-orbit"
pod = get("pod", "app", ns)
c.check("Pod app exists", pod is not None, "not found")
inits = {i["name"]: i for i in jp(pod, "spec.initContainers", []) or []}
mains = [m["name"] for m in jp(pod, "spec.containers", []) or []]
c.check("init container prep (runs to completion)", "prep" in inits and not inits["prep"].get("restartPolicy"),
        f"prep restartPolicy={inits['prep'].get('restartPolicy')!r} (want none)" if "prep" in inits else f"initContainers={list(inits)} (want prep)")
c.check("log-adapter is a native sidecar (initContainer with restartPolicy Always)",
        jp(inits.get("log-adapter"), "restartPolicy") == "Always", f"log-adapter restartPolicy={jp(inits.get('log-adapter'),'restartPolicy')!r} (want 'Always')" if "log-adapter" in inits else f"log-adapter is not an initContainer; initContainers={list(inits)} containers={mains}", weight=3)
c.check("main container writer", "writer" in mains, f"containers={mains} (want writer)")
allc = list(inits.values()) + (jp(pod, "spec.containers", []) or [])
c.check("all containers use busybox:1.36 and mount an emptyDir at /logs",
        bool(allc) and all(x.get("image") == "busybox:1.36" and any(m.get("mountPath") == "/logs" for m in x.get("volumeMounts", [])) for x in allc)
        and any("emptyDir" in v for v in jp(pod, "spec.volumes", []) or []), mount_problems(allc, jp(pod, "spec.volumes", []) or []))
ok = wait_until(lambda: is_ready(get("pod", "app", ns)), 60)
c.check("Pod Running and Ready", ok, pod_state(get('pod','app',ns)), weight=2)
rc, out = exec_(ns, "app", ["cat", "/logs/init.txt"], "writer")
c.check("/logs/init.txt contains ready", rc == 0 and out.strip() == "ready", f"cat /logs/init.txt: exit={rc}, content={out.strip()[:80]!r} (want 'ready')")
def jsonlines():
    rc, o = exec_(ns, "app", ["cat", "/logs/json.log"], "writer")
    ls = [l for l in o.splitlines() if l.strip()]
    return ls if rc == 0 and len(ls) >= 2 else None
js = wait_until(jsonlines, 30, 3) or []
pat = re.compile(r'^\{"line":\s*"event \d{10}"\}$')
c.check("json.log has lines of the form {\"line\":\"event <ts>\"}", bool(js) and all(pat.match(l) for l in js),
        f"bad line in /logs/json.log: {next((l for l in js if not pat.match(l)), '')[:90]!r}" if js else "/logs/json.log had fewer than 2 lines after 30s", weight=3)
rc, raw = exec_(ns, "app", ["cat", "/logs/raw.log"], "writer")
rawl = [l for l in raw.splitlines() if l.strip()]
c.check("raw.log keeps growing with event lines", len(rawl) >= 2 and all(re.match(r"^event \d{10}$", l) for l in rawl), f"/logs/raw.log has {len(rawl)} lines, first {str(rawl[:2])[:80]} (want 2+ lines like 'event <10-digit timestamp>')")
pod = get("pod", "app", ns)
sts = {s["name"]: s for s in jp(pod, "status.initContainerStatuses", []) or []}
c.check("log-adapter running, prep terminated",
        "running" in (jp(sts.get("log-adapter"), "state", {}) or {}) and "terminated" in (jp(sts.get("prep"), "state", {}) or {}),
        f"log-adapter state={list(jp(sts.get('log-adapter'),'state',{}) or {})} (want running), prep state={list(jp(sts.get('prep'),'state',{}) or {})} (want terminated)")
c.done()
