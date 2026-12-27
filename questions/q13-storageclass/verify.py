from kcheck import *

c = Checker()
ns = "q13-darkroom"
sc = get("sc", "q13-ondemand")
missing = "StorageClass q13-ondemand not found"
c.check("StorageClass q13-ondemand uses the right provisioner", jp(sc, "provisioner") == "rancher.io/local-path",
        f"provisioner={jp(sc, 'provisioner')}" if sc else missing, weight=2)
c.check("volumes are created when a Pod uses the claim", jp(sc, "volumeBindingMode") == "WaitForFirstConsumer",
        f"volumeBindingMode={jp(sc, 'volumeBindingMode')}" if sc else missing)
c.check("volumes are kept after the claim is deleted", jp(sc, "reclaimPolicy") == "Retain",
        f"reclaimPolicy={jp(sc, 'reclaimPolicy')}" if sc else missing)
c.check("volumes can be expanded", jp(sc, "allowVolumeExpansion") is True,
        f"allowVolumeExpansion={jp(sc, 'allowVolumeExpansion')}" if sc else missing)
p = get("pod", "lab", ns)
if p:
    p = wait_until(lambda: (lambda x: x if is_ready(x) else None)(get("pod", "lab", ns)), 30) or get("pod", "lab", ns)
vols = {v["name"] for v in jp(p, "spec.volumes", []) or [] if jp(v, "persistentVolumeClaim.claimName") == "negatives"}
at = any(m["name"] in vols and (m.get("mountPath") or "").rstrip("/") == "/film" for m in jp(container(p), "volumeMounts", []) or [])
c.check("Pod lab runs with the claim at /film", p is not None and is_ready(p) and at and jp(container(p), "image") == "busybox:1.36",
        f"ready={is_ready(p)}, image={jp(container(p), 'image')}, claim mounted at /film={at}" if p else "Pod lab not found", weight=2)
pvc = get("pvc", "negatives", ns)
bound = jp(pvc, "status.phase") == "Bound"
w = wrong(("storageClassName", jp(pvc, "spec.storageClassName"), "q13-ondemand"), ("request", jp(pvc, "spec.resources.requests.storage"), "4Gi"),
          ("accessModes", jp(pvc, "spec.accessModes"), ["ReadWriteOnce"]))
c.check("claim negatives is Bound and unchanged", bound and not w,
        (w or f"phase={jp(pvc, 'status.phase')}") if pvc else "claim negatives not found", weight=2)
vol = jp(pvc, "spec.volumeName")
words = (read("volume-name.txt") or "").split()
c.check("volume-name.txt names the volume of the claim", bound and len(words) == 1 and words[0].split("/")[-1] == vol,
        f"file contains {' '.join(words)[:80]!r}" if words else "volume-name.txt is missing or empty")
c.done()
