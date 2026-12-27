from kcheck import *

c = Checker()
ns = "q15-status"
d = get("deploy", "status-page", ns)
ct = container(d) or {}
data = jp(get("configmap", "status-files", ns), "data", {}) or {}
vol = next((v["configMap"] for v in pod_spec(d).get("volumes") or [] if jp(v, "configMap.name") == "status-files"), None)
items_ = (vol or {}).get("items")
if items_:
    named = any(i.get("path") == "index.html" and i.get("key") in data for i in items_)
else:
    named = "index.html" in data
c.check("ConfigMap status-files is mounted with the page as index.html", vol is not None and named,
        f"keys of status-files: {sorted(data)}, items in the volume: {items_}" if vol is not None else "the Deployment does not mount ConfigMap status-files", weight=2)
page = lambda: "All systems are running" in curl("http://status-page.q15-status/")[1]
c.check("the Service returns the status page", d is not None and bool(wait_until(page, 30 if named else 5)),
        "the Service does not answer with the status page", weight=3)
st = jp(get("configmap", "status-settings", ns), "data", {}) or {}
c.check("ConfigMap status-settings has REGION=eu", st.get("REGION") == "eu", f"data={st}" if st else "ConfigMap status-settings not found")
env = [e for e in ct.get("env") or [] if e["name"] == "REGION"]
if env:
    ref = jp(env[-1], "valueFrom.configMapKeyRef", {}) or {}
    moved = ref.get("name") == "status-settings" and ref.get("key") == "REGION"
else:
    moved = any(jp(e, "configMapRef.name") == "status-settings" and not e.get("prefix") for e in ct.get("envFrom") or [])
c.check("the variable REGION comes from the ConfigMap", moved, f"env={ct.get('env')}, envFrom={ct.get('envFrom')}", weight=2)


def running():
    if not deploy_ready(ns, "status-page"):
        return False
    pods = [p for p in pods_of(ns, "app=status-page") if is_ready(p)]
    return bool(pods) and exec_(ns, jp(pods[0], "metadata.name"), ["printenv", "REGION"])[1].strip() == "eu"


ok = moved and st.get("REGION") == "eu" and bool(wait_until(running, 40))
c.check("the rollout is finished and the Pod has REGION=eu", ok,
        ready_info(d, 1) if moved else "checked once REGION comes from the ConfigMap")
c.done()
