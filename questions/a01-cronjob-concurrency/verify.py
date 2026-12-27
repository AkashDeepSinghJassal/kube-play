from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a01-reports"
cj = get("cronjob", "report", ns)
c.check("CronJob report exists", cj is not None, "not found", weight=1)
ct = container(cj)
cmd = " ".join((ct or {}).get("command", []) + (ct or {}).get("args", []))
c.check("schedule runs every 2 minutes", jp(cj, "spec.schedule") in ("*/2 * * * *", "0/2 * * * *", "1-59/2 * * * *"), f"spec.schedule={jp(cj,'spec.schedule')!r} (want every 2 minutes, e.g. '*/2 * * * *')")
c.check("image busybox:1.36 and command date; sleep 90", jp(ct, "image") == "busybox:1.36" and "date" in cmd and "sleep 90" in cmd,
        diff(("image", jp(ct, "image"), "busybox:1.36")) + f" command={cmd[:80]!r} (want date; sleep 90)")
c.check("concurrencyPolicy Forbid", jp(cj, "spec.concurrencyPolicy") == "Forbid", f"spec.concurrencyPolicy={jp(cj,'spec.concurrencyPolicy')!r} (want 'Forbid')", weight=2)
c.check("history limits 2 successful / 1 failed",
        jp(cj, "spec.successfulJobsHistoryLimit") == 2 and jp(cj, "spec.failedJobsHistoryLimit") == 1,
        diff(("successfulJobsHistoryLimit", jp(cj, "spec.successfulJobsHistoryLimit"), 2),
             ("failedJobsHistoryLimit", jp(cj, "spec.failedJobsHistoryLimit"), 1)), weight=2)
c.check("startingDeadlineSeconds 60", jp(cj, "spec.startingDeadlineSeconds") == 60, f"spec.startingDeadlineSeconds={jp(cj,'spec.startingDeadlineSeconds')!r} (want 60)", weight=2)
c.check("Pod restartPolicy OnFailure", jp(pod_spec(cj), "restartPolicy") == "OnFailure", f"restartPolicy={jp(pod_spec(cj),'restartPolicy')!r} (want 'OnFailure')")
c.check("CronJob report suspended", jp(cj, "spec.suspend") is True, f"spec.suspend={jp(cj,'spec.suspend')!r} (want True)", weight=2)
old = get("cronjob", "old-report", ns)
c.check("old-report still exists and is suspended", old is not None and jp(old, "spec.suspend") is True,
        "old-report not found (it must not be deleted)" if old is None else f"old-report spec.suspend={jp(old,'spec.suspend')!r} (want True)", weight=2)
job = get("job", "report-manual", ns)
c.check("Job report-manual exists", job is not None, "not found")
owner = (jp(job, "metadata.ownerReferences", []) or [{}])[0]
c.check("Job report-manual was created from CronJob report", owner.get("kind") == "CronJob" and owner.get("name") == "report"
        or "cronjob.kubernetes.io/instantiate" in (jp(job, "metadata.annotations", {}) or {}),
        "Job report-manual not found" if job is None else "report-manual has no CronJob report ownerReference or instantiate annotation (written as a separate manifest?)", weight=2)
pods = wait_until(lambda: pods_of(ns, "job-name=report-manual"), 30) or []
names = [p["metadata"]["name"] for p in pods]
f = (read("pod.txt") or "").strip()
c.check("pod.txt holds the report-manual Pod name", bool(f) and f in names, f"file={f!r} pods={names}", weight=2)
c.done()
