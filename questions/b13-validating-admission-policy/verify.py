from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns, free = "b13-policy", "b13-free"
NAME = "b13-replica-limit"

pol = get("validatingadmissionpolicy", NAME)
bind = get("validatingadmissionpolicybinding", NAME)

rules = jp(pol, "spec.matchConstraints.resourceRules", []) or []
r_ok = any("apps" in (r.get("apiGroups") or []) and "deployments" in (r.get("resources") or [])
           and {"CREATE", "UPDATE"} <= set(r.get("operations") or []) for r in rules)
c.check("policy b13-replica-limit matches apps/deployments on CREATE and UPDATE", pol is not None and r_ok,
        f"rules (apiGroups, resources, operations)={[(r.get('apiGroups'), r.get('resources'), r.get('operations')) for r in rules]} (want apps, deployments, CREATE+UPDATE)"[:220] if pol else "policy b13-replica-limit not found", weight=2)
vals = jp(pol, "spec.validations", []) or []
c.check("policy validation: object.spec.replicas <= 5 / message 'max 5 replicas'",
        any("object.spec.replicas" in v.get("expression", "") and "5" in v.get("expression", "")
            and v.get("message") == "max 5 replicas" for v in vals), f"validations (expression, message)={[(v.get('expression'), v.get('message')) for v in vals]} (want object.spec.replicas <= 5, 'max 5 replicas')"[:220] if pol else "policy b13-replica-limit not found", weight=2)
c.check("binding references the policy with validationActions [Deny]",
        jp(bind, "spec.policyName") == NAME and sorted(jp(bind, "spec.validationActions", []) or []) == ["Deny"],
        "binding b13-replica-limit not found" if bind is None else wrong(("policyName", jp(bind,'spec.policyName'), NAME), ("validationActions", jp(bind,'spec.validationActions'), ["Deny"])), weight=2)
c.check("binding namespaceSelector selects b13=guarded",
        jp(bind, "spec.matchResources.namespaceSelector.matchLabels.b13") == "guarded",
        "binding b13-replica-limit not found" if bind is None else f"namespaceSelector={jp(bind,'spec.matchResources.namespaceSelector')} (want matchLabels b13: guarded)"[:200], weight=2)

docs = yaml_docs("vap.yaml")
kinds = {d.get("kind") for d in docs}
c.check("vap.yaml contains the policy and the binding",
        {"ValidatingAdmissionPolicy", "ValidatingAdmissionPolicyBinding"} <= kinds, f"kinds in vap.yaml={sorted(str(k) for k in kinds)} (want the policy and the binding; [] means missing or invalid)"[:200])


def dry(*args):
    rc, out, err = kubectl(*args, "--dry-run=server")
    return rc, (out + err)


def create8():
    return dry("create", "deployment", "b13-probe", "-n", ns, "--image=nginx:1.27-alpine", "--replicas=8")


def denied_create():
    rc, msg = create8()
    return (rc != 0 and "max 5 replicas" in msg)


active = False
if pol is not None and bind is not None:
    active = bool(wait_until(denied_create, 40, every=3))
c.check("server-side dry-run: creating a Deployment with 8 replicas in b13-policy is denied ('max 5 replicas')",
        active, "not denied (policy missing, not bound, or not active)", weight=3)
rc, msg = dry("create", "deployment", "b13-probe", "-n", ns, "--image=nginx:1.27-alpine", "--replicas=4")
c.check("dry-run: creating a Deployment with 4 replicas is allowed", pol is not None and bind is not None and rc == 0,
        msg.strip()[:120] or "no policy yet")
rc, msg = dry("patch", "deploy", "ok", "-n", ns, "-p", '{"spec":{"replicas":8}}')
c.check("dry-run: updating Deployment ok to 8 replicas is denied (UPDATE covered)",
        rc != 0 and "max 5 replicas" in msg, msg.strip()[:120] or "accepted", weight=2)
rc, msg = dry("create", "deployment", "b13-probe", "-n", free, "--image=nginx:1.27-alpine", "--replicas=8")
c.check("namespace b13-free (not labelled) is not restricted", pol is not None and bind is not None and rc == 0,
        msg.strip()[:120] or "policy not created yet")

ok = get("deploy", "ok", ns)
c.check("Deployment ok ends with 4 replicas", jp(ok, "spec.replicas") == 4, f"replicas={jp(ok,'spec.replicas')} (want 4; None means Deployment ok not found)", weight=2)
den = read("denied.txt") or ""
c.check("denied.txt holds the API server rejection ('max 5 replicas')", "max 5 replicas" in den, f"denied.txt={den[:100]!r} (want the rejection containing 'max 5 replicas')", weight=2)
c.done()
