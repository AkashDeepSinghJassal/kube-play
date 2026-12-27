from kcheck import *

c = Checker()
ns, office = "q20-market", "q20-office"
np = get("networkpolicy", "ledger-in", ns)
c.check("NetworkPolicy ledger-in selects the ledger Pods", jp(np, "spec.podSelector.matchLabels") == {"app": "ledger"}, f"podSelector={jp(np, 'spec.podSelector')}" if np else "NetworkPolicy ledger-in not found")
c.check("it limits incoming connections", "Ingress" in (jp(np, "spec.policyTypes", []) or []), f"policyTypes={jp(np, 'spec.policyTypes')}" if np else "NetworkPolicy ledger-in not found")

name = lambda app: jp((pods_of(ns, f"app={app}") or [None])[0], "metadata.name")
kiosk, pricing = name("kiosk"), name("pricing")
url = f"http://ledger.{ns}:6000"
reach = lambda space, pod, to=url: bool(pod) and curl_from(space, pod, to, 3)[0]
blocked = lambda space, pod: bool(np) and bool(wait_until(lambda: not reach(space, pod), 8))

from_pricing = np is not None and bool(wait_until(lambda: reach(ns, pricing), 8))
from_auditor = np is not None and bool(wait_until(lambda: reach(office, "auditor"), 8))
kiosk_out = (from_pricing or from_auditor) and blocked(ns, kiosk)
# "can connect" only counts once the policy really shuts somebody out
limited = kiosk_out or (np is not None and blocked(office, "visitor"))
why = lambda ok, text: text if ok else "checked once an allowed Pod can connect"

c.check("pricing can connect to the ledger", limited and from_pricing, ("the pricing Pod cannot open ledger:6000" if not from_pricing else "checked once the policy blocks other Pods") if np else "checked once the policy exists", weight=2)
c.check("the auditor in q20-office can connect", limited and from_auditor, ("the auditor Pod cannot open ledger.q20-market:6000" if not from_auditor else "checked once the policy blocks other Pods") if np else "checked once the policy exists", weight=2)
c.check("a kiosk cannot connect", kiosk_out, why(from_pricing or from_auditor, "the kiosk Pod still reaches the ledger"), weight=2)
c.check("other Pods in q20-office cannot connect", from_auditor and blocked(office, "visitor"), why(from_auditor, "the Pod visitor in q20-office still reaches the ledger") if from_auditor else "checked once the auditor can connect", weight=2)
c.check("an auditor in another Namespace cannot connect", from_auditor and blocked(ns, "trainee"), "the Pod trainee (role=auditor) in q20-market still reaches the ledger" if from_auditor else "checked once the auditor can connect", weight=2)
rules = jp(np, "spec.ingress", []) or []
ports = [[(p.get("protocol", "TCP"), p.get("port"), p.get("endPort")) for p in r.get("ports") or []] for r in rules]
port_ok = bool(ports) and all(p and all(x == ("TCP", 80, None) for x in p) for p in ports)
c.check("only TCP port 80 is allowed", port_ok and (from_pricing or from_auditor), ("ports per rule: " + str([[x[:2] for x in p] or "all" for p in ports])) if np and not port_ok else "checked once an allowed Pod can connect")
c.check("kiosk still reaches pricing", limited and reach(ns, kiosk, "http://pricing:9090"), "wget pricing:9090 fails in the kiosk Pod" if limited else "checked once the policy blocks other Pods")
c.done()
