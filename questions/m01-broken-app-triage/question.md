---
id: m01
title: Triage a portal that is down for three different reasons
topics: troubleshooting, configmaps, probes, networkpolicy
domains: observability, config-security, networking
difficulty: hard
mixed: true
weight: 12
minutes: 15
namespaces: m01-triage
cleanup:
source: https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/
---
## Task
In Namespace `m01-triage`, the web portal is down. Deployment `portal` (2 replicas, `nginx:1.27-alpine`) is exposed by Service `portal` on port `80`. A client Pod `probe` (label `role=probe`, image `busybox:1.36`) is supposed to be able to fetch the portal, and nothing else should be. There is more than one problem, and fixing one reveals the next.

1. Find and fix every problem so that both `portal` Pods become Ready, Service `portal` has two endpoints, and this works from the client Pod:
   `kubectl -n m01-triage exec probe -- wget -qO- -T 3 http://portal`
2. Do **not** delete or edit the existing NetworkPolicy `deny-all`, and do **not** weaken the readiness probe by removing it. Add a **new** NetworkPolicy named `allow-probe` that allows ingress to the `portal` Pods only from Pods labelled `role=probe` in this Namespace, on TCP port `80`. Pods without that label must still be blocked.
3. Save the response body of the working request to `{{COURSE}}/out.txt`.
4. Write one line per root cause (three lines) to `{{COURSE}}/causes.txt`, each stating briefly what was wrong.

## Hints
- Start with `k -n m01-triage get pods`, then `describe pod` for the Pod events.
- A Pod stuck in `CreateContainerConfigError` points at its environment sources; compare with `k -n m01-triage get cm portal-cfg -o yaml`.
- Once the Pods run, a Pod that is Running but not Ready and a Service without endpoints point at the readiness probe: check what the probe path returns.
- When Pods are Ready and the Service has endpoints but requests time out, look at NetworkPolicies. Policies are additive (a union of allows).
- `k -n m01-triage get endpoints portal`

## Solution
```bash
k -n m01-triage get cm portal-cfg -o yaml                       # key is LEVEL, not LEVELS
k -n m01-triage set env deploy/portal --list
k -n m01-triage edit deploy/portal
#   env.valueFrom.configMapKeyRef.key: LEVEL
#   readinessProbe.httpGet.path: /
```
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: allow-probe, namespace: m01-triage}
spec:
  podSelector: {matchLabels: {app: portal}}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector: {matchLabels: {role: probe}}
    ports:
    - {protocol: TCP, port: 80}
```
```bash
k -n m01-triage rollout status deploy/portal
k -n m01-triage exec probe -- wget -qO- -T 3 http://portal > {{COURSE}}/out.txt
cat > {{COURSE}}/causes.txt <<'T'
Deployment env referenced ConfigMap key LEVELS but the key is LEVEL (CreateContainerConfigError)
Readiness probe path /ready returned 404 so Pods never became Ready and the Service had no endpoints
NetworkPolicy deny-all blocked ingress and no policy allowed the probe Pod
T
```
