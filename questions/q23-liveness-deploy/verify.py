from kcheck import *

c = Checker()
ns = "q23-entrance"
d = get("deploy", "badge-printer", ns)
ct = container(d, "badge-printer") or {}
p = ct.get("livenessProbe") or {}
named = {x.get("name"): x.get("containerPort") for x in ct.get("ports") or []}
port = jp(p, "httpGet.port")
port = named.get(port, port)
target = bool(p.get("httpGet")) and (jp(p, "httpGet.path") or "/") == "/" and str(port) == "80" and jp(p, "httpGet.scheme", "HTTP") == "HTTP"
c.check("the liveness probe asks for / on port 80", target and ct.get("image") == "httpd:2.4-alpine",
        (f"httpGet={p.get('httpGet')}" if p else "no livenessProbe") if d else "Deployment badge-printer not found", weight=3)
timing = wrong(("initialDelaySeconds", p.get("initialDelaySeconds"), 5), ("periodSeconds", p.get("periodSeconds"), 20), ("failureThreshold", p.get("failureThreshold"), 4))
c.check("first check, interval and failure count are right", bool(p) and not timing, timing or "no livenessProbe", weight=2)
ok = target and jp(d, "spec.replicas") == 2 and wait_until(lambda: deploy_ready(ns, "badge-printer"), 40)
c.check("the rollout is finished", ok, ready_info(d, 2) if target else "checked once the probe requests the right page", weight=2)
restarts = [s.get("restartCount", 0) for x in pods_of(ns, "app=badge-printer") for s in jp(x, "status.containerStatuses", []) or []]
c.check("the containers no longer restart", ok and restarts and not any(restarts), f"restart counts: {restarts}" if ok else "checked once the rollout is finished")
c.done()
