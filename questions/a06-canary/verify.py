from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)


ns = "a06-shop"
st = get("deploy", "shop-stable", ns)
cn = get("deploy", "shop-canary", ns)
svc = get("svc", "shop", ns)
c.check("Deployment shop-canary exists", cn is not None, "not found")
c.check("canary: 1 replica, image nginx:1.27-alpine",
        jp(cn, "spec.replicas") == 1 and jp(container(cn), "image") == "nginx:1.27-alpine",
        diff(("replicas", jp(cn, "spec.replicas"), 1), ("image", jp(container(cn), "image"), "nginx:1.27-alpine")), weight=2)
tl = jp(cn, "spec.template.metadata.labels", {}) or {}
c.check("canary Pods labelled app=shop,track=canary", tl.get("app") == "shop" and tl.get("track") == "canary", f"canary Pod template labels={tl} (want app=shop, track=canary)")
sel = jp(cn, "spec.selector.matchLabels", {}) or {}
c.check("canary selector does not match stable Pods", cn is not None and sel.get("track") == "canary" and sel != {"app": "shop"},
        f"canary selector.matchLabels={sel} (want it to include track=canary)", weight=2)
c.check("stable untouched (4 replicas, nginx:1.26-alpine, track=stable)",
        jp(st, "spec.replicas") == 4 and jp(container(st), "image") == "nginx:1.26-alpine"
        and jp(st, "spec.template.metadata.labels.track") == "stable",
        diff(("replicas", jp(st, "spec.replicas"), 4), ("image", jp(container(st), "image"), "nginx:1.26-alpine"),
             ("template label track", jp(st, "spec.template.metadata.labels.track"), "stable")))
c.check("Service shop selector unchanged (app=shop only)", jp(svc, "spec.selector") == {"app": "shop"}, f"spec.selector={jp(svc,'spec.selector')} (want only app=shop)", weight=2)
wait_until(lambda: cn and deploy_ready(ns, "shop-canary") and deploy_ready(ns, "shop-stable"), 60)

def split():
    pods = {p["metadata"]["name"]: p for p in items("pods", ns)}
    out = {"stable": 0, "canary": 0, "other": 0}
    for sl in items("endpointslices", ns, "kubernetes.io/service-name=shop"):
        for e in sl.get("endpoints") or []:
            if (e.get("conditions") or {}).get("ready") is False:
                continue
            p = pods.get(jp(e, "targetRef.name"))
            t = jp(p, "metadata.labels.track", "other") if p else "other"
            out[t if t in out else "other"] += 1
    return out
sp = wait_until(lambda: (lambda s: s if s["stable"] == 4 and s["canary"] == 1 else None)(split()), 40) or split()
c.check("Service has 4 stable + 1 canary ready endpoints", sp["stable"] == 4 and sp["canary"] == 1 and sp["other"] == 0,
        f"ready endpoints by track: {sp} (want stable=4, canary=1, other=0)", weight=3)
f = (read("split.txt") or "").split()
c.check("split.txt reports stable=4 canary=1", f == ["stable=4", "canary=1"], f"split.txt content={str(f)[:100]} (want stable=4 canary=1)", weight=2)
c.done()
