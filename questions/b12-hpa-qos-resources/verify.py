from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b12-scale"

d = get("deploy", "worker", ns)
res = jp(container(d), "resources", {}) or {}
rq, lm = res.get("requests") or {}, res.get("limits") or {}
c.check("worker requests cpu 100m / memory 64Mi", rq.get("cpu") == "100m" and rq.get("memory") == "64Mi", wrong(("requests.cpu", rq.get("cpu"), "100m"), ("requests.memory", rq.get("memory"), "64Mi")), weight=2)
c.check("worker limits cpu 200m / memory 128Mi", lm.get("cpu") == "200m" and lm.get("memory") == "128Mi", wrong(("limits.cpu", lm.get("cpu"), "200m"), ("limits.memory", lm.get("memory"), "128Mi")), weight=2)
c.check("worker rollout finished with 2 ready replicas", bool(wait_until(lambda: deploy_ready(ns, "worker"), 60)), "Deployment worker not found" if d is None else f"not rolled out within 60s; readyReplicas={jp(d,'status.readyReplicas',0)}, updatedReplicas={jp(d,'status.updatedReplicas',0)} when first read (want 2)")

h = get("hpa", "worker", ns)
c.check("HPA worker exists targeting Deployment worker",
        jp(h, "spec.scaleTargetRef.kind") == "Deployment" and jp(h, "spec.scaleTargetRef.name") == "worker",
        "HPA worker not found" if h is None else wrong(("scaleTargetRef.kind", jp(h, "spec.scaleTargetRef.kind"), "Deployment"), ("scaleTargetRef.name", jp(h, "spec.scaleTargetRef.name"), "worker")), weight=2)
c.check("HPA min 2 / max 6", jp(h, "spec.minReplicas") == 2 and jp(h, "spec.maxReplicas") == 6,
        wrong(("minReplicas", jp(h,'spec.minReplicas'), 2), ("maxReplicas", jp(h,'spec.maxReplicas'), 6)))
mets = {}
for m in (jp(h, "spec.metrics", []) or []):
    if m.get("type") == "Resource":
        t = jp(m, "resource.target", {}) or {}
        mets[jp(m, "resource.name")] = (t.get("type"), t.get("averageUtilization"))
c.check("HPA cpu Utilization 60", mets.get("cpu") == ("Utilization", 60), f"cpu metric (target type, averageUtilization)={mets.get('cpu')} (want ('Utilization', 60)); None means no cpu Resource metric", weight=2)
c.check("HPA memory Utilization 70", mets.get("memory") == ("Utilization", 70), f"memory metric (target type, averageUtilization)={mets.get('memory')} (want ('Utilization', 70)); None means no memory Resource metric", weight=2)
c.check("HPA scaleDown stabilizationWindowSeconds 120",
        jp(h, "spec.behavior.scaleDown.stabilizationWindowSeconds") == 120,
        f"behavior.scaleDown.stabilizationWindowSeconds={jp(h,'spec.behavior.scaleDown.stabilizationWindowSeconds')} (want 120)", weight=2)
f = yaml_doc("hpa.yaml", "HorizontalPodAutoscaler")
rawf = read("hpa.yaml") or ""
c.check("hpa.yaml saved as autoscaling/v2 HPA worker",
        f is not None and jp(f, "metadata.name") == "worker" and "autoscaling/v2" in rawf and "autoscaling/v2beta" not in rawf,
        "hpa.yaml missing, invalid or not a HorizontalPodAutoscaler" if f is None else wrong(("metadata.name", jp(f, "metadata.name"), "worker"), ("apiVersion is autoscaling/v2", "autoscaling/v2" in rawf and "autoscaling/v2beta" not in rawf, True)))

q1 = get("pod", "qos-1", ns)
c.check("Pod qos-1 recreated as Guaranteed", jp(q1, "status.qosClass") == "Guaranteed", "Pod qos-1 not found" if q1 is None else f"qos-1 qosClass={jp(q1,'status.qosClass')} (want Guaranteed: cpu and memory requests equal to limits)", weight=2)
c.check("qos-1 still busybox:1.36 running sleep and Running",
        jp(container(q1), "image") == "busybox:1.36" and "sleep" in " ".join(jp(container(q1), "command", []) or [])
        and jp(q1, "status.phase") == "Running", "Pod qos-1 not found" if q1 is None else wrong(("image", jp(container(q1), "image"), "busybox:1.36"), ("command runs sleep", "sleep" in " ".join(jp(container(q1), "command", []) or []), True), ("phase", jp(q1, "status.phase"), "Running")))
q2, q3 = get("pod", "qos-2", ns), get("pod", "qos-3", ns)
c.check("qos-2 (Burstable) and qos-3 (BestEffort) left unchanged",
        jp(q2, "status.qosClass") == "Burstable" and jp(q3, "status.qosClass") == "BestEffort", wrong(("qos-2 qosClass", jp(q2, "status.qosClass"), "Burstable"), ("qos-3 qosClass", jp(q3, "status.qosClass"), "BestEffort")))
lines = [l.strip() for l in (read("qos.txt") or "").splitlines() if l.strip()]
c.check("qos.txt: qos-1=Guaranteed, qos-2=Burstable, qos-3=BestEffort",
        lines == ["qos-1=Guaranteed", "qos-2=Burstable", "qos-3=BestEffort"], f"qos.txt lines={lines[:5]} (want qos-1=Guaranteed, qos-2=Burstable, qos-3=BestEffort in that order)"[:200], weight=2)
c.done()
