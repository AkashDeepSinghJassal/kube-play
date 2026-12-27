from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m06-orders"

# ---- fault 1: Service selector
svc = get("svc", "db", ns)
dbpods = pods_of(ns, "app=db")
sel = jp(svc, "spec.selector", {}) or {}
c.check("Service db selector matches the db Pods", bool(sel) and bool(dbpods) and
        all(all((p["metadata"].get("labels") or {}).get(k) == v for k, v in sel.items()) for p in dbpods),
        "Service db not found or has no selector" if not sel else "no Pods with label app=db" if not dbpods else f"Service selector={sel} does not match db Pod labels={dbpods[0]['metadata'].get('labels')}"[:220], weight=2)

# ---- fault 2: readiness probe
db = get("deploy", "db", ns)
c.check("db image is still nginx:1.27-alpine", jp(container(db, "db"), "image") == "nginx:1.27-alpine",
        "Deployment db has no container db" if container(db, "db") is None else f"image={jp(container(db,'db'),'image')!r} (want 'nginx:1.27-alpine')")
c.check("db Pod becomes Ready (readiness probe passes)",
        bool(wait_until(lambda: deploy_ready(ns, "db"), 60)), f"db not Ready within 60s; readinessProbe httpGet when first read={jp(container(db,'db'),'readinessProbe.httpGet')}"[:200], weight=2)

ep = items("endpointslices", ns, "kubernetes.io/service-name=db")
ips = [a for sl in ep for e in sl.get("endpoints", []) or [] if (e.get("conditions") or {}).get("ready", True) for a in e.get("addresses", [])]
c.check("Service db has a ready endpoint", len(ips) == 1, f"ready endpoints of Service db={ips} (want exactly 1)", weight=2)

# ---- orders and init container
o = get("deploy", "orders", ns)
wd = container(o, "wait-db", init=True)
c.check("init container wait-db kept (busybox:1.36, not a sidecar)",
        wd is not None and wd.get("image") == "busybox:1.36" and not wd.get("restartPolicy") and "http://db" in " ".join(wd.get("command", []) + wd.get("args", [])),
        "no init container wait-db in Deployment orders" if wd is None else wrong(("image", wd.get("image"), "busybox:1.36"), ("restartPolicy", wd.get("restartPolicy"), None), ("command requests http://db", "http://db" in " ".join(wd.get("command", []) + wd.get("args", [])), True)))
ready = wait_until(lambda: deploy_ready(ns, "orders"), 90)
c.check("Deployment orders rolled out and ready", bool(ready), "Deployment orders not rolled out and ready within 90s", weight=2)
pods = [p for p in pods_of(ns, "app=orders") if jp(p, "status.phase") == "Running"]
pod = pods[0] if pods else None
pname = pod["metadata"]["name"] if pod else None
st = {s["name"]: s for s in (jp(pod, "status.initContainerStatuses", []) or [])}
c.check("wait-db completed successfully in the running Pod",
        jp(st.get("wait-db"), "state.terminated.exitCode") == 0, f"wait-db state={jp(st.get('wait-db'),'state')}")

# ---- native sidecar
tail = container(o, "tail", init=True)
c.check("tail is a native sidecar (initContainer, restartPolicy Always, busybox:1.36)",
        tail is not None and tail.get("restartPolicy") == "Always" and tail.get("image") == "busybox:1.36",
        "no init container tail in Deployment orders" if tail is None else wrong(("image", tail.get("image"), "busybox:1.36"), ("restartPolicy", tail.get("restartPolicy"), "Always")), weight=2)
vols = {v.get("name"): v for v in (jp(pod_spec(o), "volumes", []) or [])}


def mount_vol(ct):
    m = next((m for m in (jp(ct, "volumeMounts", []) or []) if m.get("mountPath") == "/var/log/nginx"), None)
    return m.get("name") if m else None


vt, vw = mount_vol(tail), mount_vol(container(o, "web"))
c.check("tail and web mount the same emptyDir at /var/log/nginx",
        vt is not None and vt == vw and "emptyDir" in (vols.get(vt) or {}), f"volume at /var/log/nginx: tail={vt!r}, web={vw!r} (want the same emptyDir volume in both; None means not mounted)", weight=2)
tail_up = "running" in (jp(st.get("tail"), "state", {}) or {}) and jp(st.get("tail"), "ready") is True
c.check("tail sidecar is running in the Pod", pod is not None and tail_up, f"tail state={jp(st.get('tail'),'state')}, ready={jp(st.get('tail'),'ready')}" if pod else "no Running orders Pod")

# end to end: a request to nginx must appear in the sidecar logs
if pod and is_ready(pod):
    ip = jp(pod, "status.podIP")
    curl(f"http://{ip}/m06-e2e-check")
    seen = wait_until(lambda: "m06-e2e-check" in logs(ns, pname, "tail"), 20, 2)
else:
    seen = False
c.check("requests to nginx appear in the tail container logs", bool(seen), "the test request did not appear in the tail container logs" if pod and is_ready(pod) else "not tested: no Running and Ready orders Pod", weight=2)

# ---- files
t = read("init.txt") or ""
c.check("init.txt holds the wait-db logs (ends with 'db is up')", "db is up" in t, f"init.txt starts {t[:60]!r} (want the wait-db logs containing 'db is up'; '' means missing or empty)")
ept = (read("ep.txt") or "").strip()
c.check("ep.txt holds the Service db endpoint IP", len(ips) == 1 and ept == ips[0], f"ep.txt={ept[:40]!r}, Service db endpoints={ips} (want exactly one, written to the file)")
c.done()
