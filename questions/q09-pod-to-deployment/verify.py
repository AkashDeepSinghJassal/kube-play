from kcheck import *

c = Checker()
ns = "q09-warehouse"


def template_bad(d):
    ct, sp = container(d) or {}, pod_spec(d) or {}
    env = {e["name"]: e.get("value") for e in ct.get("env") or []}
    empty = {v["name"] for v in sp.get("volumes") or [] if "emptyDir" in v}
    vol = any((m.get("mountPath") or "").rstrip("/") == "/queue" and m["name"] in empty for m in ct.get("volumeMounts") or [])
    return wrong(("image", ct.get("image"), "busybox:1.36"),
                 ("command kept", "/queue/labels" in " ".join((ct.get("command") or []) + (ct.get("args") or [])), True),
                 ("PAPER", env.get("PAPER"), "a6"), ("emptyDir at /queue", vol, True))


def sec_bad(d):
    s, ps = (container(d) or {}).get("securityContext") or {}, (pod_spec(d) or {}).get("securityContext") or {}
    return wrong(("runAsUser", s.get("runAsUser", ps.get("runAsUser")), 1500), ("runAsNonRoot", s.get("runAsNonRoot", ps.get("runAsNonRoot")), True),
                 ("allowPrivilegeEscalation", s.get("allowPrivilegeEscalation"), False), ("readOnlyRootFilesystem", s.get("readOnlyRootFilesystem"), True))


d = get("deploy", "label-printer", ns)
in_line = d is not None and not template_bad(d)
c.check("the Deployment has the Pod's settings", in_line, template_bad(d) if d else "Deployment label-printer not found", weight=3)
c.check("the container is locked down", d is not None and not sec_bad(d), sec_bad(d) if d else "Deployment label-printer not found", weight=4)
two = d is not None and jp(d, "spec.replicas") == 2 and wait_until(lambda: deploy_ready(ns, "label-printer"), 45)
c.check("2 replicas are ready", two, ready_info(get("deploy", "label-printer", ns), 2), weight=2)
old = get("pod", "label-printer-old", ns)
gone = old is None or bool(jp(old, "metadata.deletionTimestamp"))
c.check("the hand-made Pod is gone", in_line and gone,
        "Pod label-printer-old still exists" if in_line else "checked once the Deployment has the Pod's settings")
c.done()
