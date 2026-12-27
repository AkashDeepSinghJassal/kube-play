import kcheck
from kcheck import *
c = Checker()


seen = {}  # what each lookup below returned, used only for the messages


def get(kind, name=None, ns=None, selector=None):
    obj = kcheck.get(kind, name, ns, selector)
    seen[kind] = obj
    return obj


def answered(value):
    return ", ".join(k for k, v in asked.items() if v is value)


ns = "a12-rbac"
SA = "system:serviceaccount:a12-rbac:deployer"


asked = {}  # answers so far, used only for the messages


def can(verb, res, n=None):
    args = ["auth", "can-i", verb, res, f"--as={SA}"] + (["-n", n] if n else [])
    rc, out, _ = kubectl(*args)
    key = f"{verb} {res}" + (f" in {n}" if n else "")
    asked[key] = out.strip() == "yes"
    return asked[key]


c.check("over-privileged RoleBinding old is deleted", get("rolebinding", "old", ns) is None, "rolebinding old still exists", weight=2)
c.check("Role dep-manager + RoleBinding dep-manager exist",
        get("role", "dep-manager", ns) is not None and get("rolebinding", "dep-manager", ns) is not None, "Role dep-manager not found" if seen.get("role") is None else "RoleBinding dep-manager not found")
c.check("ClusterRole + ClusterRoleBinding a12-node-reader exist",
        get("clusterrole", "a12-node-reader") is not None and get("clusterrolebinding", "a12-node-reader") is not None,
        "ClusterRole a12-node-reader not found" if seen.get("clusterrole") is None else "ClusterRoleBinding a12-node-reader not found")
pos_ok = all(can(v, "deployments.apps", ns) for v in ["get", "list", "watch", "create", "update", "patch"])
c.check("can get/list/watch/create/update/patch deployments", pos_ok, f"deployer is not allowed to: {answered(False)}", weight=2)
c.check("can get/list pods and get pods/log",
        can("get", "pods", ns) and can("list", "pods", ns) and can("get", "pods/log", ns), f"deployer is not allowed to: {answered(False).split(', ')[-1]}")
c.check("can get/list/watch nodes (cluster-wide)", all(can(v, "nodes") for v in ["get", "list", "watch"]), f"deployer is not allowed to: {answered(False).split(', ')[-1]}")
c.check("cannot delete deployments", not can("delete", "deployments.apps", ns), "deployer is allowed to delete deployments in a12-rbac", weight=2)
c.check("cannot read secrets or create pods or delete pods",
        not can("get", "secrets", ns) and not can("create", "pods", ns) and not can("delete", "pods", ns),
        f"deployer must not be allowed to: {next((k for k in ('get secrets in a12-rbac', 'create pods in a12-rbac', 'delete pods in a12-rbac') if asked.get(k)), 'access secrets/pods')}", weight=2)
c.check("no access in other namespaces", not can("get", "deployments.apps", "default") and not can("list", "pods", "kube-system"),
        f"access leaks outside a12-rbac: {next((k for k in ('get deployments.apps in default', 'list pods in kube-system') if asked.get(k)), 'other namespaces')}")
c.check("cannot modify nodes", not can("delete", "nodes") and not can("patch", "nodes"), f"deployer must not be allowed to: {next((k for k in ('delete nodes', 'patch nodes') if asked.get(k)), 'modify nodes')}")
pod = get("pod", "checker", ns)
c.check("Pod checker uses ServiceAccount deployer", jp(pod, "spec.serviceAccountName") == "deployer", "Pod checker not found" if pod is None else f"spec.serviceAccountName={jp(pod,'spec.serviceAccountName')!r} (want 'deployer')")
c.check("Pod checker is Running (busybox:1.36)", jp(pod, "status.phase") == "Running" and jp(container(pod), "image") == "busybox:1.36",
        "Pod checker not found" if pod is None else f"phase={jp(pod,'status.phase')} (want Running), image={jp(container(pod),'image')!r} (want 'busybox:1.36')")
f = read("can-i.txt") or ""
c.check("can-i.txt is the can-i --list output for deployer",
        "deployments" in f and "pods/log" in f and "nodes" in f and "*.*" not in f,
        f"can-i.txt lacks {[w for w in ('deployments', 'pods/log', 'nodes') if w not in f]}, contains '*.*'={'*.*' in f} (wrong account or namespace?)" if f else "can-i.txt is missing or empty")
c.done()
