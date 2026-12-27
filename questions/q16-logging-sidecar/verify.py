from kcheck import *

c = Checker()
ns = "q16-stadium"


def reader(d):
    sp = pod_spec(d) or {}
    native = [x for x in sp.get("initContainers") or [] if x.get("restartPolicy") == "Always"]
    return next((x for x in (sp.get("containers") or []) + native if x["name"] == "gate-log"), None)


def shown():
    # the newest ready Pod whose gate-log prints the jam message
    for p in pods_of(ns, "app=turnstiles"):
        if is_ready(p) and "JAMMED" in logs(ns, jp(p, "metadata.name"), "gate-log"):
            return True
    return False


d = get("deploy", "turnstiles", ns)
s, app = reader(d), container(d, "counter")
vols = lambda x: {m["name"] for m in jp(x, "volumeMounts", []) or []}
shared = bool(vols(s) & vols(app))
c.check("gate-log and counter use the same volume", shared, f"gate-log mounts {sorted(vols(s))}, counter mounts {sorted(vols(app))}" if s else "no container gate-log", weight=2)
ok = shared and s.get("image") == "busybox:1.36" and bool(wait_until(shown, 25))
c.check("kubectl logs of gate-log shows the gate log", ok, f"image={jp(s, 'image')}, the logs of gate-log do not show the file" if s else "no container gate-log", weight=3)
c.check("the Deployment is ready", ok and wait_until(lambda: deploy_ready(ns, "turnstiles"), 30), ready_info(d, 1) if ok else "checked once the gate log is visible")
cmd = " ".join((jp(app, "command", []) or []) + (jp(app, "args", []) or []))
same = (jp(app, "image") == "busybox:1.36" and ">> /data/gates.log" in cmd and "gate 27: JAMMED" in cmd
        and [(m["name"], m["mountPath"].rstrip("/")) for m in jp(app, "volumeMounts", []) or []] == [("data", "/data")])
c.check("container counter was not changed", ok and same, "container counter differs from the original" if ok else "checked once the gate log is visible")
a = (read("jammed.txt") or "").strip()
c.check("jammed.txt names the jammed gate", a == "27", f"file contains {a[:40]!r}" if a else "jammed.txt is missing or empty", weight=2)
c.done()
