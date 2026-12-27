from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m01-triage"

cm = get("cm", "portal-cfg", ns)
d = get("deploy", "portal", ns)
ct = container(d, "web") or container(d) or {}

# 1. every configMapKeyRef / envFrom in the Deployment points at a key/ConfigMap that exists
cm_keys = set((cm or {}).get("data", {}) or {})
refs = [jp(e, "valueFrom.configMapKeyRef") for e in (ct.get("env") or []) if jp(e, "valueFrom.configMapKeyRef")]
bad = [r for r in refs if r.get("name") != "portal-cfg" or r.get("key") not in cm_keys]
c.check("env references an existing key of ConfigMap portal-cfg",
        d is not None and bool(refs) and not bad, "Deployment portal not found" if d is None else "container has no env with configMapKeyRef" if not refs else f"bad refs (ConfigMap, key)={[(r.get('name'), r.get('key')) for r in bad]}; portal-cfg keys={sorted(cm_keys)}"[:200], weight=2)

# 2. readiness probe kept, httpGet, and Pods actually Ready
rp = ct.get("readinessProbe") or {}
ok = wait_until(lambda: deploy_ready(ns, "portal"), 60)
c.check("readiness probe still defined (httpGet) and both Pods are Ready",
        bool(rp.get("httpGet")) and bool(ok), "no httpGet readinessProbe on the web container" if not rp.get("httpGet") else f"Pods not all Ready within 60s; probe httpGet path={jp(rp,'httpGet.path')!r} port={jp(rp,'httpGet.port')!r}", weight=2)
ep = get("endpoints", "portal", ns)
addrs = [a for s in (jp(ep, "subsets", []) or []) for a in s.get("addresses", [])]
c.check("Service portal has 2 endpoints", len(addrs) == 2, f"Service portal has {len(addrs)} ready endpoints (want 2)", weight=1)

# 3. policies
da = get("networkpolicy", "deny-all", ns)
c.check("NetworkPolicy deny-all is still in place, unchanged (all Pods, Ingress, no allow rules)",
        da is not None and not jp(da, "spec.podSelector", {}) and "Ingress" in (jp(da, "spec.policyTypes", []) or [])
        and not jp(da, "spec.ingress"), "NetworkPolicy deny-all not found (it must not be deleted)" if da is None else wrong(("podSelector", jp(da, "spec.podSelector", {}) or {}, {}), ("policyTypes has Ingress", "Ingress" in (jp(da, "spec.policyTypes", []) or []), True), ("has ingress allow rules", bool(jp(da, "spec.ingress")), False)), weight=1)
ap = get("networkpolicy", "allow-probe", ns)
sel = jp(ap, "spec.podSelector.matchLabels", {}) or {}
rules = jp(ap, "spec.ingress", []) or []
peers_ok = len(rules) >= 1 and all(
    any(jp(p, "podSelector.matchLabels.role") == "probe" and not p.get("namespaceSelector") and not p.get("ipBlock")
        for p in (r.get("from") or [])) for r in rules)
ports_ok = all(any(str(p.get("port")) == "80" and p.get("protocol", "TCP") == "TCP" for p in (r.get("ports") or [])) for r in rules) and bool(rules)
c.check("NetworkPolicy allow-probe: selects the portal Pods, allows from role=probe on TCP 80",
        ap is not None and sel.get("app") == "portal" and peers_ok and ports_ok and "Ingress" in (jp(ap, "spec.policyTypes", ["Ingress"]) or []),
        "NetworkPolicy allow-probe not found" if ap is None else wrong(("podSelector app", sel.get("app"), "portal"), ("every rule allows from pods role=probe only", peers_ok, True), ("every rule limited to TCP 80", ports_ok, True), ("policyTypes has Ingress", "Ingress" in (jp(ap, "spec.policyTypes", ["Ingress"]) or []), True)), weight=2)

# 4. behaviour: allowed from probe, still blocked for everyone else
res = wait_until(lambda: (lambda r: r if r[0] else None)(curl_from(ns, "probe", "http://portal")), 25)
okc, body = res or (False, "")
c.check("end-to-end: probe Pod fetches http://portal (nginx welcome page)", okc and "Welcome to nginx" in body, f"wget http://portal from probe: ok={okc} body={body[:60]!r} (want the nginx welcome page)", weight=1)
blocked, _ = curl(f"http://portal.{ns}.svc/", timeout=3)
c.check("Pods without role=probe (the kp-system probe) are still blocked", not blocked, "traffic from other Pods is allowed")

# 5. files
c.check("out.txt contains the portal response", "Welcome to nginx" in (read("out.txt") or ""), f"out.txt={(read('out.txt') or '')[:60]!r} (want the 'Welcome to nginx' page)")
cl = [l for l in (read("causes.txt") or "").splitlines() if l.strip()]
low = " ".join(cl).lower()
c.check("causes.txt has three lines naming the config key, the probe and the NetworkPolicy",
        len(cl) >= 3 and any(w in low for w in ("key", "configmap", "level", "env")) and any(w in low for w in ("probe", "ready", "/ready"))
        and any(w in low for w in ("network", "policy", "deny")), f"causes.txt has {len(cl)} non-empty lines (want 3); not mentioned: {[n for n, ws in (('config key', ('key', 'configmap', 'level', 'env')), ('probe', ('probe', 'ready')), ('NetworkPolicy', ('network', 'policy', 'deny'))) if not any(w in low for w in ws)]}")
c.done()
