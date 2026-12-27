import subprocess
from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m05-shop"
URL = "http://shop.m05-shop.svc.cluster.local"

# --- Kustomize part
want = ((read(".base.sha") or "").split() or [""])[0]
p = subprocess.run(["bash", "-c", "cd base && find . -type f | sort | xargs shasum -a 256 | shasum -a 256"],
                   capture_output=True, text=True, cwd=str(COURSE))
got = p.stdout.split()[0] if p.stdout.split() else ""
c.check("base directory unmodified", bool(want) and got == want, "files in base/ were changed, added or removed", weight=1)
kz = read("green/kustomization.yaml") or ""
c.check("green overlay uses ../base", "../base" in kz, "green/kustomization.yaml missing or does not reference ../base")
rc, out, err = kubectl("kustomize", str(course("green")))
c.check("overlay renders with kubectl kustomize", rc == 0 and "kind: Deployment" in out, err.strip()[:150] or "rendered output contains no Deployment", weight=1)

g = get("deploy", "shop-green", ns)
c.check("Deployment shop-green exists in m05-shop (name and namespace from the overlay)", g is not None, "Deployment shop-green not found in m05-shop", weight=2)
c.check("shop-green: image nginx:1.27-alpine, 2 replicas",
        jp(container(g), "image") == "nginx:1.27-alpine" and jp(g, "spec.replicas") == 2,
        "Deployment shop-green not found" if g is None else wrong(("image", jp(container(g),'image'), "nginx:1.27-alpine"), ("replicas", jp(g,'spec.replicas'), 2)), weight=2)
sel = jp(g, "spec.selector.matchLabels", {}) or {}
tl = jp(g, "spec.template.metadata.labels", {}) or {}
c.check("shop-green labels: app=shop, version=green in selector and Pod template (and on the Deployment)",
        sel.get("version") == "green" and tl.get("version") == "green" and tl.get("app") == "shop"
        and jp(g, "metadata.labels.version") == "green", "Deployment shop-green not found" if g is None else wrong(("selector version", sel.get("version"), "green"), ("template version", tl.get("version"), "green"), ("template app", tl.get("app"), "shop"), ("Deployment label version", jp(g, "metadata.labels.version"), "green")), weight=2)
c.check("shop-green has 2 ready replicas", bool(wait_until(lambda: deploy_ready(ns, "shop-green"), 60)) if g else False, "Deployment shop-green not found" if g is None else f"not 2/2 ready within 60s; readyReplicas={jp(g,'status.readyReplicas',0)} when first read")

# --- cutover
svc = get("svc", "shop", ns)
ssel = jp(svc, "spec.selector", {}) or {}
c.check("Service shop selects version=green", ssel.get("version") == "green" and ssel.get("app") == "shop",
        "Service shop not found" if svc is None else f"Service selector={ssel} (want app=shop, version=green)", weight=2)
c.check("Service shop kept: ClusterIP port 80", jp(svc, "spec.ports.0.port") == 80 and jp(svc, "spec.type") == "ClusterIP",
        "Service shop not found" if svc is None else wrong(("port", jp(svc,'spec.ports.0.port'), 80), ("type", jp(svc,'spec.type'), "ClusterIP")))
b = get("deploy", "shop-blue", ns)
c.check("shop-blue kept and scaled to 0", b is not None and jp(b, "spec.replicas") == 0, "Deployment shop-blue not found (it must be kept)" if b is None else f"shop-blue replicas={jp(b, 'spec.replicas')} (want 0)", weight=2)


last = {}  # what endpoints() saw most recently, for the grader messages


def endpoints():
    ips = sorted(q["status"].get("podIP", "") for q in pods_of(ns, "app=shop,version=green") if is_ready(q))
    ep = get("endpointslice", None, ns, "kubernetes.io/service-name=shop") or []
    eps = sorted(a["addresses"][0] for s in ep for a in (s.get("endpoints") or []) if jp(a, "conditions.ready") is not False)
    last.update(eps=eps, ips=ips, ok=eps == ips and len(ips) == 2)
    return eps == ips and len(ips) == 2


c.check("Service endpoints are exactly the 2 green Pods", bool(wait_until(endpoints, 30)), f"Service shop endpoints={last.get('eps')}, ready green Pod IPs={last.get('ips')} (want the same 2 addresses)", weight=2)

# --- NetworkPolicy
np_ = get("networkpolicy", "shop-ingress", ns)
rules = jp(np_, "spec.ingress", []) or []
froms = [f for r in rules for f in (r.get("from") or [])]
ports = [pt.get("port") for r in rules for pt in (r.get("ports") or [])]
c.check("NetworkPolicy shop-ingress: Ingress, namespaceSelector team=web only, port 80",
        np_ is not None and "Ingress" in (jp(np_, "spec.policyTypes", []) or ["Ingress"]) and len(froms) >= 1
        and all(jp(f, "namespaceSelector.matchLabels.team") == "web" and "ipBlock" not in f for f in froms)
        and 80 in ports and not (jp(np_, "spec.podSelector", {}) or {}).get("matchLabels"),
        "NetworkPolicy shop-ingress not found in m05-shop" if np_ is None else wrong(("policyTypes has Ingress", "Ingress" in (jp(np_, "spec.policyTypes", []) or ["Ingress"]), True), ("from is only namespaceSelector team=web", bool(froms) and all(jp(f, "namespaceSelector.matchLabels.team") == "web" and "ipBlock" not in f for f in froms), True), ("allows port 80", 80 in ports, True), ("podSelector selects all Pods", not (jp(np_, "spec.podSelector", {}) or {}).get("matchLabels"), True)), weight=3)

# --- end to end (kindnet needs a moment)
reach = wait_until(lambda: curl_from("m05-clients", "c", URL)[0], 40) if np_ is not None else False
c.check("client Pod c (namespace team=web) can fetch the shop", bool(reach),
        "c cannot fetch the shop Service" if np_ is not None else "not tested: NetworkPolicy shop-ingress is missing", weight=2)
blocked1 = wait_until(lambda: not curl_from("m05-shop", "intruder", URL)[0], 30) if np_ is not None else False
c.check("Pod intruder in m05-shop is blocked", bool(blocked1), "intruder can still reach the shop" if np_ is not None else "not tested: NetworkPolicy shop-ingress is missing", weight=2)
blocked2 = wait_until(lambda: not curl_from("m05-other", "x", URL)[0], 30) if np_ is not None else False
c.check("Pod x in unlabelled namespace m05-other is blocked", bool(blocked2), "x can still reach the shop" if np_ is not None else "not tested: NetworkPolicy shop-ingress is missing", weight=2)
c.check("end to end: only green answers for the allowed client and everyone else is denied",
        bool(reach and blocked1 and blocked2 and endpoints() and jp(get("deploy", "shop-blue", ns), "status.readyReplicas") in (None, 0)),
        "failing: " + (", ".join(t for t, good in (("client c reaches the shop", reach), ("intruder is blocked", blocked1), ("x is blocked", blocked2), ("endpoints are the 2 green Pods", last.get("ok"))) if not good) or "shop-blue still has ready replicas"), weight=2)
c.done()
