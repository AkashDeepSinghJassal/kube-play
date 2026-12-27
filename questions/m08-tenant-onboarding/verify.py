from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m08-tenant"
SA = "system:serviceaccount:m08-tenant:deployer"


def cpu_m(v):
    v = str(v)
    return int(v[:-1]) if v.endswith("m") else int(float(v) * 1000)


seen = {}  # answers of the can-i calls already made, for the grader messages


def can(verb, res, *extra):
    rc, out, _ = kubectl("auth", "can-i", verb, res, *extra)
    seen[(verb, res, *extra)] = out.strip() == "yes"
    return seen[(verb, res, *extra)]


# --- namespace, quota, limitrange
nsobj = get("ns", ns)
c.check("namespace labelled tenant=acme", jp(nsobj, "metadata.labels.tenant") == "acme",
        "namespace m08-tenant not found" if nsobj is None else f"label tenant={jp(nsobj,'metadata.labels.tenant')!r} (want 'acme')")
q = get("resourcequota", "tenant-cap", ns)
h = jp(q, "spec.hard", {}) or {}
try:
    q_ok = str(h.get("pods")) == "5" and cpu_m(h.get("requests.cpu")) == 1000 and cpu_m(h.get("limits.cpu")) == 2000
except Exception:
    q_ok = False
c.check("ResourceQuota tenant-cap: pods 5, requests.cpu 1, limits.cpu 2", q_ok, "ResourceQuota tenant-cap not found" if q is None else f"spec.hard={h} (want pods 5, requests.cpu 1, limits.cpu 2)"[:200], weight=2)
lr = get("limitrange", "tenant-defaults", ns)
ct = next((x for x in jp(lr, "spec.limits", []) or [] if x.get("type") == "Container"), {})
dl, dr = ct.get("default") or {}, ct.get("defaultRequest") or {}
c.check("LimitRange tenant-defaults: default limits 200m/128Mi, requests 100m/64Mi",
        dl.get("cpu") == "200m" and dl.get("memory") == "128Mi" and dr.get("cpu") == "100m" and dr.get("memory") == "64Mi",
        "LimitRange tenant-defaults not found" if lr is None else wrong(("default.cpu", dl.get("cpu"), "200m"), ("default.memory", dl.get("memory"), "128Mi"), ("defaultRequest.cpu", dr.get("cpu"), "100m"), ("defaultRequest.memory", dr.get("memory"), "64Mi"), other="no limits entry of type Container"), weight=2)
rc, out, err = kubectl("run", "m08-dry", "-n", ns, "--image=busybox:1.36", "--dry-run=server", "-o", "json",
                       "--", "sleep", "5")
try:
    pod = json.loads(out) if rc == 0 else None
except Exception:
    pod = None
res = jp(container(pod), "resources", {}) if pod else {}
c.check("a new Pod without resources gets the LimitRange defaults (requests 100m/64Mi, limits 200m/128Mi)",
        pod is not None and jp(res, "requests.cpu") == "100m" and jp(res, "limits.cpu") == "200m"
        and jp(res, "requests.memory") == "64Mi" and jp(res, "limits.memory") == "128Mi",
        f"server dry-run of a new Pod failed: {err.strip()[:150] or 'no output'}" if pod is None else wrong(("requests.cpu", jp(res, "requests.cpu"), "100m"), ("limits.cpu", jp(res, "limits.cpu"), "200m"), ("requests.memory", jp(res, "requests.memory"), "64Mi"), ("limits.memory", jp(res, "limits.memory"), "128Mi")), weight=2)

# --- NetworkPolicies
da = get("networkpolicy", "deny-all", ns)
types = jp(da, "spec.policyTypes", []) or []
c.check("NetworkPolicy deny-all: all Pods, Ingress and Egress, no allow rules",
        da is not None and not (jp(da, "spec.podSelector", {}) or {}).get("matchLabels")
        and {"Ingress", "Egress"} <= set(types) and not jp(da, "spec.ingress") and not jp(da, "spec.egress"),
        "NetworkPolicy deny-all not found" if da is None else wrong(("podSelector selects all Pods", not (jp(da, "spec.podSelector", {}) or {}).get("matchLabels"), True), ("policyTypes", sorted(types), ["Egress", "Ingress"]), ("has ingress rules", bool(jp(da, "spec.ingress")), False), ("has egress rules", bool(jp(da, "spec.egress")), False)), weight=2)
al = get("networkpolicy", "allow-dns", ns)
eg = jp(al, "spec.egress", []) or []
tos = [t for r in eg for t in (r.get("to") or [])]
ports = {(p.get("protocol", "TCP"), p.get("port")) for r in eg for p in (r.get("ports") or [])}
c.check("allow-dns: egress UDP+TCP 53 to a single combined peer (kube-system namespace AND k8s-app=kube-dns)",
        al is not None and len(tos) == 1
        and jp(tos[0], "namespaceSelector.matchLabels") == {"kubernetes.io/metadata.name": "kube-system"}
        and jp(tos[0], "podSelector.matchLabels") == {"k8s-app": "kube-dns"}
        and {("UDP", 53), ("TCP", 53)} <= ports,
        "NetworkPolicy allow-dns not found" if al is None else f"{len(tos)} egress peers (want 1 with both selectors)" if len(tos) != 1 else wrong(("namespaceSelector", jp(tos[0], "namespaceSelector.matchLabels"), {"kubernetes.io/metadata.name": "kube-system"}), ("podSelector", jp(tos[0], "podSelector.matchLabels"), {"k8s-app": "kube-dns"}), ("UDP+TCP 53 allowed", {("UDP", 53), ("TCP", 53)} <= ports, True)), weight=3)

