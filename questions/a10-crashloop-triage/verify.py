from kcheck import *
c = Checker()


def pod_state(p):
    if not p:
        return "Pod not found"
    why = [f"{s.get('name')}: {r}" for s in jp(p, "status.containerStatuses", []) or []
           for r in [jp(s, "state.waiting.reason") or jp(s, "state.terminated.reason")] if r]
    return f"phase={jp(p, 'status.phase')}, Ready={is_ready(p)} {'; '.join(why)}".strip()


ns = "a10-triage"


def cpu_m(v):
    v = str(v)
    return int(v[:-1]) if v.endswith("m") else int(float(v) * 1000)


def up(name):
    p = get("pod", name, ns)
    return bool(p and jp(p, "status.phase") == "Running" and is_ready(p))


# one shared wait so a fresh (broken) setup is graded quickly
wait_until(lambda: up("p1") and up("p2") and up("p3"), 40)


def running(name):
    return up(name)


p1 = get("pod", "p1", ns)
c.check("p1 Running and Ready", bool(running("p1")), pod_state(get('pod','p1',ns)), weight=2)
rc, out = exec_(ns, "p1", ["printenv", "MODE"])
c.check("p1 gets MODE=batch from ConfigMap p1-cfg", rc == 0 and out.strip() == "batch", f"printenv MODE in p1: exit={rc}, value={out.strip()[:80]!r} (want 'batch')", weight=2)
p1 = get("pod", "p1", ns)
env = jp(container(p1), "env", []) or []
envfrom = jp(container(p1), "envFrom", []) or []
c.check("p1 reads it from the ConfigMap (not hard-coded)",
        any(jp(e, "valueFrom.configMapKeyRef.name") == "p1-cfg" for e in env) or any(jp(e, "configMapRef.name") == "p1-cfg" for e in envfrom),
        f"no env configMapKeyRef or envFrom for p1-cfg; literal MODE value={next((e.get('value') for e in env if e.get('name') == 'MODE'), None)!r}")

p2 = get("pod", "p2", ns)
c.check("p2 Running and Ready", bool(running("p2")), pod_state(get('pod','p2',ns)), weight=2)
c.check("p2 image is nginx:1.27-alpine", jp(container(get("pod", "p2", ns)), "image") == "nginx:1.27-alpine", f"p2 image={jp(container(p2),'image')!r} (want 'nginx:1.27-alpine')")

p3 = get("pod", "p3", ns)
c.check("p3 Running and Ready", bool(running("p3")), pod_state(get('pod','p3',ns)), weight=2)
req = jp(container(get("pod", "p3", ns)), "resources.requests.cpu")
c.check("p3 cpu request is sane (> 0 and <= 1 core)", req is not None and 0 < cpu_m(req) <= 1000, f"p3 resources.requests.cpu={req!r} (want more than 0, at most 1 core)")

ok = get("pod", "ok", ns)
c.check("pod ok still Running", jp(ok, "status.phase") == "Running", "Pod ok not found" if ok is None else f"Pod ok phase={jp(ok,'status.phase')} (want Running)")
eph = jp(ok, "spec.ephemeralContainers", []) or []
c.check("pod ok has an ephemeral busybox container", any(str(e.get("image", "")).startswith("busybox") for e in eph),
        f"ephemeral container images={[e.get('image') for e in eph]} (want a busybox image)", weight=3)
d = read("debug.txt") or ""
c.check("debug.txt holds the page fetched from localhost (nginx welcome page)", "Welcome to nginx" in d, "debug.txt does not contain 'Welcome to nginx'" if d else "debug.txt is missing or empty", weight=2)

causes = {}
for l in (read("causes.txt") or "").splitlines():
    if "=" in l:
        a, b = l.split("=", 1)
        causes[a.strip()] = b.strip().lower()
c.check("causes.txt: p1=config, p2=image, p3=resources", causes == {"p1": "config", "p2": "image", "p3": "resources"}, "causes.txt: " + ", ".join(f"{k}={causes.get(k)!r} (want {v})" for k, v in (("p1", "config"), ("p2", "image"), ("p3", "resources")) if causes.get(k) != v)[:180], weight=2)
c.done()
