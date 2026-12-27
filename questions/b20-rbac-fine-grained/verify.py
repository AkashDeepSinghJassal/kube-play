from kcheck import *

c = Checker()
ns, SA, DEP = "b20-vault", "b20-vault:rotator", "deployments.apps"
rb = get("rolebinding", "rotator", ns)
subs = [f"{s.get('namespace', '')}:{s.get('name')}" for s in jp(rb, "subjects", []) or [] if s.get("kind") == "ServiceAccount"]
c.check("Role rotator exists", get("role", "rotator", ns) is not None, "Role rotator not found in b20-vault")
bound = jp(rb, "roleRef.kind") == "Role" and jp(rb, "roleRef.name") == "rotator" and subs == [SA]
c.check("RoleBinding rotator uses Role rotator", bound,
        "RoleBinding rotator not found" if rb is None else f"role={jp(rb, 'roleRef.name')}, ServiceAccounts={subs}", weight=2)
c.check("Role everything is deleted", bound and get("role", "everything", ns) is None,
        "Role everything still exists" if get("role", "everything", ns) else "checked once the RoleBinding is right")
missing = [v for v in ("get", "update") if not can_i(SA, v, "secrets/db-cred", ns)]
c.check("can get and update Secret db-cred", bound and not missing,
        f"not allowed: {', '.join(missing)}" if missing else "allowed, but not through Role rotator", weight=2)
extra = [f"{v} {r}" for v, r in (("get", "secrets/api-key"), ("update", "secrets/api-key"), ("list", "secrets"), ("delete", "secrets/db-cred"))
         if can_i(SA, v, r, ns) is not False]
c.check("no access to other Secrets", bound and not missing and not extra,
        f"should not be allowed: {', '.join(extra)}" if extra else "checked once the access to db-cred works", weight=2)
noscale = [v for v in ("get", "patch") if not can_i(SA, v, DEP, ns, "scale")]
c.check("can get and patch the scale of Deployments", bound and not noscale,
        f"not allowed on deployments/scale: {', '.join(noscale)}" if noscale else "allowed, but not through Role rotator", weight=2)
wide = [f"{v} {r}" for v, r in (("patch", DEP), ("get", DEP), ("delete", DEP), ("list", "pods")) if can_i(SA, v, r, ns) is not False]
c.check("no access to the Deployments themselves or to Pods", bound and not noscale and not wide,
        f"should not be allowed: {', '.join(wide)}" if wide else "checked once scaling works", weight=2)
c.done()
