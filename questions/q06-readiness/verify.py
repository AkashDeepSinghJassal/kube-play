from kcheck import *

c = Checker()
ns = "q06-bakery"
d = get("deploy", "oven", ns)
ct = container(d, "oven") or {}
r = ct.get("readinessProbe") or {}
h = r.get("httpGet") or {}
named = {p.get("name"): p.get("containerPort") for p in ct.get("ports") or [] if p.get("name")}
port = named.get(h.get("port"), h.get("port"))
probe = h.get("path") == "/warm" and port == 80 and h.get("scheme", "HTTP") == "HTTP"
c.check("readiness probe is an HTTP GET of /warm on port 80", probe,
        f"path={h.get('path')!r}, port={h.get('port')!r}" if h else
        ("the readiness probe is not an HTTP GET" if r else "Deployment oven has no readiness probe"), weight=2)
t = wrong(("initialDelaySeconds", r.get("initialDelaySeconds"), 3), ("periodSeconds", r.get("periodSeconds"), 4))
c.check("first probe after 3 seconds, then every 4 seconds", bool(r) and not t, t or "no readiness probe")
c.check("ready only after 2 successes in a row", r.get("successThreshold") == 2,
        f"successThreshold={r.get('successThreshold')}" if r else "no readiness probe", weight=2)
cmd = " ".join((ct.get("command") or []) + (ct.get("args") or []))
same = (ct.get("image") == "nginx:1.27-alpine" and jp(d, "spec.replicas") == 2 and "sleep 8" in cmd
        and len(pod_spec(d).get("containers") or []) == 1 and not ct.get("livenessProbe"))
c.check("nothing else changed and no liveness probe", probe and same,
        "image, replicas, command or containers differ, or there is a liveness probe" if probe else "checked once the readiness probe is right")
done = probe and bool(wait_until(lambda: deploy_ready(ns, "oven"), 40))
c.check("the rollout is finished", done, ready_info(d, 2) if probe else "checked once the readiness probe is right", weight=2)
got = sorted(x.strip() for x in (read("endpoints.txt") or "").split("\n") if x.strip())
want = sorted(jp(p, "status.podIP", "") for p in pods_of(ns, "app=oven") if is_ready(p)) if done else []
c.check("endpoints.txt lists the Pods that receive traffic", done and got == want,
        "endpoints.txt is missing or empty" if not got else
        (f"file contains {got[:4]}, which are not the addresses of the ready Pods" if done else "checked once the rollout is finished"), weight=2)
c.done()
