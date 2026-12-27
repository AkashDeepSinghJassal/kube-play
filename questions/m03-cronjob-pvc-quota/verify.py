from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "m03-batch"

# ---- PVC
pvc = get("pvc", "archive", ns)
c.check("PVC archive: 100Mi, storageClass standard, ReadWriteOnce",
        pvc is not None and jp(pvc, "spec.resources.requests.storage") == "100Mi" and jp(pvc, "spec.storageClassName") == "standard"
        and jp(pvc, "spec.accessModes") == ["ReadWriteOnce"],
        "PVC archive not found in m03-batch" if pvc is None else wrong(("storage", jp(pvc, "spec.resources.requests.storage"), "100Mi"), ("storageClassName", jp(pvc, "spec.storageClassName"), "standard"), ("accessModes", jp(pvc, "spec.accessModes"), ["ReadWriteOnce"])), weight=2)

# ---- CronJob
cj = get("cronjob", "snap", ns)
ps = pod_spec(cj) if cj else {}
ct = container(cj, "snap") or container(cj) or {}
sc = ps.get("securityContext", {}) or {}
csc = ct.get("securityContext", {}) or {}
c.check("CronJob snap: schedule */1 * * * *, successfulJobsHistoryLimit 2, busybox:1.36",
        cj is not None and jp(cj, "spec.schedule") in ("*/1 * * * *", "* * * * *") and jp(cj, "spec.successfulJobsHistoryLimit") == 2
        and ct.get("image") == "busybox:1.36", "CronJob snap not found in m03-batch" if cj is None else wrong(("schedule", "*/1 * * * *" if jp(cj, "spec.schedule") == "* * * * *" else jp(cj, "spec.schedule"), "*/1 * * * *"), ("successfulJobsHistoryLimit", jp(cj, "spec.successfulJobsHistoryLimit"), 2), ("image", ct.get("image"), "busybox:1.36")), weight=2)
cmd = " ".join((ct.get("command") or []) + (ct.get("args") or []))
c.check("CronJob command appends date to /out/log", "date" in cmd and "/out/log" in cmd and ">>" in cmd, f"command={cmd[:100]!r} (want date >> /out/log)")
c.check("CronJob runs as user 1000 with fsGroup 2000 and runAsNonRoot",
        (sc.get("runAsUser") == 1000 or csc.get("runAsUser") == 1000) and sc.get("fsGroup") == 2000
        and (sc.get("runAsNonRoot") is True or csc.get("runAsNonRoot") is True),
        "CronJob snap not found" if cj is None else wrong(("runAsUser", 1000 if 1000 in (sc.get("runAsUser"), csc.get("runAsUser")) else csc.get("runAsUser", sc.get("runAsUser")), 1000), ("pod fsGroup", sc.get("fsGroup"), 2000), ("runAsNonRoot", sc.get("runAsNonRoot") is True or csc.get("runAsNonRoot") is True, True)), weight=3)
vols = {v["name"]: v for v in ps.get("volumes", []) or []}
mnt = next((m for m in ct.get("volumeMounts", []) or [] if m.get("mountPath") == "/out"), None)
c.check("CronJob mounts PVC archive at /out",
        bool(mnt) and jp(vols.get(mnt["name"]), "persistentVolumeClaim.claimName") == "archive", f"no volumeMount at /out; mount paths={[m.get('mountPath') for m in ct.get('volumeMounts', []) or []]}" if not mnt else f"/out is volume {mnt['name']} with claimName={jp(vols.get(mnt['name']), 'persistentVolumeClaim.claimName')!r} (want 'archive')", weight=2)

# ---- Job snap-now
job = get("job", "snap-now", ns)
# The CronJob owns snap-now, so successfulJobsHistoryLimit removes it after newer runs: the event remains.
pruned = job is None and any(e.get("reason") == "Completed" and jp(e, "involvedObject.kind") == "Job"
                             and jp(e, "involvedObject.name") == "snap-now" for e in items("events", ns))
