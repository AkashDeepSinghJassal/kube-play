from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b03-rollout"
d = get("deploy", "api", ns)
c.check("Deployment api exists", d is not None, "Deployment api not found in b03-rollout")
st = jp(d, "spec.strategy", {}) or {}
ru = st.get("rollingUpdate", {}) or {}
c.check("strategy RollingUpdate", st.get("type") == "RollingUpdate", f"strategy.type={st.get('type')!r} (want 'RollingUpdate')")
c.check("maxSurge 1 and maxUnavailable 0", str(ru.get("maxSurge")) == "1" and str(ru.get("maxUnavailable")) == "0",
        wrong(("maxSurge", None if ru.get("maxSurge") is None else str(ru.get("maxSurge")), "1"), ("maxUnavailable", None if ru.get("maxUnavailable") is None else str(ru.get("maxUnavailable")), "0")), weight=2)
c.check("minReadySeconds 5", jp(d, "spec.minReadySeconds") == 5, f"minReadySeconds={jp(d,'spec.minReadySeconds')} (want 5)")
c.check("revisionHistoryLimit 3", jp(d, "spec.revisionHistoryLimit") == 3, f"revisionHistoryLimit={jp(d,'spec.revisionHistoryLimit')} (want 3)")
ct = container(d, "api")
c.check("image nginx:1.27-alpine", jp(ct, "image") == "nginx:1.27-alpine", "no container named api found" if ct is None else f"image={jp(ct,'image')!r} (want 'nginx:1.27-alpine')")
c.check("cpu request 20m", jp(ct, "resources.requests.cpu") == "20m", "no container named api found" if ct is None else f"resources.requests.cpu={jp(ct,'resources.requests.cpu')!r} (want '20m')")
c.check("rollout not paused", d is not None and not jp(d, "spec.paused", False), "Deployment api not found" if d is None else "spec.paused=true (the rollout must be resumed)")
rev = jp(d, "metadata|annotations|deployment.kubernetes.io/revision")
c.check("exactly one new revision (revision 2)", rev == "2", f"current revision={rev} (want 2; image and CPU request must go out in one rollout)", weight=2)
ok = wait_until(lambda: deploy_ready("b03-rollout", "api"), 60)
c.check("4 ready replicas on the new template", bool(ok), "Deployment api not found" if d is None else f"not fully rolled out within 60s; when first read: readyReplicas={jp(d,'status.readyReplicas',0)}, updatedReplicas={jp(d,'status.updatedReplicas',0)} (want 4)")
c.check("change-cause annotation tuned-rollout",
        jp(d, "metadata|annotations|kubernetes.io/change-cause") == "tuned-rollout",
        f"annotation kubernetes.io/change-cause={jp(d,'metadata|annotations|kubernetes.io/change-cause')!r} (want 'tuned-rollout')")
h = read("history.txt") or ""
rows = [l.split()[0] for l in h.splitlines() if l.split() and l.split()[0].isdigit()]
c.check("history.txt lists the Deployment revisions (1 and 2, cause tuned-rollout)",
        "1" in rows and "2" in rows and "tuned-rollout" in h, f"history.txt revision rows={rows[:10]} (want 1 and 2), 'tuned-rollout' " + ("present" if "tuned-rollout" in h else "missing"), weight=2)
c.done()
