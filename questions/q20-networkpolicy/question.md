---
id: q20
title: Guard the market's books
topics: networkpolicy, networking
difficulty: hard
weight: 8
minutes: 9
namespaces: q20-market, q20-office
source: https://kubernetes.io/docs/concepts/services-networking/network-policies/
---
## Task
Customers at a market use public kiosks. In Namespace `q20-market`, three applications run behind Services: `kiosk:80`, `pricing:9090` and `ledger:6000`. Their Pods have the labels `app=kiosk`, `app=pricing` and `app=ledger`, and all containers listen on TCP port `80`. The accountants work in a second Namespace, `q20-office`.

Right now anything in the cluster can read the ledger. Create a NetworkPolicy `ledger-in` in `q20-market` that limits the **incoming** connections of the `ledger` Pods. Allow them only on the TCP port their container listens on, and only from:

- the `pricing` Pods in Namespace `q20-market`
- Pods with the label `role=auditor` in Namespace `q20-office`

Nothing else may connect to the ledger. For example, a kiosk, another Pod in `q20-office`, or a Pod with `role=auditor` in a different Namespace must be blocked. The other applications must keep working as before.

## Hints
- The policy selects the Pods that **receive** the connection, and its type is `Ingress`.
- Every Namespace has the label `kubernetes.io/metadata.name` with its own name as the value.
- Port rules apply after the Service has translated the port. Use the port of the container, not the port of the Service.
- `namespaceSelector` and `podSelector` in **one** entry of `from` mean "both must match". As two entries they mean "either one".
- Test with `k -n q20-office exec auditor -- wget -qO- -T3 ledger.q20-market:6000`, then with the Pod `visitor`.

## Solution
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: ledger-in
  namespace: q20-market
spec:
  podSelector:
    matchLabels:
      app: ledger
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: pricing
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: q20-office
      podSelector:
        matchLabels:
          role: auditor
    ports:
    - protocol: TCP
      port: 80
```
```bash
k apply -f ledger-in.yaml
```
