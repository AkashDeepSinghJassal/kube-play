from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a09-legacy"
d = get("deploy", "api", ns)
c.check("Deployment api applied (apps/v1, selector app=api)", d is not None and jp(d, "spec.selector.matchLabels.app") == "api", "Deployment api not found" if d is None else f"spec.selector.matchLabels.app={jp(d,'spec.selector.matchLabels.app')!r} (want 'api')", weight=2)
c.check("Deployment api has 2 ready replicas", wait_until(lambda: jp(d, "spec.replicas") == 2 and deploy_ready(ns, "api"), 60), "Deployment api not found" if d is None else f"replicas not all ready within 60s (spec.replicas={jp(d,'spec.replicas')}, want 2)")
cj = get("cronjob", "cleanup", ns)
c.check("CronJob cleanup applied with schedule */10 * * * *", cj is not None and jp(cj, "spec.schedule") == "*/10 * * * *", "CronJob cleanup not found" if cj is None else f"spec.schedule={jp(cj,'spec.schedule')!r} (want '*/10 * * * *')", weight=2)
c.check("CronJob keeps busybox:1.36 and OnFailure",
        jp(container(cj), "image") == "busybox:1.36" and jp(pod_spec(cj), "restartPolicy") == "OnFailure", diff(("image", jp(container(cj), "image"), "busybox:1.36"), ("restartPolicy", jp(pod_spec(cj), "restartPolicy"), "OnFailure")))
h = get("hpa", "api", ns)
c.check("HPA api applied (autoscaling/v2)", h is not None, "HorizontalPodAutoscaler api not found", weight=2)
c.check("HPA targets Deployment api, 2..4, cpu 80%",
        jp(h, "spec.scaleTargetRef.name") == "api" and jp(h, "spec.minReplicas") == 2 and jp(h, "spec.maxReplicas") == 4
        and jp(h, "spec.metrics.0.resource.target.averageUtilization") == 80, diff(("scaleTargetRef.name", jp(h, "spec.scaleTargetRef.name"), "api"), ("minReplicas", jp(h, "spec.minReplicas"), 2),
             ("maxReplicas", jp(h, "spec.maxReplicas"), 4),
             ("cpu averageUtilization", jp(h, "spec.metrics.0.resource.target.averageUtilization"), 80)))
p = get("pdb", "api", ns)
c.check("PDB api applied (policy/v1) with minAvailable 1 on app=api",
        p is not None and jp(p, "spec.minAvailable") == 1 and jp(p, "spec.selector.matchLabels.app") == "api", "PodDisruptionBudget api not found" if p is None else diff(("minAvailable", jp(p, "spec.minAvailable"), 1),
             ("selector app", jp(p, "spec.selector.matchLabels.app"), "api")), weight=2)
bad = [f for f in ("cronjob", "hpa", "pdb", "deploy")
       if any(x in (read(f"manifests/{f}.yaml") or "") for x in ("v1beta1", "v2beta2"))]
c.check("manifest files no longer use removed APIs", not bad and read("manifests/cronjob.yaml") is not None, f"removed apiVersion still in manifests: {bad}" if bad else "manifests/cronjob.yaml is missing")
want = {"Deployment": "apps/v1", "CronJob": "batch/v1", "HorizontalPodAutoscaler": "autoscaling/v2", "PodDisruptionBudget": "policy/v1"}
got = {}
for l in (read("apis.txt") or "").splitlines():
    if "=" in l:
        a, b = l.split("=", 1)
        got[a.strip()] = b.strip()
c.check("apis.txt lists Kind=apiVersion for the four objects", got == want, ("apis.txt: " + (diff(*[(k, got.get(k), v) for k, v in want.items()]) or f"unexpected extra lines: {[k for k in got if k not in want]}"))[:200], weight=2)
c.done()
