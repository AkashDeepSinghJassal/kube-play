from kcheck import *

c = Checker()
ns = "q10-cafe"
s = get("svc", "menu", ns)
ports = {p.get("port"): p for p in jp(s, "spec.ports", []) or []}
new = ports.get(8600, {})
pod = get("pod", "menu", ns)
named = {p.get("name"): p.get("containerPort") for p in jp(container(pod), "ports", []) or [] if p.get("name")}
target = named.get(new.get("targetPort"), new.get("targetPort"))
ok = new.get("name") == "specials" and target == 8080
c.check("port 8600, named specials, goes to port 8080", ok,
        f"port 8600: name={new.get('name')}, targetPort={new.get('targetPort')}" if new else
        (f"Service ports: {sorted(ports)}" if s else "Service menu not found"), weight=3)
c.check("the specials page answers on port 8600",
        bool(new) and wait_until(lambda: "pumpkin" in curl("http://menu.q10-cafe:8600/")[1], 15),
        "no specials page on port 8600 of the Service", weight=2)
old = ports.get(80, {})
c.check("port 80 still works", bool(new) and bool(old) and wait_until(lambda: curl("http://menu.q10-cafe:80/drinks.html")[0], 15),
        "port 80 of the Service gives no answer" if new else "checked once port 8600 is on the Service")
f = (read("missing-page.txt") or "").strip()
c.check("missing-page.txt holds the path that is not found", f == "/brunch.html",
        f"file contains {f[:80]!r}" if f else "missing-page.txt is missing or empty", weight=3)
c.done()
