from kcheck import *

c = Checker()
ns = "q18-parking"
s, d = get("svc", "barrier", ns), get("deploy", "barrier", ns)
sel = jp(s, "spec.selector", {}) or {}
c.check("the selector matches the Pods", sel == {"app": "barrier"}, f"selector={sel}" if s else "Service barrier not found", weight=2)
port = jp(s, "spec.ports.0", {}) or {}
c.check("the target port exists in the Pods", str(port.get("targetPort")) in ("web", "80"), f"targetPort={port.get('targetPort')}", weight=2)
ok = s is not None and wait_until(lambda: "nginx" in curl("http://barrier.q18-parking:9000/")[1], 15)
c.check("barrier.q18-parking:9000 answers", ok, "no answer from the Service", weight=3)
c.check("name, type, port and Deployment are unchanged", ok and jp(s, "spec.type") == "ClusterIP" and port.get("port") == 9000 and jp(d, "metadata.generation") == 1,
        f"type={jp(s, 'spec.type')}, port={port.get('port')}, Deployment changed={jp(d, 'metadata.generation') != 1}" if ok else "checked once the Service answers")
c.done()
