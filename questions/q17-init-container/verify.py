from kcheck import *

c = Checker()
ns = "q17-theatre"
d = get("deploy", "programme", ns)
inits = jp(d, "spec.template.spec.initContainers", []) or []
names = [x["name"] for x in inits]
wait = next((x for x in inits if x["name"] == "wait"), None)
stamp = next((x for x in inits if x["name"] == "stamp"), None)

svc = get("svc", "scripts", ns)
port = 80 in [p.get("port") for p in jp(svc, "spec.ports", []) or []]
c.check("a Service on port 80 has the name that wait looks for", port,
        f"ports of the Service: {[p.get('port') for p in jp(svc, 'spec.ports', [])]}" if svc else "what wait is looking for does not exist yet", weight=2)
answers = port and wait_until(lambda: "Welcome to nginx" in curl("http://scripts.q17-theatre/")[1], 15)
c.check("it leads to the Pods that should answer", answers,
        "no answer from the right Pods on port 80" if port else "checked once the object on port 80 exists", weight=2)

untouched = bool(wait) and wait.get("image") == "busybox:1.36" and "nslookup scripts.q17-theatre.svc.cluster.local" in \
    " ".join((wait.get("command") or []) + (wait.get("args") or []))
progress = port or stamp is not None
c.check("init container wait is still there, unchanged", progress and untouched,
        "wait is missing or was changed" if progress else "checked once work has started")
c.check("init container stamp (busybox:1.36) exists", jp(stamp, "image") == "busybox:1.36",
        f"image={stamp.get('image')}" if stamp else "no init container stamp", weight=2)
order = bool(wait) and bool(stamp) and names.index("wait") < names.index("stamp")
c.check("stamp runs after wait", order, f"init containers in order: {names}" if stamp else "no init container stamp")
mounts = {m["mountPath"].rstrip("/"): m["name"] for m in jp(stamp, "volumeMounts", []) or []}
vol = next((v for v in jp(d, "spec.template.spec.volumes", []) or [] if v["name"] == "pages"), None)
c.check("stamp mounts the volume pages at /pages", mounts.get("/pages") == "pages" and "emptyDir" in (vol or {}),
        f"mounts={mounts}" if stamp else "no init container stamp")
# a Pod that looked the name up before the Service existed may need half a minute (DNS caches "not found")
ok = bool(stamp) and answers and wait_until(lambda: deploy_ready(ns, "programme"), 35)
c.check("the rollout is finished", ok, ready_info(d, 1) if stamp and answers else "checked once the Service works and stamp exists")
url = "http://programme.q17-theatre/"
body = bool(ok) and wait_until(lambda: "doors open at 19:30" in curl(url)[1], 10)
c.check("the Service programme returns the new text", body,
        f"the Service returned {curl(url)[1].strip()[:80]!r}" if ok else "checked once the rollout is finished", weight=3)
c.done()