owner = [o for o in jp(job, "metadata.ownerReferences", []) or []]
c.check("Job snap-now was created from CronJob snap",
        pruned or job is not None and any(o.get("kind") == "CronJob" and o.get("name") == "snap" for o in owner)
        or (job is not None and "cronjob.kubernetes.io/instantiate" in (jp(job, "metadata.annotations", {}) or {})),
        "Job snap-now not found" if job is None else "Job snap-now exists but was not created from CronJob snap (use --from=cronjob/snap)")
done = pruned or wait_until(lambda: (jp(get("job", "snap-now", ns), "status.succeeded") or 0) >= 1, 75)
c.check("Job snap-now completed successfully", bool(done), "Job snap-now not found" if job is None else f"no successful run within 75s; when first read: active={jp(job, 'status.active')}, failed={jp(job, 'status.failed')}, succeeded={jp(job, 'status.succeeded')}", weight=3)

# ---- quota
q = (read("quota.txt") or "")
c.check("quota.txt holds the quota rejection message (exceeded quota, persistentvolumeclaims)",
        "exceeded quota" in q and "persistentvolumeclaims" in q, "quota.txt missing or empty" if not q else f"quota.txt lacks {[s for s in ('exceeded quota', 'persistentvolumeclaims') if s not in q]}; starts {q[:80]!r}", weight=2)
c.check("PVC extra was NOT created and the quota objects are unchanged",
        get("pvc", "extra", ns) is None and jp(get("resourcequota", "cap", ns), "spec.hard.persistentvolumeclaims") == "1",
        "PVC extra exists, or ResourceQuota cap no longer has persistentvolumeclaims=1")
ep = yaml_doc("extra-pvc.yaml", "PersistentVolumeClaim")
c.check("extra-pvc.yaml is a PVC named extra", bool(ep) and jp(ep, "metadata.name") == "extra", "extra-pvc.yaml missing, invalid or not a PersistentVolumeClaim" if not ep else f"metadata.name={jp(ep, 'metadata.name')!r} (want 'extra')")

# ---- reader
rd = get("pod", "reader", ns)
mounted = rd is not None and any(jp(v, "persistentVolumeClaim.claimName") == "archive" for v in pod_spec(rd).get("volumes", []) or [])
c.check("Pod reader mounts PVC archive", mounted, "Pod reader not found in m03-batch" if rd is None else f"Pod reader claims={[jp(v, 'persistentVolumeClaim.claimName') for v in pod_spec(rd).get('volumes', []) or [] if 'persistentVolumeClaim' in v]} (want archive)", weight=2)
live = ""
owner_uid = None
if mounted and wait_until(lambda: jp(get("pod", "reader", ns), "status.phase") == "Running", 40):
    mp = next((m["mountPath"] for ct_ in pod_spec(rd).get("containers", []) for m in ct_.get("volumeMounts", []) or []
               if jp(next((v for v in pod_spec(rd).get("volumes", []) if v["name"] == m["name"]), {}), "persistentVolumeClaim.claimName") == "archive"), "/out")
    rc, live = exec_(ns, "reader", ["cat", f"{mp}/log"])
    live = live if rc == 0 else ""
    rc, o = exec_(ns, "reader", ["stat", "-c", "%u", f"{mp}/log"])
    owner_uid = o.strip() if rc == 0 else None
c.check("/out/log written by the job pod is owned by uid 1000", owner_uid == "1000", f"/out/log owner uid={owner_uid} (want 1000)" if owner_uid is not None else "could not stat /out/log from reader (Pod not using archive, not Running, or file missing)", weight=2)
lt = [l for l in (read("log.txt") or "").splitlines() if l.strip()]
livel = set(live.splitlines())
c.check("log.txt has the date lines read from the volume by reader",
        len(lt) >= 1 and all(l in livel for l in lt) and all(" 20" in l for l in lt), "log.txt missing or empty" if not lt else "could not read /out/log from reader to compare" if not livel else f"log.txt: {len([l for l in lt if l not in livel])} of {len(lt)} lines are not in /out/log, {len([l for l in lt if ' 20' not in l])} are not date lines", weight=2)
c.done()
