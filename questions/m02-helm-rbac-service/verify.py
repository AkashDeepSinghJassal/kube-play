import subprocess
from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m02-inv"
SA = f"system:serviceaccount:{ns}:inv-sa"


def helm(*a):
    p = subprocess.run(["helm", "--kube-context", KCTX, "-n", ns, *a], capture_output=True, text=True)
    return p.returncode, p.stdout


seen = {}  # answers of the can-i calls already made, for the grader messages


def can(verb, res, n=ns):
    rc, out, _ = kubectl("auth", "can-i", verb, res, f"--as={SA}", "-n", n)
    seen[(verb, res, n)] = out.strip() == "yes"
    return seen[(verb, res, n)]


# ---- Helm
rc, out = helm("list", "-o", "json")
rel = next((r for r in (json.loads(out) if rc == 0 and out.strip() else []) if r.get("name") == "inventory"), None)
c.check("Helm release inventory is deployed from chart webapp-1.2.0",
        rel is not None and rel.get("status") == "deployed" and rel.get("chart") == "webapp-1.2.0",
        "release inventory not found in m02-inv" if rel is None else wrong(("status", rel.get("status"), "deployed"), ("chart", rel.get("chart"), "webapp-1.2.0")), weight=2)
d = get("deploy", "inventory", ns)
c.check("Deployment inventory has 2 replicas", jp(d, "spec.replicas") == 2, "Deployment inventory not found" if d is None else f"replicas={jp(d,'spec.replicas')} (want 2)")

# ---- RBAC objects
c.check("ServiceAccount inv-sa exists", get("sa", "inv-sa", ns) is not None, "ServiceAccount inv-sa not found in m02-inv")
c.check("Role inv-reader exists", get("role", "inv-reader", ns) is not None, "Role inv-reader not found in m02-inv")
rb = get("rolebinding", "inv-reader", ns)
subj = jp(rb, "subjects", []) or []
c.check("RoleBinding inv-reader binds inv-sa to Role inv-reader",
        rb is not None and jp(rb, "roleRef.name") == "inv-reader" and jp(rb, "roleRef.kind") == "Role"
        and any(s.get("kind") == "ServiceAccount" and s.get("name") == "inv-sa" and s.get("namespace", ns) == ns for s in subj),
        "RoleBinding inv-reader not found" if rb is None else f"roleRef={jp(rb,'roleRef.kind')}/{jp(rb,'roleRef.name')}, subjects={[(s.get('kind'), s.get('namespace'), s.get('name')) for s in subj]} (want Role/inv-reader, ServiceAccount inv-sa)"[:220], weight=2)
c.check("inv-sa can get and list pods", can("get", "pods") and can("list", "pods"), "inv-sa cannot " + ", ".join(f"{v} pods" for v in ("get", "list") if seen.get((v, "pods", ns)) is False) + " (check the Role rules and the RoleBinding)", weight=2)
c.check("inv-sa can get configmaps", can("get", "configmaps"), "inv-sa cannot get configmaps in m02-inv", weight=1)
c.check("inv-sa cannot read secrets, delete pods or list configmaps",
        not can("get", "secrets") and not can("delete", "pods") and not can("list", "configmaps") and not can("create", "pods"),
        "inv-sa has too much access, it can: " + ", ".join(f"{v} {r}" for v, r in (("get", "secrets"), ("delete", "pods"), ("list", "configmaps"), ("create", "pods")) if seen.get((v, r, ns))), weight=2)
c.check("inv-sa has no access outside m02-inv", not can("list", "pods", "kube-system"), "inv-sa can list pods in kube-system (want access only in m02-inv)")

# ---- identity in use
ok = wait_until(lambda: deploy_ready(ns, "inventory") and all(
    jp(p, "spec.serviceAccountName") == "inv-sa" for p in pods_of(ns, "app.kubernetes.io/instance=inventory")), 90)
d = get("deploy", "inventory", ns)
c.check("Deployment inventory uses ServiceAccount inv-sa", jp(d, "spec.template.spec.serviceAccountName") == "inv-sa",
        "Deployment inventory not found" if d is None else f"serviceAccountName={jp(d,'spec.template.spec.serviceAccountName')!r} (want 'inv-sa')", weight=2)
pods = pods_of(ns, "app.kubernetes.io/instance=inventory")
c.check("2 ready Pods, all running as inv-sa", bool(ok) and len(pods) == 2 and all(is_ready(p) for p in pods),
        f"{len(pods)} Pods (want 2); (name, serviceAccount, ready)={[(p['metadata']['name'], jp(p,'spec.serviceAccountName'), is_ready(p)) for p in pods]}"[:250], weight=2)

# ---- Service
s = get("svc", "inventory-lb", ns)
p0 = (jp(s, "spec.ports", []) or [{}])[0]
c.check("Service inventory-lb: ClusterIP 9000 -> 80",
        s is not None and jp(s, "spec.type") == "ClusterIP" and p0.get("port") == 9000 and str(p0.get("targetPort")) == "80",
        "Service inventory-lb not found" if s is None else wrong(("type", jp(s,'spec.type'), "ClusterIP"), ("port", p0.get('port'), 9000), ("targetPort", str(p0.get('targetPort')), "80")))
ok, body = (False, "")
if s is not None:
    ok = wait_until(lambda: curl(f"http://inventory-lb.{ns}:9000")[0], 30)
    body = curl(f"http://inventory-lb.{ns}:9000")[1] if ok else ""
c.check("curl inventory-lb:9000 returns the nginx page (end to end)", bool(ok) and "nginx" in body.lower(), "no Service inventory-lb to test" if s is None else "no nginx page from http://inventory-lb:9000 (check the selector and targetPort)", weight=2)

# ---- evidence file, compared with the live answers
exp = ["yes" if can("list", "pods") else "no", "yes" if can("get", "configmaps") else "no",
       "yes" if can("get", "secrets") else "no", "yes" if can("delete", "pods") else "no"]
got = [l.strip() for l in (read("can.txt") or "").splitlines() if l.strip()]
c.check("can.txt has the four answers in order (yes yes no no)", got == exp == ["yes", "yes", "no", "no"], f"can.txt={got[:6]}, live answers={exp} (want yes, yes, no, no for both)"[:200])
c.done()
