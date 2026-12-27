from kcheck import *

c = Checker()
ns, SA = "b17-reports", "b17-reports:report-reader"
sa, role, rb = get("sa", "report-reader", ns), get("role", "pod-reader", ns), get("rolebinding", "report-reader", ns)
c.check("ServiceAccount report-reader exists", sa is not None, "ServiceAccount report-reader not found in b17-reports")
c.check("Role pod-reader exists", role is not None, "Role pod-reader not found in b17-reports")
ref = jp(rb, "roleRef", {}) or {}
subs = [f"{s.get('kind')} {s.get('namespace', '')}/{s.get('name')}" for s in jp(rb, "subjects", []) or []]
c.check("RoleBinding report-reader links the Role and the ServiceAccount",
        (ref.get("kind"), ref.get("name")) == ("Role", "pod-reader") and subs == [f"ServiceAccount {ns}/report-reader"],
        "RoleBinding report-reader not found" if rb is None else f"role={ref.get('kind')}/{ref.get('name')}, subjects={subs}", weight=2)
missing = [v for v in ("get", "list", "watch") if not can_i(SA, v, "pods", ns)]
c.check("report-reader can get, list and watch Pods", not missing, f"not allowed: {', '.join(missing)}", weight=2)
extra = [f"{v} {r}" for v, r in (("create", "pods"), ("delete", "pods"), ("get", "secrets"), ("list", "configmaps"))
         if can_i(SA, v, r, ns) is not False]
c.check("report-reader can do nothing else", not missing and not extra,
        f"should not be allowed: {', '.join(extra)}" if extra else "checked once reading Pods works")
d = get("deploy", "reporter", ns)
used = jp(pod_spec(d), "serviceAccountName") or "default"
c.check("Deployment reporter runs as report-reader and is ready",
        used == "report-reader" and wait_until(lambda: deploy_ready(ns, "reporter"), 30),
        f"serviceAccountName={used}" if used != "report-reader" else "rollout is not finished", weight=2)
c.done()
