from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def rule_list(rules):
    found = [f"{r.get('action')} {jp(r, 'onExitCodes.operator')} {jp(r, 'onExitCodes.values')}" for r in rules]
    return "; ".join(found)[:100] or "no rules"
def job_state(st):
    st = st or {}
    why = [x.get("reason") for x in st.get("conditions") or [] if x.get("reason")]
    return f"succeeded={st.get('succeeded', 0)} (want 5), failed={st.get('failed', 0)}, reason={why[:2]}"


ns = "a02-batch"
j = get("job", "shard", ns)
c.check("Job shard exists", j is not None, "not found")
ct = container(j, "main")
c.check("container main, image busybox:1.36", jp(ct, "image") == "busybox:1.36", f"first container name={jp(container(j),'name')!r} image={jp(container(j),'image')!r} (want name 'main', image 'busybox:1.36')")
c.check("completionMode Indexed", jp(j, "spec.completionMode") == "Indexed", f"spec.completionMode={jp(j,'spec.completionMode')!r} (want 'Indexed')", weight=2)
c.check("completions 5, parallelism 2", jp(j, "spec.completions") == 5 and jp(j, "spec.parallelism") == 2,
        diff(("completions", jp(j, "spec.completions"), 5), ("parallelism", jp(j, "spec.parallelism"), 2)))
c.check("restartPolicy Never, backoffLimit 2", jp(pod_spec(j), "restartPolicy") == "Never" and jp(j, "spec.backoffLimit") == 2,
        diff(("restartPolicy", jp(pod_spec(j), "restartPolicy"), "Never"), ("backoffLimit", jp(j, "spec.backoffLimit"), 2)))
c.check("activeDeadlineSeconds 120", jp(j, "spec.activeDeadlineSeconds") == 120, f"spec.activeDeadlineSeconds={jp(j,'spec.activeDeadlineSeconds')!r} (want 120)")
c.check("ttlSecondsAfterFinished 600", jp(j, "spec.ttlSecondsAfterFinished") == 600, f"spec.ttlSecondsAfterFinished={jp(j,'spec.ttlSecondsAfterFinished')!r} (want 600)")
rules = jp(j, "spec.podFailurePolicy.rules", []) or []
ok = any(r.get("action") == "FailJob" and 42 in (jp(r, "onExitCodes.values", []) or []) and jp(r, "onExitCodes.operator") == "In" for r in rules)
c.check("podFailurePolicy: FailJob on exit code 42", ok, f"want a rule: action FailJob, operator In, exit code 42; found: {rule_list(rules)}", weight=3)
done = wait_until(lambda: (get("job", "shard", ns) or {}).get("status", {}).get("succeeded") == 5, 90)
c.check("Job completed (5 succeeded)", done, job_state(jp(get('job','shard',ns),'status')), weight=2)
lines = [l.strip() for l in (read("out.txt") or "").splitlines() if l.strip()]
c.check("out.txt: sorted logs shard 0..shard 4", lines == [f"shard {i}" for i in range(5)], f"out.txt has {len(lines)} lines {str(lines)[:100]} (want 'shard 0' to 'shard 4' in order)", weight=3)
f = read("shard.yaml")
c.check("shard.yaml saved and is a Job", (yaml_doc("shard.yaml", "Job") or {}).get("metadata", {}).get("name") == "shard", "shard.yaml is missing" if f is None else "shard.yaml is not a valid manifest of a Job named shard")
c.done()
