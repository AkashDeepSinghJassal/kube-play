from kcheck import *
c = Checker()
ns = "b06-debug"

web = get("pod", "web", ns)
eph = next((e for e in (jp(web, "spec.ephemeralContainers", []) or []) if e.get("name") == "dbg"), None)
c.check("Pod web has ephemeral container dbg (busybox:1.36)", eph is not None and eph.get("image") == "busybox:1.36",
        "Pod web not found" if web is None else f"ephemeralContainers={[(e.get('name'), e.get('image')) for e in (jp(web,'spec.ephemeralContainers',[]) or [])]} (want dbg with busybox:1.36)"[:200], weight=2)
c.check("dbg targets container web", jp(eph, "targetContainerName") == "web", "no ephemeral container dbg" if eph is None else f"targetContainerName={jp(eph,'targetContainerName')!r} (want 'web', set by --target=web)")
cmd = " ".join(((eph or {}).get("command") or []) + ((eph or {}).get("args") or []))
c.check("dbg runs wget against localhost:80", "wget" in cmd and "localhost" in cmd, "no ephemeral container dbg" if eph is None else f"dbg command={cmd[:100]!r} (want wget against localhost:80)")
c.check("Pod web was not restarted or recreated",
        web is not None and jp(web, "status.phase") == "Running"
        and all((s.get("restartCount", 0) == 0) for s in (jp(web, "status.containerStatuses", []) or [])),
        "Pod web not found" if web is None else f"phase={jp(web, 'status.phase')}, restartCounts={[s.get('restartCount', 0) for s in (jp(web, 'status.containerStatuses', []) or [])]} (want Running with 0 restarts)")
d = read("dbg.txt") or ""
c.check("dbg.txt holds the nginx welcome page fetched by dbg", "Welcome to nginx" in d, f"dbg.txt={d[:80]!r} (want the 'Welcome to nginx' page; '' means missing or empty)", weight=2)


def copy_up():
    p = get("pod", "crashy-dbg", ns)
    return p if p and jp(p, "status.phase") == "Running" and is_ready(p) else None


wait_until(copy_up, 40)
cp = get("pod", "crashy-dbg", ns)
c.check("Pod crashy-dbg is Running", copy_up() is not None, "Pod crashy-dbg not found" if cp is None else f"phase={jp(cp,'status.phase')}, Ready={is_ready(cp)} (want Running and Ready)", weight=2)
cc = container(cp, "crashy") if cp else None
full = " ".join(((cc or {}).get("command") or []) + ((cc or {}).get("args") or []))
c.check("crashy-dbg container crashy runs sleep 3600", "sleep" in full and "3600" in full and "exit 1" not in full,
        "no container crashy in Pod crashy-dbg" if cc is None else f"command={full[:100]!r} (want sleep 3600, without the original exit 1)", weight=2)
orig = get("pod", "crashy", ns)
oc = " ".join((container(orig, "crashy") or {}).get("command") or []) if orig else ""
c.check("original Pod crashy still exists, unmodified", orig is not None and "exit 1" in oc, "original Pod crashy not found" if orig is None else f"crashy command changed to {oc[:100]!r}")

ev = read("event.txt") or ""
c.check("event.txt has the image pull warning for nginx:1.99-alpine",
        "nginx:1.99-alpine" in ev and ("pull" in ev.lower() or "not found" in ev.lower()), f"event.txt={ev[:80]!r} (want the 'Failed to pull image' message naming nginx:1.99-alpine)", weight=2)


def bad_up():
    p = get("pod", "badimg", ns)
    return p if p and jp(p, "status.phase") == "Running" and is_ready(p) else None


wait_until(bad_up, 50)
bp = get("pod", "badimg", ns)
c.check("badimg is Running", bad_up() is not None, "Pod badimg not found" if bp is None else f"phase={jp(bp,'status.phase')}, Ready={is_ready(bp)} (want Running and Ready)", weight=2)
c.check("badimg image is nginx:1.27-alpine", jp(container(bp), "image") == "nginx:1.27-alpine",
        "Pod badimg not found" if bp is None else f"image={jp(container(bp),'image')!r} (want 'nginx:1.27-alpine')")
c.done()
