import re
from kcheck import *

c = Checker()
ns = "q21-render"


def qty(v):
    m = re.fullmatch(r"([\d.]+)(m|k|M|G|Ki|Mi|Gi)?", str(v))
    if not m:
        return None
    mult = {None: 1, "m": 0.001, "k": 1e3, "M": 1e6, "G": 1e9, "Ki": 2**10, "Mi": 2**20, "Gi": 2**30}
    return round(float(m.group(1)) * mult[m.group(2)], 4)


d = get("deploy", "pdf-render", ns)
ct = container(d, "renderer") or {}
res = ct.get("resources") or {}
req, lim = res.get("requests") or {}, res.get("limits") or {}
c.check("each container requests 40m CPU and 32Mi memory", qty(req.get("cpu")) == 0.04 and qty(req.get("memory")) == 32 * 2**20,
        f"requests={req}" if d else "Deployment pdf-render not found", weight=2)
c.check("the memory limit is the largest that fits 4 times", qty(lim.get("memory")) == 64 * 2**20, f"limits={lim}" if d else "Deployment pdf-render not found", weight=3)
c.check("the Pods run as render-sa", d is not None and jp(pod_spec(d), "serviceAccountName") == "render-sa",
        f"serviceAccountName={jp(pod_spec(d), 'serviceAccountName')}" if d else "Deployment pdf-render not found", weight=2)
ok = d is not None and jp(d, "spec.replicas") == 4 and ct.get("image") == "nginx:1.27-alpine" and bool(res) and wait_until(lambda: deploy_ready(ns, "pdf-render"), 40)
c.check("all 4 replicas are ready", ok, ready_info(d, 4), weight=2)
hard = jp(get("resourcequota", "render-budget", ns), "spec.hard", {}) or {}
same = set(hard) == {"limits.memory", "requests.cpu"} and qty(hard.get("limits.memory")) == 256 * 2**20 and qty(hard.get("requests.cpu")) == 0.2
c.check("the quota was not changed", ok and same, f"hard={hard}" if ok else "checked once all 4 replicas are ready")
c.done()
