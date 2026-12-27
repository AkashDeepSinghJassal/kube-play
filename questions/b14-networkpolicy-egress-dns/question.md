---
id: b14
title: Egress policy that still allows DNS
topics: networkpolicy, networking
domains: networking
difficulty: hard
weight: 8
minutes: 10
namespaces: b14-egress
source: https://kubernetes.io/docs/concepts/services-networking/network-policies/
---
## Task
Namespace `b14-egress` runs Deployment `client` (Pods labelled `app=client`), Deployment `db` (`app=db`) behind Service `db`, Deployment `cache` (`app=cache`) behind Service `cache`, both Services on port 80, and a Pod `intruder` (`app=intruder`). No NetworkPolicy exists yet.

Create two NetworkPolicies in `b14-egress` and save their manifests (both in one file) to `{{COURSE}}/np.yaml`:

1. `client-egress`, applying to the `client` Pods. The `client` Pods may send egress traffic **only** to:
   - Pods labelled `app=db` on TCP port 80, and
   - cluster DNS, UDP and TCP port 53. The DNS destination must be a **single peer** that combines a namespaceSelector (`kubernetes.io/metadata.name=kube-system`) **and** a podSelector (`k8s-app=kube-dns`).
2. `db-ingress`, applying to the `db` Pods. They accept ingress traffic **only** from Pods labelled `app=client` (in the same Namespace).

Afterwards, from a `client` Pod, `wget -qO- http://db` must work (by Service name) and `http://cache` must fail. Pods `intruder` and the `cache` Pods must not be able to reach `db`.

## Hints
- A NetworkPolicy that selects Pods for Egress denies all other egress from them, including DNS lookups.
- Inside one `to:` list item, `namespaceSelector` and `podSelector` together mean AND; two separate list items mean OR.
- The kube-dns Pods carry the label `k8s-app=kube-dns` in Namespace `kube-system`.
- Policies take a few seconds to be enforced; retry before concluding that something is wrong.

## Solution
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: client-egress, namespace: b14-egress}
spec:
  podSelector: {matchLabels: {app: client}}
  policyTypes: [Egress]
  egress:
  - to:
    - podSelector: {matchLabels: {app: db}}
    ports: [{protocol: TCP, port: 80}]
  - to:
    - namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: kube-system}}
      podSelector: {matchLabels: {k8s-app: kube-dns}}
    ports: [{protocol: UDP, port: 53}, {protocol: TCP, port: 53}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: db-ingress, namespace: b14-egress}
spec:
  podSelector: {matchLabels: {app: db}}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector: {matchLabels: {app: client}}
```
