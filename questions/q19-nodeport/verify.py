import re
import subprocess

from kcheck import *

c = Checker()
ns = "q19-radio"
s = get("svc", "live", ns)
p = jp(s, "spec.ports.0", {}) or {}
isnp = jp(s, "spec.type") == "NodePort"
c.check("Service live is a NodePort Service on node port 30180", isnp and p.get("nodePort") == 30180,
        f"type={jp(s, 'spec.type')}, nodePort={p.get('nodePort')}" if s else "Service live not found", weight=2)
c.check("Service live has port 8000 and targets the port by name",
        p.get("port") == 8000 and p.get("targetPort") == "http",
        f"port={p.get('port')}, targetPort={p.get('targetPort')!r}" if s else "Service live not found", weight=2)
hit = lambda: "It works" in subprocess.run(["curl", "-s", "-m", "3", "http://localhost:30180"], capture_output=True, text=True).stdout
c.check("localhost:30180 answers with the live page", isnp and p.get("nodePort") == 30180 and bool(wait_until(hit, 15)),
        "http://localhost:30180 does not answer with the page of live", weight=2)
a = get("svc", "archive", ns)
q = jp(a, "spec.ports.0", {}) or {}
inside = (jp(a, "spec.type") == "ClusterIP" and jp(a, "spec.clusterIP") != "None"
          and q.get("port") == 8100 and str(q.get("targetPort")) == "80")
c.check("Service archive is only inside the cluster, port 8100 to 80", inside,
        f"type={jp(a, 'spec.type')}, port={q.get('port')}, targetPort={q.get('targetPort')}" if a else "Service archive not found", weight=2)
c.check("Service archive answers from another Namespace",
        inside and bool(wait_until(lambda: "Welcome to nginx" in curl("http://archive.q19-radio:8100/")[1], 15)),
        "no page of archive on port 8100" if inside else "checked once Service archive is right")
txt = (read("address.txt") or "").strip()
good = re.fullmatch(r"(http://)?archive\.q19-radio(\.svc(\.cluster\.local\.?)?)?:8100/?", txt)
c.check("address.txt holds the address of archive", bool(good),
        f"file contains {txt[:80]!r}" if txt else "address.txt is missing or empty", weight=2)
c.done()
