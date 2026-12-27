from kcheck import *
c = Checker()


def diff(*fields):  # (label, found, wanted) -> text naming only the wrong fields
    return ", ".join(f"{k}={g!r} (want {w!r})" for k, g, w in fields if g != w)
def unsafe(ct, ps):
    found = (("privileged", jp(ct, "securityContext.privileged")), ("hostNetwork", ps.get("hostNetwork")),
             ("capabilities.add", jp(ct, "securityContext.capabilities.add")))
    return "still set: " + ", ".join(f"{k}={v}" for k, v in found if v)[:180]


ns = "a14-psa"
n = get("ns", ns)
lbl = jp(n, "metadata.labels", {}) or {}
c.check("Namespace still enforces restricted (labels unchanged)",
        lbl.get("pod-security.kubernetes.io/enforce") == "restricted"
        and lbl.get("pod-security.kubernetes.io/warn") == "restricted"
        and not lbl.get("pod-security.kubernetes.io/enforce-version"),
        "namespace labels: " + diff(("enforce", lbl.get("pod-security.kubernetes.io/enforce"), "restricted"),
             ("warn", lbl.get("pod-security.kubernetes.io/warn"), "restricted"),
             ("enforce-version", lbl.get("pod-security.kubernetes.io/enforce-version") or None, None)), weight=2)
v = read("violations.txt") or ""
c.check("violations.txt holds the PodSecurity admission error", "violates PodSecurity" in v and "restricted" in v,
        "violations.txt lacks the 'violates PodSecurity \"restricted...' error line" if v else "violations.txt is missing or empty")
d = get("deploy", "blocked", ns)
c.check("Deployment blocked exists", d is not None, "not found")
ps = pod_spec(d) if d else {}
ct = container(d, "app") or {}
c.check("image busybox:1.36 + command sleep 1d kept",
        ct.get("image") == "busybox:1.36" and "sleep" in (ct.get("command") or []) and "1d" in (ct.get("command") or []),
        f"image={ct.get('image')!r} (want 'busybox:1.36'), command={str(ct.get('command'))[:60]} (want sleep 1d)")
c.check("no privileged, hostNetwork or added capabilities",
        not ct.get("securityContext", {}).get("privileged") and not ps.get("hostNetwork")
        and not jp(ct, "securityContext.capabilities.add"), unsafe(ct, ps))
c.check("no hostPath volume, /host-logs still mounted",
        not any("hostPath" in x for x in ps.get("volumes", []) or [])
        and any(m.get("mountPath") == "/host-logs" for m in ct.get("volumeMounts", []) or []),
        f"hostPath volumes={[x.get('name') for x in ps.get('volumes', []) or [] if 'hostPath' in x]} (want none), /host-logs mounted={any(m.get('mountPath') == '/host-logs' for m in ct.get('volumeMounts', []) or [])}", weight=2)
psc, csc = ps.get("securityContext") or {}, ct.get("securityContext") or {}
c.check("allowPrivilegeEscalation false + drop ALL",
        csc.get("allowPrivilegeEscalation") is False and "ALL" in (jp(csc, "capabilities.drop", []) or []), f"allowPrivilegeEscalation={csc.get('allowPrivilegeEscalation')!r} (want False), capabilities.drop={jp(csc,'capabilities.drop')} (want ['ALL'])")
user = csc.get("runAsUser", psc.get("runAsUser"))
c.check("runAsNonRoot true with a non-zero user",
        csc.get("runAsNonRoot", psc.get("runAsNonRoot")) is True and user not in (None, 0), f"runAsNonRoot={csc.get('runAsNonRoot', psc.get('runAsNonRoot'))!r} (want True), runAsUser={user!r} (want a non-zero uid)")
sc = (csc.get("seccompProfile") or psc.get("seccompProfile") or {}).get("type")
c.check("seccomp RuntimeDefault", sc in ("RuntimeDefault", "Localhost"), f"seccompProfile.type={sc!r} (want 'RuntimeDefault' or 'Localhost')")
ok = wait_until(lambda: deploy_ready(ns, "blocked"), 60)
c.check("both replicas Running and Ready", ok, "not all replicas Running and Ready within 60s", weight=3)
c.done()
