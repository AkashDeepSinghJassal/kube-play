from kcheck import *

c = Checker()
ns = "q22-fleet"
pods = {jp(p, "metadata.name"): p for p in items("pods", ns)}
lab = lambda p, key: (jp(p, "metadata.labels", {}) or {}).get(key)
note = lambda p: (jp(p, "metadata.annotations", {}) or {}).get("note")
bikes = {"bike-b1", "bike-b2"}
rest = {"van-v1", "van-v2", "truck-t1", "car-c1", "car-c2"}
late = sorted(n for n in rest if lab(pods.get(n), "status") != "ready")
done = not late
c.check("all Pods except the bikes have status=ready", done, f"not ready or missing: {late}", weight=2)
left = sorted(n for n in rest if n not in pods or note(pods[n]) is not None)
c.check("the annotation note is gone from the ready Pods", done and not left, f"still there (or Pod missing): {left}" if done else "checked once the labels are right", weight=2)
off = sorted(n for n in bikes if n not in pods or lab(pods[n], "status") != "waiting" or note(pods[n]) != "book inspection")
c.check("the bikes are unchanged", done and not off, f"changed or missing: {off}" if done else "checked once the labels are right")
text = read("waiting.txt")
names = sorted(l.strip().removeprefix("pod/") for l in (text or "").splitlines() if l.strip())
c.check("waiting.txt lists the Pods still waiting", names == sorted(bikes), f"found {len(names)} lines: {names[:8]}" if text is not None else "waiting.txt is missing", weight=2)
c.done()
