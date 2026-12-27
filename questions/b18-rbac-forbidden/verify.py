from kcheck import *

c = Checker()
ns, SA = "b18-catalog", "b18-catalog:catalog"
role, rb = get("role", "service-lister", ns), get("rolebinding", "catalog", ns)
res = sorted({r for rule in jp(role, "rules", []) or [] for r in rule.get("resources", [])})
c.check("Role service-lister names the right resource", "services" in res,
        "Role service-lister not found" if role is None else f"resources={res}", weight=2)
subs = [f"{s.get('namespace', '')}/{s.get('name')}" for s in jp(rb, "subjects", []) or [] if s.get("kind") == "ServiceAccount"]
c.check("RoleBinding catalog points to the app's ServiceAccount", f"{ns}/catalog" in subs and jp(rb, "roleRef.name") == "service-lister",
        "RoleBinding catalog not found" if rb is None else f"subjects={subs}, role={jp(rb, 'roleRef.name')}", weight=2)
missing = [v for v in ("get", "list") if not can_i(SA, v, "services", ns)]
c.check("catalog can get and list Services", not missing, f"not allowed: {', '.join(missing)}", weight=2)
extra = [f"{v} {r} in {n}" for v, r, n in (("delete", "services", ns), ("create", "services", ns), ("get", "secrets", ns), ("list", "pods", ns),
         ("list", "services", "default")) if can_i(SA, v, r, n) is not False]
c.check("catalog can do nothing else", not missing and not extra,
        f"should not be allowed: {', '.join(extra)}" if extra else "checked once reading Services works")
dep = get("deploy", "catalog", ns)
same = jp(pod_spec(dep), "serviceAccountName") == "catalog" and jp(dep, "metadata.generation") == 1


def last():
    pods = [p for p in pods_of(ns, "app=catalog") if is_ready(p)]
    out = logs(ns, jp(pods[0], "metadata.name"), tail=1) if pods else ""
    return out.strip().split("\n")[-1]


ok = not missing and wait_until(lambda: last().endswith("HTTP 200"), 20)
c.check("the unchanged app gets HTTP 200", ok and same, f"last log line: {last()!r}" if same else "the Deployment was changed or is missing", weight=2)
c.done()
