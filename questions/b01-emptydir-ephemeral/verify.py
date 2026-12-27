from kcheck import *
c = Checker()


def wrong(*rows, other=""):
    """Grader message from (field, found, wanted) rows, naming only the mismatches."""
    return ", ".join(f"{f}={g!r} (want {w!r})" for f, g, w in rows if g != w) or other

ns = "b01-scratch"
p = get("pod", "scratch", ns)
ctrs = {x["name"]: x for x in (jp(p, "spec.containers", []) or [])}

c.check("Pod scratch has containers writer and reader (busybox:1.36)",
        set(ctrs) == {"writer", "reader"} and all(x.get("image") == "busybox:1.36" for x in ctrs.values()),
        "Pod scratch not found in b01-scratch" if p is None else f"containers={ {n: x.get('image') for n, x in ctrs.items()} } (want writer and reader, both busybox:1.36)")
running = bool(wait_until(lambda: is_ready(get("pod", "scratch", ns)), 40)) if p else False
c.check("Pod scratch is Running and Ready", running, "Pod scratch not found in b01-scratch" if p is None else f"not Ready within 40s; phase={jp(p,'status.phase')}, waiting={[(s.get('name'), jp(s,'state.waiting.reason')) for s in (jp(p,'status.containerStatuses',[]) or []) if not s.get('ready')]}")

vols = {v["name"]: v for v in (jp(p, "spec.volumes", []) or [])}
def mounts(cn):
    return {m["name"]: m["mountPath"] for m in (ctrs.get(cn, {}).get("volumeMounts") or [])}
sh = (vols.get("shared") or {}).get("emptyDir")
c.check("volume shared: emptyDir sizeLimit 50Mi, mounted at /data in both containers",
        sh is not None and sh.get("sizeLimit") == "50Mi" and not sh.get("medium")
        and mounts("writer").get("shared") == "/data" and mounts("reader").get("shared") == "/data",
        "no emptyDir volume named shared" if sh is None else wrong(("sizeLimit", sh.get("sizeLimit"), "50Mi"), ("medium", sh.get("medium") or None, None), ("writer mountPath", mounts("writer").get("shared"), "/data"), ("reader mountPath", mounts("reader").get("shared"), "/data")))
fa = (vols.get("fast") or {}).get("emptyDir")
c.check("volume fast: emptyDir medium Memory, sizeLimit 16Mi, mounted at /fast in writer only",
        fa is not None and fa.get("medium") == "Memory" and fa.get("sizeLimit") == "16Mi"
        and mounts("writer").get("fast") == "/fast" and "fast" not in mounts("reader"),
        "no emptyDir volume named fast" if fa is None else wrong(("medium", fa.get("medium"), "Memory"), ("sizeLimit", fa.get("sizeLimit"), "16Mi"), ("writer mountPath", mounts("writer").get("fast"), "/fast"), ("reader mountPath", mounts("reader").get("fast"), None)), weight=2)

rc, out = exec_(ns, "scratch", ["cat", "/data/msg"], "reader") if running else (1, "")
c.check("reader sees hello in /data/msg (shared volume works)", rc == 0 and out.strip() == "hello", f"cat /data/msg in reader: rc={rc} output={out.strip()[:80]!r} (want 'hello')" if running else "not tested: Pod scratch is not Ready")
rc, out = exec_(ns, "scratch", ["sh", "-c", "mount | grep ' /fast '"], "writer") if running else (1, "")
c.check("/fast is a tmpfs mount in writer", rc == 0 and "tmpfs" in out, f"mount line for /fast={out.strip()[:120]!r} (want a tmpfs mount)" if running else "not tested: Pod scratch is not Ready")
c.check("msg.txt contains hello", (read("msg.txt") or "").strip() == "hello", f"msg.txt={(read('msg.txt') or '')[:80]!r} (want 'hello'; None or '' means missing or empty)")
c.done()
