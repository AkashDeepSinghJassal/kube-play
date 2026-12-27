---
id: a20
title: Multi-tier NetworkPolicies and a connectivity matrix
topics: networkpolicy, networking, troubleshooting
difficulty: hard
weight: 8
minutes: 12
namespaces: a20-np, a20-clients
source: inspired by https://kubernetes.io/docs/concepts/services-networking/network-policies/
---
## Task
Namespace `a20-np` runs a three-tier app as Pods + Services `frontend` (`tier=frontend`), `backend` (`tier=backend`) and `db` (`tier=db`), all listening on port 80, plus a Pod `tester` (`tier=other`). Namespace `a20-clients` (label `purpose=clients`) has a Pod `client`. Today everything can talk to everything.

Create NetworkPolicies in `a20-np` (any names) so that, for **ingress** traffic:

1. By default no Pod in `a20-np` accepts any ingress traffic.
2. `backend` accepts traffic only from Pods with `tier=frontend` in `a20-np`, on TCP 80.
3. `db` accepts traffic only from Pods with `tier=backend` in `a20-np`, on TCP 80.
4. `frontend` accepts traffic only from Pods in namespaces labelled `purpose=clients`, on TCP 80.

Do not restrict egress (DNS must keep working). Do not modify the Pods or labels.

Then test with `wget -q -O- -T 3 http://<svc>.a20-np` from the source Pod and write the result of these five connections to `{{COURSE}}/matrix.txt`, one per line, exactly in the form `<from>-><to>: ALLOW` or `DENY`:

```
client->frontend
frontend->backend
backend->db
client->db
tester->backend
```
(`client` is in `a20-clients`; the others are Pods in `a20-np` named like the tier, `tester` included.)

## Hints
- `k get ns a20-clients --show-labels`. A default-deny ingress policy is `podSelector: {}` with `policyTypes: [Ingress]` and no rules.
- NetworkPolicies are additive allow-lists; several can select the same Pod.
- `from` with only a `podSelector` matches Pods in the policy's own namespace; use `namespaceSelector` for other namespaces.
- `k exec -n a20-np frontend -- wget -q -O- -T 3 http://backend` (a failed connection prints nothing and exits non-zero after 3s).
- Check your policies with `k describe netpol -n a20-np`.

## Solution
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: default-deny, namespace: a20-np}
spec:
  podSelector: {}
  policyTypes: [Ingress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: backend-from-frontend, namespace: a20-np}
spec:
  podSelector: {matchLabels: {tier: backend}}
  policyTypes: [Ingress]
  ingress:
  - from: [{podSelector: {matchLabels: {tier: frontend}}}]
    ports: [{protocol: TCP, port: 80}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: db-from-backend, namespace: a20-np}
spec:
  podSelector: {matchLabels: {tier: db}}
  policyTypes: [Ingress]
  ingress:
  - from: [{podSelector: {matchLabels: {tier: backend}}}]
    ports: [{protocol: TCP, port: 80}]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: frontend-from-clients, namespace: a20-np}
spec:
  podSelector: {matchLabels: {tier: frontend}}
  policyTypes: [Ingress]
  ingress:
  - from: [{namespaceSelector: {matchLabels: {purpose: clients}}}]
    ports: [{protocol: TCP, port: 80}]
```
```bash
cat > {{COURSE}}/matrix.txt <<Y
client->frontend: ALLOW
frontend->backend: ALLOW
backend->db: ALLOW
client->db: DENY
tester->backend: DENY
Y
```
