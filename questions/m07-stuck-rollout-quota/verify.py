from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m07-release"

q = get("resourcequota", "cap", ns)
c.check("ResourceQuota cap is unchanged (requests.cpu 500m, pods 8)",
        q is not None and (jp(q, "spec.hard") or {}).get("requests.cpu") == "500m" and (jp(q, "spec.hard") or {}).get("pods") == "8",
        "ResourceQuota cap not found" if q is None else wrong(("requests.cpu", (jp(q, "spec.hard") or {}).get("requests.cpu"), "500m"), ("pods", (jp(q, "spec.hard") or {}).get("pods"), "8")), weight=2)

ev = read("events.txt") or ""
c.check("events.txt shows the cause (exceeded quota cap, requests.cpu)",
        "exceeded quota" in ev and "cap" in ev and "requests.cpu" in ev, "events.txt missing or empty" if not ev else f"events.txt ({len(ev)} chars) lacks {[s for s in ('exceeded quota', 'cap', 'requests.cpu') if s not in ev]}", weight=2)

d = get("deploy", "billing", ns)
ct = container(d, "billing") or container(d) or {}
c.check("Deployment image is nginx:1.27-alpine", ct.get("image") == "nginx:1.27-alpine", f"image={ct.get('image')!r} (want 'nginx:1.27-alpine')")
c.check("cpu request lowered to 100m", jp(ct, "resources.requests.cpu") == "100m", f"resources.requests.cpu={jp(ct, 'resources.requests.cpu')!r} (want '100m')", weight=2)
rp = ct.get("readinessProbe") or {}
c.check("readiness probe httpGet / on port 80",
        jp(rp, "httpGet.path") == "/" and str(jp(rp, "httpGet.port")) == "80", "no readinessProbe on the billing container" if not rp else wrong(("httpGet.path", jp(rp, "httpGet.path"), "/"), ("httpGet.port", None if jp(rp, "httpGet.port") is None else str(jp(rp, "httpGet.port")), "80")), weight=2)
sc = ct.get("securityContext") or {}
drop = [x.upper() for x in jp(sc, "capabilities.drop", []) or []]
c.check("allowPrivilegeEscalation is false", sc.get("allowPrivilegeEscalation") is False, f"securityContext.allowPrivilegeEscalation={sc.get('allowPrivilegeEscalation')} (want false)", weight=1)
c.check("capabilities drop ALL", "ALL" in drop, f"securityContext.capabilities.drop={drop} (want ['ALL'])", weight=1)

ok = wait_until(lambda: deploy_ready(ns, "billing"), 90, 3)
d = get("deploy", "billing", ns)
c.check("rollout complete: 3 updated, ready and available replicas", bool(ok),
        f"not 3/3 within 90s; status={ {k: v for k, v in (d or {}).get('status', {}).items() if k.endswith('eplicas')} }", weight=3)
fail = [x for x in jp(d, "status.conditions", []) or [] if x.get("type") == "ReplicaFailure" and x.get("status") == "True"]
c.check("no ReplicaFailure condition left on the Deployment", not fail, f"ReplicaFailure: {[x.get('message') for x in fail]}"[:200])

pods = pods_of(ns, "app=billing")
bad = [p["metadata"]["name"] for p in pods
       if jp(container(p), "image") != "nginx:1.27-alpine" or jp(container(p), "resources.requests.cpu") != "100m"]
c.check("every billing Pod is the new spec (nginx:1.27-alpine, 100m) and Ready",
        len(pods) == 3 and not bad and all(is_ready(p) for p in pods), f"{len(pods)} billing Pods (want 3), old spec={bad}, not Ready={[p['metadata']['name'] for p in pods if not is_ready(p)]}"[:250], weight=2)

h = read("history.txt") or ""
rows = [l for l in h.splitlines() if l.split() and l.split()[0].isdigit()]
c.check("history.txt is the rollout history of billing with 3 revisions",
        "billing" in h and "REVISION" in h and len(rows) >= 3, "history.txt missing or empty" if not h else f"history.txt revision rows={len(rows)} (want 3+), mentions billing={'billing' in h}, has REVISION header={'REVISION' in h}", weight=2)
res = wait_until(lambda: (lambda r: r if r[0] and "nginx" in r[1].lower() else None)(curl("http://billing.m07-release")), 30)
c.check("end to end: Service billing answers", bool(res), "no nginx page from http://billing.m07-release within 30s", weight=2)
c.done()
