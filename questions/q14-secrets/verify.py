from kcheck import *

c = Checker()
ns = "q14-post"
new, token = "new-Falcon-58x", "tok-7Qm2-Lx9-post"
s = secret_data(ns, "smtp-login")
pw = s.get("SMTP_PASSWORD")
changed = pw == new
c.check("Secret smtp-login holds the new password", changed,
        "Secret or key SMTP_PASSWORD not found" if pw is None else
        ("the value has extra characters such as a newline or spaces" if pw.strip() == new else "SMTP_PASSWORD is not the value in new-password.txt"), weight=2)
cm = get("cm", "mail-settings", ns)
data = jp(cm, "data", {}) or {}
in_secret = s.get("API_TOKEN") == token
c.check("Secret smtp-login holds API_TOKEN", in_secret,
        "API_TOKEN has another value" if "API_TOKEN" in s else "no key API_TOKEN in the Secret", weight=2)
moved = in_secret and cm is not None and "API_TOKEN" not in data
c.check("API_TOKEN is gone from the ConfigMap", moved,
        "the ConfigMap still has API_TOKEN, or is missing" if in_secret else "checked once API_TOKEN is in the Secret")
started = changed or in_secret
c.check("the other keys are unchanged", started and s.get("SMTP_USER") == "robot" and data.get("SMTP_HOST") == "smtp.post.example"
        and data.get("SMTP_PORT") == "587" and data.get("MAIL_FROM") == "parcels@post.example",
        f"SMTP_USER={s.get('SMTP_USER')!r}, ConfigMap keys={sorted(data)}" if started else "checked once the Secret is changed")


def envs():
    """The environment of every running mailer Pod, as dicts."""
    if not deploy_ready(ns, "mailer"):
        return []
    out = []
    for p in pods_of(ns, "app=mailer"):
        rc, text = exec_(ns, p["metadata"]["name"], ["env"])
        out.append(dict(l.split("=", 1) for l in text.splitlines() if "=" in l) if rc == 0 else {})
    return out


got = (wait_until(lambda: (lambda e: e if len(e) == 2 and all(x.get("SMTP_PASSWORD") == new for x in e) else None)(envs()), 20) or []) if changed else []
c.check("both running Pods use the new password", bool(got),
        "a running Pod has another SMTP_PASSWORD, or 2 ready replicas are missing" if changed else "checked once the Secret holds the new password", weight=2)
d = get("deploy", "mailer", ns)
ct = container(d, "mailer") or {}
plain = [e["name"] for e in ct.get("env") or [] if "value" in e and e["name"] in ("SMTP_USER", "SMTP_PASSWORD", "API_TOKEN")]
from_secret = any(jp(e, "secretRef.name") == "smtp-login" for e in ct.get("envFrom") or []) or \
    {"SMTP_USER", "SMTP_PASSWORD", "API_TOKEN"} <= {e["name"] for e in ct.get("env") or [] if jp(e, "valueFrom.secretKeyRef.name") == "smtp-login"}
have = bool(got) and moved and all(x.get("API_TOKEN") == token and x.get("SMTP_USER") == "robot" for x in got)
c.check("the Pods still get the variables, from the Secret", have and from_secret and not plain,
        f"loads from smtp-login: {from_secret}, plain values in the Deployment: {plain}" if got and moved else
        "checked once the token is moved and the Pods use the new password")
c.done()
