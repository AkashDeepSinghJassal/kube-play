from kcheck import *

c = Checker()
ns = "q05-weather"
s = wait_until(lambda: (lambda x: x if jp(x, "data.token") else None)(get("secret", "sensor-feed-token", ns)), 8) or get("secret", "sensor-feed-token", ns)
ann = (jp(s, "metadata.annotations", {}) or {}).get("kubernetes.io/service-account.name")
c.check("Secret sensor-feed-token is a token Secret for sensor-feed", jp(s, "type") == "kubernetes.io/service-account-token" and ann == "sensor-feed",
        "Secret sensor-feed-token not found" if s is None else f"type={jp(s, 'type')}, ServiceAccount={ann}", weight=2)
token = secret_data(ns, "sensor-feed-token").get("token", "") if s else ""
c.check("Kubernetes has issued a token", bool(token), "the Secret has no token")
f = (read("sensor.token") or "").strip()
c.check("sensor.token holds the decoded token", bool(token) and f == token,
        "sensor.token is missing or empty" if not f else "the file is still base64-encoded" if f.startswith("ZXlK") else "the file does not match the token in the Secret", weight=2)
p = wait_until(lambda: (lambda x: x if jp(x, "status.phase") == "Running" else None)(get("pod", "relay-station", ns)), 25) or get("pod", "relay-station", ns)
c.check("Pod relay-station runs as sensor-feed", jp(p, "status.phase") == "Running" and jp(p, "spec.serviceAccountName") == "sensor-feed",
        "Pod relay-station not found" if p is None else f"phase={jp(p, 'status.phase')}, serviceAccountName={jp(p, 'spec.serviceAccountName')}", weight=2)
mounts = [m.get("mountPath") for m in jp(container(p), "volumeMounts", []) or []] if p else []
c.check("no ServiceAccount token in the Pod", p is not None and "/var/run/secrets/kubernetes.io/serviceaccount" not in mounts,
        "Pod relay-station not found" if p is None else f"mounts={mounts}", weight=2)
c.done()
