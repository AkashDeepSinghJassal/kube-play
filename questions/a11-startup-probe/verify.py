from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def liveness_problems(lp):
    if not lp:
        return "no livenessProbe on container web"
    bad = [diff(("httpGet.path", jp(lp, "httpGet.path"), "/"), ("httpGet.port", jp(lp, "httpGet.port"), 80))]
    for key, default, most in (("failureThreshold", 3, 2), ("periodSeconds", 10, 5), ("initialDelaySeconds", 0, 5)):
        v = lp.get(key, default)
        if v > most:
            bad.append(f"{key}={v} (want at most {most})")
    return ", ".join(b for b in bad if b)


ns = "a11-probes"
d = get("deploy", "slow", ns)
c.check("Deployment slow exists", d is not None, "not found")
ct = container(d, "web") or {}
sp = ct.get("startupProbe") or {}
c.check("startupProbe runs test -f /tmp/started", "/tmp/started" in " ".join(jp(sp, "exec.command", []) or []),
        f"startupProbe exec.command={str(jp(sp,'exec.command'))[:80]} (want test -f /tmp/started)" if sp else "no startupProbe on container web", weight=2)
c.check("startupProbe period 5s, failureThreshold 12", sp.get("periodSeconds") == 5 and sp.get("failureThreshold") == 12,
        diff(("startupProbe.periodSeconds", sp.get("periodSeconds"), 5), ("failureThreshold", sp.get("failureThreshold"), 12)), weight=2)
lp = ct.get("livenessProbe") or {}
c.check("livenessProbe kept: httpGet / :80, not relaxed",
        jp(lp, "httpGet.path") == "/" and jp(lp, "httpGet.port") == 80 and lp.get("failureThreshold", 3) <= 2
        and lp.get("periodSeconds", 10) <= 5 and lp.get("initialDelaySeconds", 0) <= 5,
        liveness_problems(lp))
rp = ct.get("readinessProbe") or {}
c.check("readinessProbe httpGet / :80", jp(rp, "httpGet.path") == "/" and jp(rp, "httpGet.port") == 80, "readinessProbe: " + diff(("httpGet.path", jp(rp, "httpGet.path"), "/"), ("httpGet.port", jp(rp, "httpGet.port"), 80)) if rp else "no readinessProbe on container web")
b = (read("budget.txt") or "").strip()
c.check("budget.txt says 60", b == "60", f"budget.txt={b[:80]!r} (want '60')")
if sp:
    wait_until(lambda: deploy_ready(ns, "slow"), 80, 4)
ready = deploy_ready(ns, "slow")
c.check("both replicas Ready", ready, "Deployment slow did not have all replicas updated and Ready", weight=2)
pods = pods_of(ns, "app=slow")
rc = [jp(p, "status.containerStatuses.0.restartCount", 0) for p in pods]
c.check("no container restarts", ready and len(pods) == 2 and all(r == 0 for r in rc), f"deployment ready={ready}, {len(pods)} app=slow Pods, restartCounts={rc[:8]} (want 2 ready Pods with 0 restarts)")
c.done()