pols = da is not None and al is not None
ok_dns = False
blocked = False
if pols:
    ok_dns = bool(wait_until(lambda: exec_(ns, "probe", ["nslookup", "kubernetes.default.svc.cluster.local"])[0] == 0, 30))
    prb = (items("pods", "kube-system", "k8s-app=kube-dns") or [None])[0]   # answers on 8080, which allow-dns must not open
    ip = jp(prb, "status.podIP")
    if ip:
        blocked = bool(wait_until(lambda: exec_(ns, "probe", ["wget", "-q", "-O-", "-T", "3", f"http://{ip}:8080/health"])[0] != 0, 30, every=1))
c.check("probe can still resolve DNS names while deny-all is active", ok_dns, "DNS lookup from probe fails" if pols else "not tested: deny-all or allow-dns is missing", weight=2)
c.check("probe cannot reach other Pods (egress denied)", blocked, ("probe can still reach another Pod (egress not denied)" if ip else "not tested: no helper Pod IP to connect to") if pols else "not tested: deny-all or allow-dns is missing", weight=2)

# --- RBAC
sa = get("sa", "deployer", ns)
rb = get("rolebinding", "deployer-edit", ns)
subs = jp(rb, "subjects", []) or []
c.check("ServiceAccount deployer + RoleBinding deployer-edit to ClusterRole edit",
        sa is not None and jp(rb, "roleRef.kind") == "ClusterRole" and jp(rb, "roleRef.name") == "edit"
        and any(s.get("kind") == "ServiceAccount" and s.get("name") == "deployer" and s.get("namespace", ns) == ns for s in subs),
        "ServiceAccount deployer not found" if sa is None else "RoleBinding deployer-edit not found" if rb is None else f"roleRef={jp(rb,'roleRef.kind')}/{jp(rb,'roleRef.name')}, subjects={[(s.get('kind'), s.get('namespace'), s.get('name')) for s in subs]} (want ClusterRole/edit, ServiceAccount deployer)"[:220], weight=2)
c.check("deployer can create deployments in m08-tenant", can("create", "deployments.apps", "-n", ns, f"--as={SA}"),
        "ServiceAccount deployer cannot create deployments in m08-tenant", weight=1)
c.check("deployer has no rights in namespace default", not can("create", "deployments.apps", "-n", "default", f"--as={SA}")
        and not can("list", "pods", "-n", "default", f"--as={SA}") and rb is not None,
        "; ".join(t for t, hit in (("RoleBinding deployer-edit is missing", rb is None), ("deployer can create deployments in default", seen.get(("create", "deployments.apps", "-n", "default", f"--as={SA}"))), ("deployer can list pods in default", seen.get(("list", "pods", "-n", "default", f"--as={SA}")))) if hit), weight=2)
cr = get("clusterrole", "m08-ns-viewer")
rules = jp(cr, "rules", []) or []
c.check("ClusterRole m08-ns-viewer: get/list on namespaces",
        any("namespaces" in (r.get("resources") or []) and {"get", "list"} <= set(r.get("verbs") or []) for r in rules),
        "ClusterRole m08-ns-viewer not found" if cr is None else f"rules (resources, verbs)={[(r.get('resources'), r.get('verbs')) for r in rules]} (want namespaces with get, list)"[:200], weight=1)
crb = get("clusterrolebinding", "m08-ns-viewer")
c.check("ClusterRoleBinding m08-ns-viewer binds the group m08-acme",
        jp(crb, "roleRef.name") == "m08-ns-viewer"
        and any(s.get("kind") == "Group" and s.get("name") == "m08-acme" for s in (jp(crb, "subjects", []) or [])),
        "ClusterRoleBinding m08-ns-viewer not found" if crb is None else f"roleRef={jp(crb,'roleRef.name')!r}, subjects={[(s.get('kind'), s.get('name')) for s in (jp(crb,'subjects',[]) or [])]} (want m08-ns-viewer, Group m08-acme)"[:200], weight=2)
g_yes = can("list", "namespaces", "--as=jane", "--as-group=m08-acme")
g_no = not can("list", "namespaces", "--as=jane") and not can("create", "namespaces", "--as=jane", "--as-group=m08-acme") \
    and not can("delete", "namespaces", "--as=jane", "--as-group=m08-acme")
c.check("group m08-acme can list namespaces, others cannot, and the group cannot modify them", g_yes and g_no,
        "; ".join(t for t, hit in (("group m08-acme cannot list namespaces", not g_yes), ("jane without the group can list namespaces", seen.get(("list", "namespaces", "--as=jane"))), ("group m08-acme can create namespaces", seen.get(("create", "namespaces", "--as=jane", "--as-group=m08-acme"))), ("group m08-acme can delete namespaces", seen.get(("delete", "namespaces", "--as=jane", "--as-group=m08-acme")))) if hit), weight=2)

ans = {}
for l in (read("rbac.txt") or "").splitlines():
    if "=" in l:
        a, b = l.split("=", 1)
        ans[a.strip()] = b.strip().lower()
c.check("rbac.txt holds the four can-i answers (yes, no, yes, no)",
        ans == {"deployer-create-deployments-tenant": "yes", "deployer-create-deployments-default": "no",
                "acme-list-namespaces": "yes", "jane-list-namespaces": "no"}, "rbac.txt missing or has no name=answer lines" if not ans else "wrong or missing: " + ", ".join(f"{k}={ans.get(k)!r} (want {v})" for k, v in (("deployer-create-deployments-tenant", "yes"), ("deployer-create-deployments-default", "no"), ("acme-list-namespaces", "yes"), ("jane-list-namespaces", "no")) if ans.get(k) != v), weight=2)
c.done()
