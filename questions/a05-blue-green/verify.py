from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
last = {}


ns = "a05-bluegreen"
sel = jp(get("svc", "web", ns), "spec.selector", {}) or {}
c.check("Service web selects version=green (and not blue)", sel.get("version") == "green", f"spec.selector={sel} (want version=green)", weight=3)
svc = get("svc", "web", ns)
c.check("Service web unchanged: ClusterIP, port 80", jp(svc, "spec.type") == "ClusterIP" and jp(svc, "spec.ports.0.port") == 80,
        diff(("type", jp(svc, "spec.type"), "ClusterIP"), ("port", jp(svc, "spec.ports.0.port"), 80)))
g = get("deploy", "web-green", ns)
c.check("web-green scaled to 2 replicas", jp(g, "spec.replicas") == 2, f"web-green spec.replicas={jp(g,'spec.replicas')} (want 2)")
wait_until(lambda: deploy_ready(ns, "web-green"), 60)
c.check("web-green has 2 ready replicas", jp(get("deploy", "web-green", ns), "status.readyReplicas") == 2,
        f"web-green readyReplicas={jp(get('deploy','web-green',ns),'status.readyReplicas')} (want 2)")
b = get("deploy", "web-blue", ns)
c.check("web-blue kept and scaled to 0", b is not None and jp(b, "spec.replicas") == 0, "web-blue was deleted (keep it, scaled to 0)" if b is None else f"web-blue spec.replicas={jp(b,'spec.replicas')} (want 0)", weight=2)
c.check("no blue Pods left", len(pods_of(ns, "version=blue")) == 0, f"Pods labelled version=blue still exist (want none); web-blue spec.replicas={jp(b,'spec.replicas')}")
def endpoints():
    ips = sorted(p["status"].get("podIP", "") for p in pods_of(ns, "version=green") if is_ready(p))
    ep = get("endpointslice", None, ns, "kubernetes.io/service-name=web") or []
    got = sorted(a["addresses"][0] for s in ep for a in (s.get("endpoints") or []) if jp(a, "conditions.ready") is not False)
    last.update(got=got, ips=ips)
    return (got, ips) if got == ips and len(ips) == 2 else None
r = wait_until(endpoints, 30)
c.check("Service endpoints are exactly the 2 green Pods", bool(r), f"ready endpoint IPs={last.get('got')}, ready green Pod IPs={last.get('ips')} (want the same 2)", weight=2)
ok, _ = curl(f"http://web.{ns}.svc.cluster.local")
c.check("Service answers over HTTP", ok, f"GET http://web.{ns}.svc.cluster.local got no successful response")
f = (read("live.txt") or "").strip()
c.check("live.txt holds the live image nginx:1.27-alpine", f == "nginx:1.27-alpine", f"live.txt={f[:80]!r} (want 'nginx:1.27-alpine')", weight=2)
c.done()
