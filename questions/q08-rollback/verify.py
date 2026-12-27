from kcheck import *

c = Checker()
ns = "q08-cinema"
d = get("deploy", "tickets", ns)
ct = container(d) or {}
env = {e["name"]: e.get("value") for e in ct.get("env") or []}
ans = (read("revision.txt") or "").strip()
c.check("revision.txt holds the revision that had SCREENS=6", ans == "2",
        f"file contains {ans[:40]!r}" if ans else "revision.txt is missing or empty", weight=2)
# graded by content: the restored revision gets a new number
back = ct.get("image") == "nginx:1.26-alpine" and env == {"SCREENS": "6", "PRICE": "9"} and len(pod_spec(d).get("containers") or []) == 1
c.check("the Deployment runs exactly that release again", back,
        f"image={ct.get('image')}, env={env}" if d else "Deployment tickets not found", weight=3)
limit = jp(d, "spec.revisionHistoryLimit")
c.check("only 3 old revisions are kept", limit == 3, f"revisionHistoryLimit={limit}", weight=2)
ok = back and jp(d, "spec.replicas") == 3 and bool(wait_until(lambda: deploy_ready(ns, "tickets"), 45))
c.check("still 3 replicas, all ready", ok, ready_info(d, 3) if back else "checked once the release is back", weight=2)
c.done()
