from kcheck import *

c = Checker()
ns = "q12-museum"


def phase():
    return jp(get("pvc", "scans", ns), "status.phase")


pvc = get("pvc", "scans", ns)
bound = (pvc is not None and jp(pvc, "spec.volumeName") is not None and wait_until(lambda: phase() == "Bound", 10)) or \
    (pvc is not None and wait_until(lambda: phase() == "Bound", 4))
pvc = get("pvc", "scans", ns)
on_pv = bool(bound) and jp(pvc, "spec.volumeName") == "q12-museum-pv"
c.check("claim scans is bound to q12-museum-pv", on_pv,
        f"phase={jp(pvc, 'status.phase')}, volume={jp(pvc, 'spec.volumeName')}" if pvc else "claim scans not found", weight=4)
req = jp(pvc, "spec.resources.requests.storage")
c.check("the bound claim asks for 300Mi", on_pv and req == "300Mi",
        f"request={req}" if on_pv else "checked once the claim is bound to the volume")
pv = get("pv", "q12-museum-pv")
w = wrong(("capacity", jp(pv, "spec.capacity.storage"), "500Mi"), ("accessModes", jp(pv, "spec.accessModes"), ["ReadWriteMany"]),
          ("storageClassName", jp(pv, "spec.storageClassName"), "museum-disk"), ("hostPath", jp(pv, "spec.hostPath.path"), "/mnt/museum"))
c.check("the PersistentVolume was not changed", on_pv and pv is not None and not w,
        (w or "volume not found") if on_pv else "checked once the claim is bound to the volume")
d = get("deploy", "gallery", ns)
vols = {v["name"]: v for v in jp(pod_spec(d), "volumes", []) or [] if jp(v, "persistentVolumeClaim.claimName") == "scans"} if d else {}
m = next((x for x in jp(container(d), "volumeMounts", []) or [] if x["name"] in vols), {}) if d else {}
at = (m.get("mountPath") or "").rstrip("/") == "/usr/share/nginx/html/scans"
c.check("gallery mounts the claim at the path", at, f"mount={m}" if m else "gallery does not mount the claim scans", weight=2)
ro = m.get("readOnly") is True or jp(vols.get(m.get("name")), "persistentVolumeClaim.readOnly") is True
c.check("the mount is read-only", ro, f"mount={m}" if m else "gallery does not mount the claim scans", weight=2)
two = at and jp(d, "spec.replicas") == 2 and wait_until(lambda: deploy_ready(ns, "gallery"), 40)
c.check("2 replicas are ready with the scans", two,
        ready_info(get("deploy", "gallery", ns), 2) if at else "checked once gallery mounts the claim", weight=2)
c.done()
