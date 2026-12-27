from kcheck import *

c = Checker()
SA, DEP = "b19-ci:pipeline", "deployments.apps"
c.check("ClusterRole b19-deployer exists", get("clusterrole", "b19-deployer") is not None, "ClusterRole b19-deployer not found")
for ns, want in (("b19-dev", "b19-deployer"), ("b19-prod", "view")):
    rb = get("rolebinding", "pipeline", ns)
    subs = [f"{s.get('namespace', '')}:{s.get('name')}" for s in jp(rb, "subjects", []) or [] if s.get("kind") == "ServiceAccount"]
    c.check(f"RoleBinding pipeline in {ns} uses ClusterRole {want}",
            jp(rb, "roleRef.kind") == "ClusterRole" and jp(rb, "roleRef.name") == want and SA in subs,
            f"RoleBinding pipeline not found in {ns}" if rb is None else f"role={jp(rb, 'roleRef.kind')}/{jp(rb, 'roleRef.name')}, ServiceAccounts={subs}", weight=2)
missing = [v for v in ("get", "list", "create", "patch") if not can_i(SA, v, DEP, "b19-dev")]
c.check("pipeline can get, list, create and patch Deployments in b19-dev", not missing, f"not allowed: {', '.join(missing)}", weight=2)
extra = [f"{v} {r}" for v, r in (("delete", DEP), ("get", "secrets"), ("create", "pods")) if can_i(SA, v, r, "b19-dev") is not False]
c.check("nothing else in b19-dev", not missing and not extra,
        f"should not be allowed: {', '.join(extra)}" if extra else "checked once the access to b19-dev works")
look = can_i(SA, "list", DEP, "b19-prod")
write = [v for v in ("create", "patch", "delete") if can_i(SA, v, DEP, "b19-prod") is not False]
c.check("pipeline can only look in b19-prod", look and not write,
        f"should not be allowed in b19-prod: {', '.join(write)}" if write else "pipeline cannot list Deployments in b19-prod", weight=2)
other = [n for n in ("default", "b19-ci", "kube-system") if can_i(SA, "list", DEP, n) is not False]
c.check("no access to other Namespaces", bool(look) and not missing and not other,
        f"can list Deployments in: {', '.join(other)} (is there a ClusterRoleBinding?)" if other else "checked once b19-dev and b19-prod work")
ans = (read("prod-create") or "").strip()
c.check("prod-create contains the right answer", ans == "no" and bool(look), f"file contains {ans!r}" if ans != "no" else "checked once the access to b19-prod works")
c.done()
