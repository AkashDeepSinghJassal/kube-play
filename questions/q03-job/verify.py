from kcheck import *

c = Checker()
ns = "q03-photos"


def bad(j):
    ct = container(j) or {}
    argv = [str(x) for x in (ct.get("command") or []) + (ct.get("args") or [])]
    text = argv[-1] if argv else ""
    shell = (bool(argv) and argv[0].rsplit("/", 1)[-1] in ("sh", "ash", "bash")
             and "echo" in text and "resized" in text and "sleep 2" in text)
    return wrong(("completions", jp(j, "spec.completions"), 6), ("parallelism", jp(j, "spec.parallelism"), 3),
                 ("activeDeadlineSeconds", jp(j, "spec.activeDeadlineSeconds"), 90),
                 ("backoffLimit", jp(j, "spec.backoffLimit"), 1), ("container", ct.get("name"), "resizer"),
                 ("image", ct.get("image"), "busybox:1.36"), ("prints and sleeps as asked", shell, True),
                 ("restartPolicy allowed for a Job", jp(pod_spec(j), "restartPolicy") in ("Never", "OnFailure"), True))


f = yaml_doc("resize.yaml", "Job")
ok_file = f is not None and jp(f, "metadata.name") == "resize-photos" and jp(f, "metadata.namespace") in (ns, None) and not bad(f)
c.check("resize.yaml holds the repaired Job", ok_file,
        "resize.yaml is missing or has no Job" if f is None else bad(f) or f"name={jp(f, 'metadata.name')}, namespace={jp(f, 'metadata.namespace')}", weight=2)
j = get("job", "resize-photos", ns)
c.check("the Job in the cluster has the right settings", j is not None and not bad(j), bad(j) if j else "Job resize-photos not found in q03-photos", weight=3)
done = wait_until(lambda: jp(get("job", "resize-photos", ns), "status.succeeded", 0) == 6, 40) if j else False
c.check("6 Pods succeeded", done, f"succeeded={jp(get('job', 'resize-photos', ns), 'status.succeeded', 0)}", weight=2)
good = [jp(p, "metadata.name") for p in items("pods", ns, "job-name=resize-photos") if jp(p, "status.phase") == "Succeeded"]
words = (read("done-pod.txt") or "").split()
name = words[0].removeprefix("pod/") if len(words) == 1 else None
c.check("done-pod.txt names a Pod that succeeded", name in good,
        f"file contains {' '.join(words)[:80]!r}, succeeded Pods of the Job: {len(good)}" if words else "done-pod.txt is missing or empty")
c.done()
