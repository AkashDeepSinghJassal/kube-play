from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m04-nodes"
nodes = items("nodes")
all_names = sorted(n["metadata"]["name"] for n in nodes)
cache_nodes = sorted(n["metadata"]["name"] for n in nodes if n["metadata"].get("labels", {}).get("m04-role") == "cache")


def owned(kind, name):
    return [p for p in items("pods", ns) if not p["metadata"].get("deletionTimestamp")
            and any(o.get("kind") == kind and o.get("name") == name for o in p["metadata"].get("ownerReferences", []))]


# 1. DaemonSet on every node
ds = get("ds", "collector", ns)
c.check("DaemonSet collector uses busybox:1.36", ds is not None and jp(container(ds), "image") == "busybox:1.36",
        "DaemonSet collector not found" if ds is None else f"image={jp(container(ds),'image')!r} (want 'busybox:1.36')")


def collector_nodes():
    s = sorted(p["spec"].get("nodeName", "") for p in owned("DaemonSet", "collector") if is_ready(p))
    return s if s == all_names else None


placed = wait_until(collector_nodes, 60)
c.check("collector has exactly one Ready Pod on every node (including the control-plane)", bool(placed),
        f"ready on: {sorted(p['spec'].get('nodeName','') for p in owned('DaemonSet','collector') if is_ready(p))}, nodes: {all_names}", weight=3)

# 2. cache
d = get("deploy", "cache", ns)
c.check("Deployment cache: 2 replicas, nginx:1.27-alpine, Pod label app=cache",
        d is not None and jp(d, "spec.replicas") == 2 and jp(container(d), "image") == "nginx:1.27-alpine"
        and jp(d, "spec.template.metadata.labels.app") == "cache", "Deployment cache not found" if d is None else wrong(("replicas", jp(d, "spec.replicas"), 2), ("image", jp(container(d), "image"), "nginx:1.27-alpine"), ("Pod label app", jp(d, "spec.template.metadata.labels.app"), "cache")))
sp = pod_spec(d) if d else {}
sel = jp(sp, "nodeSelector.m04-role") == "cache" or "m04-role" in str(jp(sp, "affinity.nodeAffinity", {}))
wait_until(lambda: deploy_ready(ns, "cache"), 60)
cp = [p for p in pods_of(ns, "app=cache") if p["metadata"]["name"].startswith("cache-")]
on = {p["spec"].get("nodeName") for p in cp if is_ready(p)}
c.check("cache: 2 Ready Pods, all on the node labelled m04-role=cache, placed by selector/affinity (not nodeName)",
        len(cp) == 2 and len(on) >= 1 and set(on) <= set(cache_nodes) and sel and not sp.get("nodeName"),
        wrong(("cache Pods", len(cp), 2), ("Ready Pods only on labelled nodes", bool(on) and set(on) <= set(cache_nodes), True), ("selector/affinity on m04-role", bool(sel), True), ("nodeName", sp.get("nodeName"), None)) + f"; ready on {sorted(str(x) for x in on)}, labelled {cache_nodes}", weight=2)
r = (container(d) or {}).get("resources", {}) if d else {}
rq, lm = r.get("requests", {}), r.get("limits", {})
c.check("cache container requests = limits: cpu 100m, memory 64Mi",
        rq.get("cpu") == lm.get("cpu") == "100m" and rq.get("memory") == lm.get("memory") == "64Mi", wrong(("requests.cpu", rq.get("cpu"), "100m"), ("limits.cpu", lm.get("cpu"), "100m"), ("requests.memory", rq.get("memory"), "64Mi"), ("limits.memory", lm.get("memory"), "64Mi")))
c.check("every cache Pod has qosClass Guaranteed",
        len(cp) == 2 and all(jp(p, "status.qosClass") == "Guaranteed" for p in cp),
        f"qosClass of cache Pods={[jp(p,'status.qosClass') for p in cp]} (want 2 Pods, both Guaranteed)", weight=2)

# 3. front
f = get("deploy", "front", ns)
c.check("Deployment front: 2 replicas, nginx:1.27-alpine, Pod label app=front",
        f is not None and jp(f, "spec.replicas") == 2 and jp(container(f), "image") == "nginx:1.27-alpine"
        and jp(f, "spec.template.metadata.labels.app") == "front", "Deployment front not found" if f is None else wrong(("replicas", jp(f, "spec.replicas"), 2), ("image", jp(container(f), "image"), "nginx:1.27-alpine"), ("Pod label app", jp(f, "spec.template.metadata.labels.app"), "front")))
fs = pod_spec(f) if f else {}
terms = jp(fs, "affinity.podAffinity.requiredDuringSchedulingIgnoredDuringExecution", []) or []
c.check("front has required podAffinity to app=cache on kubernetes.io/hostname, and no nodeName/nodeSelector",
        any(t.get("topologyKey") == "kubernetes.io/hostname" and "cache" in str(t.get("labelSelector")) for t in terms)
        and not fs.get("nodeName") and not fs.get("nodeSelector"), "Deployment front not found" if f is None else wrong(("required podAffinity to cache on kubernetes.io/hostname", any(t.get("topologyKey") == "kubernetes.io/hostname" and "cache" in str(t.get("labelSelector")) for t in terms), True), ("nodeName", fs.get("nodeName"), None), ("nodeSelector", fs.get("nodeSelector"), None)), weight=2)
wait_until(lambda: deploy_ready(ns, "front"), 60)
fp = [p for p in pods_of(ns, "app=front") if p["metadata"]["name"].startswith("front-")]
fon = {p["spec"].get("nodeName") for p in fp if is_ready(p)}
c.check("front: 2 Ready Pods, each on a node that runs a cache Pod", len(fp) == 2 and len(fon) >= 1 and fon <= on and len(on) >= 1,
        f"{len(fp)} front Pods (want 2), ready on {sorted(str(x) for x in fon)}; cache Pods ready on {sorted(str(x) for x in on)}")

# 4. file + constraints
c.check("qos.txt says Guaranteed", (read("qos.txt") or "").strip() == "Guaranteed", f"qos.txt={(read('qos.txt') or '')[:60]!r} (want 'Guaranteed'; '' means missing or empty)")
lr = get("limitrange", "defaults", ns)
c.check("LimitRange defaults and node labels untouched (one node labelled m04-role)",
        jp(lr, "spec.limits.0.defaultRequest.cpu") == "50m" and jp(lr, "spec.limits.0.default.cpu") == "100m" and len(cache_nodes) == 1,
        wrong(("LimitRange defaultRequest.cpu", jp(lr, "spec.limits.0.defaultRequest.cpu"), "50m"), ("LimitRange default.cpu", jp(lr, "spec.limits.0.default.cpu"), "100m"), ("nodes labelled m04-role=cache", len(cache_nodes), 1)))
c.done()
